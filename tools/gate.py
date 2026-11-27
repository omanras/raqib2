#!/usr/bin/env python3
"""The gate of Raqib 2 (ADR-0001): it says whether a commit may land.

One Python program, standard library only, the same lines of code on Linux, Windows and macOS. It reads: it
installs nothing, calls no network, and changes nothing it reads. It prints one line per check, `ok` or `FAIL`,
with the file and line of each offence under a FAIL; then the lines of what it cannot see; then `GATE: GREEN`
(exit 0) or `GATE: RED` (exit 1). A check that cannot run where it is says so as a failure, never as a pass.

Usage: python tools/gate.py [ROOT]      (ROOT is the tree this file is in, unless another is given)
"""

from __future__ import annotations

import ast
import importlib
import importlib.metadata
import importlib.util
import ipaddress
import json
import os
import re
import subprocess
import sys
from collections import namedtuple

HANDOFF = "HANDOFF.md"
HANDOFF_MAX_LINES = 30
ASCII_FREE = "docs/"

# The gate's own lists for check (c). An exception is never a comment beside the offending line: it is a change
# of these lists, in a commit the Table reviews (ADR-0001, decision 4).
PUBLIC_HOSTS = ("github.com",)
EXAMPLE_DOMAINS = ("example.com", "example.net", "example.org")
RESERVED_SUFFIXES = (".example", ".invalid", ".test", ".localhost")
PLACEHOLDER_USERS = ("user", "alice", "bob")
MADE_UP_SID = "S-1-5-21-1000000001-1000000002-1000000003-1001"
DOCUMENTATION_NETWORKS = tuple(
    ipaddress.ip_network(net) for net in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "2001:db8::/32")
)

# What the gate cannot see, said before the verdict on every run (decisions 2 and 5).
NOT_SEEN_BY_C = (
    "not seen by check (c): a host name or a person's name written in plain prose, with no URL, path or mail "
    "address around it"
)
ENGINE_NOT_CHECKED = (
    "not checked by check (e): that the files installed are the files of that commit - the installed engine's "
    "files are not compared with its commit; the record is pip's word, written at install, and a later hand in "
    "the folder is not seen by it"
)

# The three answers of check (e), word for word (decision 2).
THE_PINNED = "THE PINNED ENGINE"
NOT_THE_PINNED = "NOT THE PINNED ENGINE"
NOT_KNOWN = "NOT KNOWN"

TITLE_A = "(a) HANDOFF.md is at most 30 lines"
TITLE_B = "(b) every tracked file outside docs/ is ASCII"
TITLE_C = "(c) no real address, host or user's name, as far as a program can tell"
TITLE_D = "(d) no tracked file is, or holds, a private key"
TITLE_E = "(e) the engine"
TITLE_F = "(f) the tests pass (python -m pytest)"
TITLE_G = "(g) the tree read is the tracked tree (git ls-files)"

URL_RE = re.compile(r"(?<![A-Za-z0-9+.-])([A-Za-z][A-Za-z0-9+.-]*)://([^\s/?#\"'`<>()\[\]{}\\|^]*)")
MAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})(?![A-Za-z0-9-])"
)
IPV4_RE = re.compile(r"(?<![0-9.])[0-9]{1,3}(?:\.[0-9]{1,3}){3}(?![0-9]|\.[0-9])")
IPV6_RE = re.compile(r"(?<![0-9A-Za-z_.:])(?>[0-9A-Fa-f.:]{2,})(?![0-9A-Za-z_])")
FOLDER_RE = re.compile(r"/home/|/Users/|(?i:(?<![A-Za-z])[A-Za-z]:(?:\\+|/)users(?:\\+|/))")
FOLDER_NAME_RE = re.compile(r"[^\s/\\\"'`<>(){}\[\],;:|*$%]*")
SID_RE = re.compile(r"(?<![A-Za-z0-9-])[Ss]-1-5-21(?:-[0-9]+)+")
KEY_RE = re.compile("-" * 5 + r"BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY" + "-" * 5)

Result = namedtuple("Result", "ok title detail offences unseen", defaults=((), None))
Pin = namedtuple("Pin", "repository commit version")


class Unknown(Exception):
    """What is installed cannot say which engine it is: the answer NOT KNOWN."""


def _show(value):
    return "'" + value + "'"


def _read(root, path):
    try:
        with open(os.path.join(root, path), "rb") as handle:
            return handle.read()
    except OSError:
        return None


def _numbered(data):
    return enumerate(data.split(b"\n"), 1)


def _result(title, offences, read, unseen=None):
    offences = tuple(offences)
    if offences:
        return Result(False, title, "%d offence(s) in %d files read" % (len(offences), read), offences, unseen)
    return Result(True, title, "%d files read" % read, (), unseen)


# --- (a) ---------------------------------------------------------------------------------------------------------
def check_handoff(root, files):
    if HANDOFF not in files:
        return Result(False, TITLE_A, "HANDOFF.md is not in the tracked tree")
    data = _read(root, HANDOFF)
    if data is None:
        return Result(False, TITLE_A, "HANDOFF.md is tracked but cannot be read")
    count = len(data.splitlines())
    if count > HANDOFF_MAX_LINES:
        offence = "HANDOFF.md:%d: line %d of %d; at most %d" % (
            HANDOFF_MAX_LINES + 1, HANDOFF_MAX_LINES + 1, count, HANDOFF_MAX_LINES)
        return Result(False, TITLE_A, "%d lines" % count, (offence,))
    return Result(True, TITLE_A, "%d lines" % count)


# --- (b) ---------------------------------------------------------------------------------------------------------
def check_ascii(root, files):
    offences, read = [], 0
    for path in files:
        if path.startswith(ASCII_FREE):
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
    """An address of the documentation ranges, loopback, or the unspecified address."""
    if address.version == 6 and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    if address.is_loopback or address.is_unspecified:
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


def _url_offences(authority, after):
    found = []
    authority = authority.rstrip(".,;:!")
    if "@" in authority:
        found.append("a URL carries a user before its host")
        authority = authority.rpartition("@")[2]
    if not authority or after in ("{", "<") or any(sign in authority for sign in "$%*"):
        return found
    host = authority.partition(":")[0].rstrip(".")
    if host and not _is_address(host) and not host_allowed(host):
        found.append("the host of a URL is not a name the gate allows: %s" % _show(host))
    return found


def _ipv6(text):
    for candidate in (text, text.rstrip(".")):
        try:
            return ipaddress.IPv6Address(candidate)
        except ValueError:
            pass
    return None


def _folder_name(rest):
    """The user's name after /home/, /Users/ or <drive>:\\Users\\, or None when it is a placeholder or absent."""
    if not rest or rest[0] in "$*":
        return None
    for opening, closing in (("<", ">"), ("{", "}"), ("%", "%")):
        if rest[0] == opening:
            if rest.find(closing, 1) > 1:
                return None
            rest = rest[1:]
            break
    name = FOLDER_NAME_RE.match(rest).group().rstrip(".")
    if not name or name in PLACEHOLDER_USERS:
        return None
    return name


def name_offences(line):
    """Every real-looking address, host or user's name on one line of text (decision 4 (c))."""
    found, authorities = [], []
    for match in URL_RE.finditer(line):
        authorities.append(match.span(2))
        found.extend(_url_offences(match.group(2), line[match.end():match.end() + 1]))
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
    for match in IPV6_RE.finditer(line):
        text = match.group()
        if text.count(":") < 2:
            continue
        address = _ipv6(text)
        if address is not None and not address_allowed(address):
            found.append("an IPv6 address outside the documentation range: %s" % _show(text.rstrip(".")))
    for match in FOLDER_RE.finditer(line):
        name = _folder_name(line[match.end():])
        if name is not None:
            found.append("the name after %s is not a placeholder: %s" % (match.group(), _show(name)))
    for match in SID_RE.finditer(line):
        if match.group().upper() != MADE_UP_SID:
            found.append("a security identifier of a user that is not the made-up one: %s" % _show(match.group()))
    return found


def check_names(root, files):
    offences, read = [], 0
    for path in files:
        data = _read(root, path)
        if data is None:
            offences.append("%s: tracked but cannot be read" % path)
            continue
        read += 1
        for number, raw in _numbered(data):
            for reason in name_offences(raw.decode("utf-8", "replace")):
                offences.append("%s:%d: %s" % (path, number, reason))
    return _result(TITLE_C, offences, read, NOT_SEEN_BY_C)


# --- (d) ---------------------------------------------------------------------------------------------------------
def check_keys(root, files):
    offences, read = [], 0
    for path in files:
        data = _read(root, path)
        if data is None:
            offences.append("%s: tracked but cannot be read" % path)
            continue
        read += 1
        for number, raw in _numbered(data):
            if KEY_RE.search(raw.decode("latin-1")):
                offences.append("%s:%d: a private key begins here" % (path, number))
    return _result(TITLE_D, offences, read)


# --- (e) ---------------------------------------------------------------------------------------------------------
def read_pin(root):
    """The three words of raqib2/engine.py, read as text: the tree's code is not run to learn them."""
    with open(os.path.join(root, "raqib2", "engine.py"), "rb") as handle:
        tree = ast.parse(handle.read())
    words = {}
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)):
            words[node.targets[0].id] = node.value.value
    return Pin(words["REPOSITORY"], words["COMMIT"], words["VERSION"])


class InstalledEngine:
    """The reader of the installed engine: the version it says of itself, and the record pip wrote of its commit."""

    def __init__(self, module="raqib", distribution="raqib"):
        self.module = module
        self.distribution = distribution

    def version(self):
        try:
            engine = importlib.import_module(self.module)
        except ImportError as exc:
            raise Unknown("no engine is installed (%s cannot be imported: %s)" % (self.module, type(exc).__name__))
        except Exception as exc:
            raise Unknown("the engine fails when it is imported (%s)" % type(exc).__name__)
        version = getattr(engine, "__version__", None)
        if not isinstance(version, str) or not version:
            raise Unknown("the installed engine says no version of itself")
        return version

    def record(self):
        try:
            text = importlib.metadata.distribution(self.distribution).read_text("direct_url.json")
        except importlib.metadata.PackageNotFoundError:
            raise Unknown("no installed distribution named %s is found" % self.distribution)
        except OSError as exc:
            raise Unknown("its direct_url.json cannot be read (%s)" % type(exc).__name__)
        if text is None:
            raise Unknown("its distribution holds no direct_url.json")
        return text


def commit_of(record):
    try:
        data = json.loads(record)
    except ValueError:
        raise Unknown("its direct_url.json is not JSON")
    vcs = data.get("vcs_info") if isinstance(data, dict) else None
    commit = vcs.get("commit_id") if isinstance(vcs, dict) else None
    if not isinstance(commit, str) or not commit:
        raise Unknown("its direct_url.json holds no vcs_info.commit_id")
    return commit


def check_engine(reader, pin):
    """THE PINNED ENGINE, NOT THE PINNED ENGINE or NOT KNOWN, from what `reader` reads (decision 2)."""
    try:
        version = reader.version()
    except Unknown as exc:
        return Result(False, TITLE_E, "%s: %s" % (NOT_KNOWN, exc), (), ENGINE_NOT_CHECKED)
    try:
        commit = commit_of(reader.record())
    except Unknown as exc:
        detail = "%s: the installed engine (version %s) carries no record of its commit: %s" % (
            NOT_KNOWN, _show(version), exc)
        return Result(False, TITLE_E, detail, (), ENGINE_NOT_CHECKED)
    differs = []
    if version != pin.version:
        differs.append("the version differs: installed %s, pinned %s" % (_show(version), _show(pin.version)))
    if commit != pin.commit:
        differs.append("the commit differs: installed %s, pinned %s" % (_show(commit), _show(pin.commit)))
    if differs:
        return Result(False, TITLE_E, "%s: %s" % (NOT_THE_PINNED, "; ".join(differs)), (), ENGINE_NOT_CHECKED)
    detail = "%s: version %s, commit %s" % (THE_PINNED, pin.version, pin.commit)
    return Result(True, TITLE_E, detail, (), ENGINE_NOT_CHECKED)


# --- (f) ---------------------------------------------------------------------------------------------------------
def run_pytest(root):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=root,
                          capture_output=True, env=env)
    return done.returncode, (done.stdout + done.stderr).decode("utf-8", "replace")


def check_tests(root, runner=None, pytest_found=None):
    if pytest_found is None:
        pytest_found = importlib.util.find_spec("pytest") is not None
    if not pytest_found:
        return Result(False, TITLE_F, "pytest is not installed for this Python: the tests cannot run here")
    code, output = (runner or run_pytest)(root)
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    summary = lines[-1].strip("= ") if lines else "pytest said nothing"
    count = re.search(r"([0-9]+) passed", summary)
    if code == 0 and count and int(count.group(1)) > 0:
        return Result(True, TITLE_F, summary)
    offences = tuple(line for line in lines if line.startswith(("FAILED ", "ERROR ")))
    if code == 5:
        return Result(False, TITLE_F, "no test ran (%s)" % summary, offences)
    if code == 0:
        return Result(False, TITLE_F, "the count of tests passed cannot be read (%s)" % summary, offences)
    return Result(False, TITLE_F, "the tests do not pass (pytest exit %d): %s" % (code, summary), offences)


# --- (g) ---------------------------------------------------------------------------------------------------------
def _git_env():
    env = dict(os.environ)
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(name, None)
    return env


def list_tracked(root, git="git"):
    """The tracked files under `root` by `git ls-files`, or None, with the line of check (g)."""
    def run(*args):
        return subprocess.run([git, "-C", root] + list(args), capture_output=True, env=_git_env())
    try:
        top = run("rev-parse", "--show-cdup")
    except OSError as exc:
        return None, Result(False, TITLE_G, "git cannot be run here (%s): the tracked tree cannot be listed"
                            % type(exc).__name__)
    if top.returncode != 0:
        return None, Result(False, TITLE_G, "the root given is not a git checkout")
    if top.stdout.strip():
        return None, Result(False, TITLE_G, "the root given is inside a git checkout but is not its top")
    listed = run("ls-files", "-z")
    if listed.returncode != 0:
        return None, Result(False, TITLE_G, "git ls-files failed (exit %d)" % listed.returncode)
    files = [path for path in listed.stdout.decode("utf-8", "surrogateescape").split("\0") if path]
    if not files:
        return None, Result(False, TITLE_G, "git ls-files lists no file")
    return files, Result(True, TITLE_G, "%d files listed by git ls-files" % len(files))


# --- the gate ----------------------------------------------------------------------------------------------------
def gate(root, reader=None, runner=None, pytest_found=None, pin=None, git="git"):
    """Run every check on the tree at `root`; return the exit code and the lines to print."""
    files, tracked = list_tracked(root, git)
    results = []
    if files is None:
        for title in (TITLE_A, TITLE_B, TITLE_C, TITLE_D):
            results.append(Result(False, title, "cannot run: the tracked tree is not known (see (g))"))
    else:
        results += [check_handoff(root, files), check_ascii(root, files), check_names(root, files),
                    check_keys(root, files)]
    if pin is None:
        try:
            pin = read_pin(root)
        except (OSError, SyntaxError, ValueError, KeyError) as exc:
            pin = exc
    if isinstance(pin, Exception):
        results.append(Result(False, TITLE_E, "the pin cannot be read from raqib2/engine.py (%s)"
                              % type(pin).__name__))
    else:
        results.append(check_engine(reader or InstalledEngine(), pin))
    results.append(check_tests(root, runner, pytest_found))
    results.append(tracked)
    lines = []
    for result in results:
        lines.append("%-4s %s: %s" % ("ok" if result.ok else "FAIL", result.title, result.detail))
        lines.extend("       " + offence for offence in result.offences)
    lines += [NOT_SEEN_BY_C, ENGINE_NOT_CHECKED]
    green = all(result.ok for result in results)
    lines.append("GATE: GREEN" if green else "GATE: RED")
    return (0 if green else 1), lines


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = argv[0] if argv else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    code, lines = gate(root)
    for line in lines:
        print(line.encode("ascii", "backslashreplace").decode("ascii"))
    return code


if __name__ == "__main__":
    sys.exit(main())
