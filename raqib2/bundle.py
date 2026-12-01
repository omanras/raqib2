"""The bundles (ADR-0005 decision 3, Amendment A-7), made by tools/build.sh: the standard library alone, no network.

Two bundles, apart:
- raqib2-<version>-linux-agent/: the endpoint's. The wheel of raqib2, built here from the tree, and the engine's,
  built here from engine/: pure wheels alone, for any Python from 3.11. install-agent.sh, uninstall.sh, README.
- raqib2-<version>-linux-server-cp3XY-<machine>/: a server's, for one CPython version and one machine, both named
  in the folder's name (--python X.Y; the build's own Python where it is not given). raqib2, the engine, and the
  server's dependencies at their exact versions with what they need. install-server.sh, uninstall.sh, README.
ADR-0007 decision 5: a server's bundle carries the endpoint's bundle of the same number, whole, as one tar file under
endpoint/ (its members in a fixed order, owned by root, of fixed modes and time: the same bytes from the same
tree), with its digest beside it (NAME.tar.sha256); install-server.sh places both in the console's state.
ADR-0010 F-3, G-7: with --windows-bundle FILE it carries the Windows endpoint's bundle of the same number beside it,
whole (NAME.zip, made first by --windows, which writes no digest of it): its digest, NAME.zip.sha256, is made here, at
the carry, of the bytes read then - nothing holds them to what --windows made but the build that runs both. Without
it the build says that it carries none.
Each holds wheels/, WHEELS (the plain names of the wheels its install takes, in order), TARGET (the Python and the
machine its wheels are for, or "any") and SHA256SUMS of every other file. No signature (open decision O-5).

What is needed is read from the build's Python: each distribution named, at the version installed there, and what
its metadata requires - a requirement under an extra is not followed, one under another marker is followed where
the build's Python has it installed. A wheel is taken from a folder given (--wheels DIR), from pip's own cache, or
from the folder tools/build.sh --fetch filled (--fetched DIR: the one network act of a build, never of an install,
done by pip download in tools/build.sh, not here). Every wheel's members are hashed against its own RECORD first;
a wheel whose bytes differ from it is not taken. A wheel is then taken where its files are the files installed in
the build's Python (the files the tests ran on), or where its digest is its line in the lock file
(packaging/linux/wheels.lock). A wheel that differs from its line stops the build. A wheel of the fetched folder
that has no line yet is given one, written to the lock file once both bundles are whole. The engine is never
taken from the index nor from a Python: its wheel is built here from engine/, as raqib2's is from the tree
(ADR-0006 A-4). Where a wheel cannot be had, the build stops and names it, and leaves no
bundle half made.

ADR-0010 decision 4, Amendment A-1: `tools/build.sh --windows` makes the Windows endpoint's bundle apart, on any
system: dist/raqib2-<version>-windows-agent-x64.zip (build_windows). python.org's package for embedding, named with
its version and sha256 in packaging/windows/python.lock, is taken from a folder given (--package DIR) or from the
folder tools/build.sh --windows --fetch filled from python.org (the one network act, by curl in tools/build.sh, not
here, following no redirect); one whose digest differs is refused, and where it was fetched, removed. ADR-0010 B-6:
the package is read once, its digest taken and its members unpacked from those same bytes; every member's name is
checked, the engine wheel's and ours too, and two members of one name are refused. It is unpacked as it comes under python/; raqib2's agent-side code and
the engine's package (its wheel, built here from engine/, unpacked) lie under app/ with packaging/windows/__main__.py.
No pip, no venv, and no file an interpreter reads at its start is written.
"""

import argparse
import base64
import csv
import hashlib
import importlib.metadata
import io
import json
import os
import platform
import re
import shutil
import sys
import tarfile
import tomllib
import zipfile

TREE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGING = ("packaging", "linux")
LOCK = PACKAGING + ("wheels.lock",)
SCRIPTS = ("install-server.sh", "install-agent.sh", "uninstall.sh")
AGENT_SCRIPTS = ("install-agent.sh", "uninstall.sh")
SERVER_SCRIPTS = ("install-server.sh", "uninstall.sh")
README = "README"
ENDPOINT = "endpoint"                  # ADR-0007 decision 5: the folder of a server's bundle that carries the endpoint's
SUMS, WHEELS, TARGET = "SHA256SUMS", "WHEELS", "TARGET"
FETCHED_MACHINE = "x86_64"             # what tools/build.sh --fetch asks of the index: manylinux, x86_64
STAMP = (1980, 1, 1, 0, 0, 0)          # every entry of the wheel built here: the same bytes from the same tree
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
EXACT = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9][0-9A-Za-z.+!-]*)\Z")
PYTHON_RE = re.compile(r"3\.([0-9]{1,2})\Z")
LOCK_LINE = re.compile(r"([a-z0-9][a-z0-9-]*)==(\S+) (\S+) ([0-9a-f]{64})\Z")


class Refused(Exception):
    """The build stops, in words."""


def normal(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def read_text(tree, *parts):
    with open(os.path.join(tree, *parts), encoding="utf-8") as handle:
        return handle.read()


def word_of(text, name):
    found = re.search(r'^%s = "([^"]+)"' % name, text, re.M)
    if not found:
        raise Refused("%s is not said where it is looked for" % name)
    return found.group(1)


def version_of(tree):
    return word_of(read_text(tree, "raqib2", "__init__.py"), "__version__")


def engine_version_of(tree):
    return word_of(read_text(tree, "engine", "raqib", "__init__.py"), "__version__")


def project_of(tree):
    with open(os.path.join(tree, "pyproject.toml"), "rb") as handle:
        return tomllib.load(handle)["project"]


def target_of(python=None, fetched=False):
    """((3, minor), machine) of a server's bundle: --python X.Y, or the build's own Python; the machine is the
    index's x86_64 where wheels are fetched, else this one's."""
    if python is None:
        minor = sys.version_info[1]
    else:
        found = PYTHON_RE.match(python)
        if not found or int(found.group(1)) < 11:
            raise Refused("--python %s: a CPython version from 3.11, as 3.13" % python)
        minor = int(found.group(1))
    return (3, minor), (FETCHED_MACHINE if fetched else platform.machine())


def names_of(tree, version, target):
    (_major, minor), machine = target
    return ("raqib2-%s-linux-agent" % version, "raqib2-%s-linux-server-cp3%d-%s" % (version, minor, machine))


# raqib2's own wheel

def own_files(tree):
    """What the wheel of raqib2 holds of the tree: its modules, and the server's templates and stylesheet."""
    found = []
    for base, folders, names in os.walk(os.path.join(tree, "raqib2")):
        folders[:] = sorted(f for f in folders if f != "__pycache__")
        rel = os.path.relpath(base, tree).replace(os.sep, "/")
        for name in sorted(names):
            if name.endswith(".py") or (rel == "raqib2/server/templates" and name.endswith(".html")) or (
                    rel == "raqib2/server/static" and name.endswith(".css")):
                found.append(rel + "/" + name)
    return found


def metadata_text(project, version):
    lines = ["Metadata-Version: 2.1", "Name: raqib2", "Version: %s" % version,
             "Summary: %s" % project.get("description", ""), "Requires-Python: %s" % project["requires-python"]]
    lines += ["Requires-Dist: %s" % line for line in project.get("dependencies", [])]
    for extra, requirements in sorted(project.get("optional-dependencies", {}).items()):
        lines.append("Provides-Extra: %s" % extra)
        lines += ['Requires-Dist: %s; extra == "%s"' % (line, extra) for line in requirements]
    return "\n".join(lines) + "\n"


def entry(name, data):
    info = zipfile.ZipInfo(name, STAMP)
    info.external_attr = 0o644 << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    return info, data


def record_hash(data):
    return "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode("ascii").rstrip("=")


def make_wheel(tree, folder):
    """The wheel of raqib2, py3-none-any, built from the tree with no build tool and no network; returns its path."""
    project, version = project_of(tree), version_of(tree)
    entries = []
    for rel in own_files(tree):
        with open(os.path.join(tree, *rel.split("/")), "rb") as handle:
            entries.append(entry(rel, handle.read()))
    scripts = "".join("%s = %s\n" % pair for pair in sorted(project.get("scripts", {}).items()))
    return pack(folder, "raqib2", version, entries, metadata_text(project, version), "[console_scripts]\n" + scripts)


# the engine's wheel (ADR-0006 A-4)

ENGINE_METADATA = ("Metadata-Version: 2.1\nName: raqib\nVersion: %s\nSummary: The engine of Raqib 2, an external watcher "
                   "for AI agents, brought in from the public Raqib (ADR-0006)\nLicense: CC0-1.0\n"
                   "Requires-Python: >=3.11\n")
ENGINE_POINTS = "[console_scripts]\nraqib = raqib.cli:main\n\n[gui_scripts]\nraqib-app = raqib.app:gui_main\n"


def engine_files(tree):
    """What the engine's wheel holds of engine/raqib/: its modules, and the package data its own packaging named
    (the endpoints' catalog, the rules' catalog, the inventories its threshold measure replays)."""
    found, top = [], os.path.join(tree, "engine")
    for base, folders, names in os.walk(os.path.join(top, "raqib")):
        folders[:] = sorted(f for f in folders if f != "__pycache__")
        rel = os.path.relpath(base, top).replace(os.sep, "/")
        for name in sorted(names):
            path = rel + "/" + name
            if name.endswith(".py") or path in ("raqib/discover/endpoints.yaml", "raqib/rules/hostdata/inventories.json") \
                    or (rel == "raqib/rules/catalog" and name.endswith(".yaml")):
                found.append(path)
    return found


def make_engine_wheel(tree, folder):
    """ADR-0006 A-4: the engine's wheel, py3-none-any, built from engine/ with no build tool and no network, its
    licence in its dist-info; returns its path."""
    version = engine_version_of(tree)
    entries = []
    for rel in engine_files(tree):
        with open(os.path.join(tree, "engine", *rel.split("/")), "rb") as handle:
            entries.append(entry(rel, handle.read()))
    with open(os.path.join(tree, "engine", "LICENSE"), "rb") as handle:
        entries.append(entry("raqib-%s.dist-info/LICENSE" % version, handle.read()))
    return pack(folder, "raqib", version, entries, ENGINE_METADATA % version, ENGINE_POINTS)


def pack(folder, name, version, entries, metadata, points):
    """A wheel py3-none-any of the entries given and its dist-info, the same bytes from the same entries."""
    info = "%s-%s.dist-info" % (name, version)
    entries = list(entries)
    entries.append(entry(info + "/METADATA", metadata.encode("utf-8")))
    entries.append(entry(info + "/WHEEL", b"Wheel-Version: 1.0\nGenerator: raqib2.bundle\nRoot-Is-Purelib: true\n"
                                          b"Tag: py3-none-any\n"))
    entries.append(entry(info + "/entry_points.txt", points.encode("ascii")))
    record = io.StringIO()
    writer = csv.writer(record, lineterminator="\n")
    for zinfo, data in entries:
        writer.writerow([zinfo.filename, record_hash(data), len(data)])
    writer.writerow([info + "/RECORD", "", ""])
    entries.append(entry(info + "/RECORD", record.getvalue().encode("utf-8")))
    path = os.path.join(folder, "%s-%s-py3-none-any.whl" % (name, version))
    with zipfile.ZipFile(path, "w") as archive:
        for zinfo, data in entries:
            archive.writestr(zinfo, data)
    return path


# the wheels found with no network

def members_whole(archive, info, rows):
    """A-7: every member of the wheel hashed against its own RECORD: each named there with its sha256 and of that
    digest, and nothing named there missing. The RECORD itself, and its signatures, are named with no hash."""
    listed = {row[0]: (row[1] if len(row) > 1 else "") for row in rows if row}
    unhashed = {info + "/RECORD", info + "/RECORD.jws", info + "/RECORD.p7s"}
    names = set()
    for member in archive.infolist():
        if member.is_dir():
            continue
        names.add(member.filename)
        want = listed.get(member.filename)
        if member.filename in unhashed and not want:
            continue
        if not want or not want.startswith("sha256="):
            return False
        if record_hash(archive.read(member.filename)) != want:
            return False
    return all(name in names for name, digest in listed.items() if digest)


def facts_of(path):
    """(name, version, tags, the RECORD's (path, hash) pairs, its members whole) of a wheel at path, read from its
    own dist-info; None where path is not a wheel."""
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            infos = sorted({n.split("/")[0] for n in names if n.count("/") == 1 and n.split("/")[0].endswith(
                ".dist-info")})
            if len(infos) != 1:
                return None
            meta = archive.read(infos[0] + "/METADATA").decode("utf-8", "replace")
            wheel = archive.read(infos[0] + "/WHEEL").decode("utf-8", "replace")
            record = archive.read(infos[0] + "/RECORD").decode("utf-8", "replace")
            rows = list(csv.reader(io.StringIO(record)))
            whole = members_whole(archive, infos[0], rows)
    except (OSError, KeyError, zipfile.BadZipFile, ValueError, csv.Error):
        return None
    name = re.search(r"^Name: *(\S+)", meta, re.M)
    version = re.search(r"^Version: *(\S+)", meta, re.M)
    tags = re.findall(r"^Tag: *(\S+)", wheel, re.M)
    if not name or not version or not tags:
        return None
    pairs = {(row[0], row[1]) for row in rows if len(row) >= 2 and row[1]}
    return name.group(1), version.group(1), tags, pairs, whole


def kept_pairs(pairs):
    """The files of a distribution that a wheel and its install hold alike: not its dist-info, nothing installed
    outside its own folder (scripts, data), no byte-code."""
    return {(p, h) for p, h in pairs if ".dist-info/" not in p and not p.startswith("../") and ".data/" not in p
            and not p.endswith(".pyc")}


def installed_pairs(dist):
    return {(str(f).replace(os.sep, "/"), "%s=%s" % (f.hash.mode, f.hash.value)) for f in (dist.files or [])
            if f.hash is not None}


def file_name(name, version, tags):
    parts = [[], [], []]
    for tag in tags:
        for i, part in enumerate(tag.split("-")):
            if part not in parts[i]:
                parts[i].append(part)
    return "%s-%s-%s.whl" % (re.sub(r"[-.]+", "_", name), version, "-".join(".".join(p) for p in parts))


def tag_fits(tag, version_info=None, machine=None):
    """A wheel's tag a Python takes: pure, abi3 of an earlier CPython, or that CPython's own; any platform, or
    that Linux machine's."""
    v = version_info or sys.version_info
    machine = machine or platform.machine()
    parts = tag.split("-")
    if len(parts) != 3:
        return False
    py, abi, plat = parts
    mine = "cp%d%d" % (v[0], v[1])
    fits = (py in ("py3", "py%d%d" % (v[0], v[1])) and abi == "none") or (py == mine and abi in (mine, "none")) or (
        abi == "abi3" and py.startswith("cp3") and py[3:].isdigit() and int(py[3:]) <= v[1])
    return fits and (plat == "any" or ((plat.startswith("manylinux") or plat.startswith("linux_"))
                                       and plat.endswith("_" + machine)))


def pure(tags):
    return all(tag.split("-")[1:] == ["none", "any"] for tag in tags)


def tag_key(tags):
    return ".".join(sorted(set(tags)))


def digest_of(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def candidates(folders, pip_cache, fetched=None):
    """(path, where, facts) of every wheel in the folders given, pip's cache and the fetched folder, read with no
    network."""
    places = [(folder, "the folder given") for folder in folders]
    if fetched:
        places.append((fetched, "the folder tools/build.sh --fetch filled"))
    if pip_cache:
        places += [(os.path.join(pip_cache, "wheels"), "pip's cache (its wheels)"),
                   (os.path.join(pip_cache, "http-v2"), "pip's cache (a body of its http cache)"),
                   (os.path.join(pip_cache, "http"), "pip's cache (a body of its http cache)")]
    for folder, where in places:
        for base, folders_, names in os.walk(folder):
            folders_.sort()
            for name in sorted(names):
                if name.endswith(".whl") or (where.endswith("http cache)") and name.endswith(".body")):
                    path = os.path.join(base, name)
                    facts = facts_of(path)
                    if facts is not None:
                        yield path, where, facts


# the lock file

def lock_read(path):
    """{(name, version, tag key): sha256} of the lock file; a line not of its form stops the build."""
    lines = {}
    if not os.path.exists(path):
        return lines
    with open(path, encoding="ascii") as handle:
        for n, line in enumerate(handle, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            found = LOCK_LINE.match(line)
            if not found:
                raise Refused("the lock file %s, line %d, is not of the form `name==version tags sha256`" % (path, n))
            lines[(found.group(1), found.group(2), found.group(3))] = found.group(4)
    return lines


def lock_write(path, lines):
    with open(path, "w", encoding="ascii", newline="\n") as handle:
        handle.write("# The wheels a bundle may take by digest (ADR-0005 A-7), written by tools/build.sh --fetch:\n"
                     "# name==version, the wheel's tags, its sha256. A wheel that differs from its line is refused.\n")
        for (name, version, tags), digest in sorted(lines.items()):
            handle.write("%s==%s %s %s\n" % (name, version, tags, digest))


# what is needed, from the build's Python

def needed(tree, find=importlib.metadata.distribution):
    """[(name, version, role, the distribution)] in order: the server's extras and what they need (role "server");
    the notes said beside. The engine is no root: its wheel is built from engine/ and needs nothing (ADR-0006 A-4)."""
    extras = project_of(tree).get("optional-dependencies", {})
    roots = []
    for extra, must in (("server", True), ("postgresql", False)):
        for line in extras.get(extra, []):
            match = EXACT.match(line)
            if not match:
                raise Refused("the extra %s names %r at no one exact version" % (extra, line))
            roots.append((match.group(1), match.group(2), "server", must))
    out, seen, notes = [], {}, []
    queue = []
    for name, version, role, must in roots:
        try:
            dist = find(name)
        except importlib.metadata.PackageNotFoundError:
            if must:
                raise Refused("%s is not installed in the build's Python: its wheel's version cannot be read" % name)
            notes.append("%s is not installed in the build's Python: the bundle holds no %s" % (name, name))
            continue
        if dist.version != version:
            raise Refused("%s %s is installed in the build's Python, not %s, the version named" % (
                name, dist.version, version))
        queue.append((dist, role))
    while queue:
        dist, role = queue.pop(0)
        key = normal(dist.metadata["Name"])
        if key in seen:
            if role == "agent":
                seen[key][2] = "agent"
            continue
        seen[key] = [dist.metadata["Name"], dist.version, role, dist]
        out.append(key)
        for requirement in dist.requires or []:
            text, _semi, marker = requirement.partition(";")
            if "extra" in marker:
                continue
            name = NAME_RE.match(text.strip()).group()
            try:
                queue.append((find(name), role))
            except importlib.metadata.PackageNotFoundError:
                if marker.strip():
                    notes.append("%s (needed by %s where %s) is not installed in the build's Python: taken as not "
                                 "needed here" % (name, dist.metadata["Name"], marker.strip()))
                    continue
                raise Refused("%s, which %s needs, is not installed in the build's Python" % (
                    name, dist.metadata["Name"]))
    return [tuple(seen[key]) for key in out], notes


def pick(name, version, dist, found, target, lock, added, say=print):
    """The wheel of name at version for target whose members are whole and whose files are those installed, or
    whose digest is its lock line (or, from the fetched folder, given a line now); pure ones first. None where
    there is none; a wheel that differs from its line stops the build."""
    (_major, minor), machine = target
    want = kept_pairs(installed_pairs(dist))
    engine = normal(name) == "raqib"
    fitting = []
    for path, where, (got_name, got_version, tags, pairs, whole) in found:
        if normal(got_name) != normal(name) or got_version != version:
            continue
        if not any(tag_fits(tag, (3, minor), machine) for tag in tags):
            continue
        if not whole:
            say("not taken: %s (%s): its members are not those its own RECORD names" % (os.path.basename(path), where))
            continue
        key = (normal(name), version, tag_key(tags))
        digest = digest_of(path)
        line = lock.get(key, added.get(key))
        if line is not None and line != digest:
            raise Refused("%s (%s) differs from its line in the lock file: refused" % (os.path.basename(path), where))
        installed = kept_pairs(pairs) == want
        fetched = where.startswith("the folder tools/build.sh --fetch")
        if engine and not installed:
            continue
        if installed or line == digest or (fetched and line is None):
            fitting.append((not pure(tags), not installed, path, where, tags, key, digest, line is None and fetched))
    if not fitting:
        return None
    _impure, _not_installed, path, where, tags, key, digest, new = min(fitting)
    if new:
        added[key] = digest
    return path, where, tags


def sums_of(folder):
    """SHA256SUMS of every file under folder but itself, in the form `sha256sum -c` reads."""
    lines = []
    for base, folders, names in os.walk(folder):
        folders.sort()
        for name in sorted(names):
            path = os.path.join(base, name)
            rel = os.path.relpath(path, folder).replace(os.sep, "/")
            if rel == SUMS:
                continue
            with open(path, "rb") as handle:
                lines.append("%s  %s\n" % (hashlib.sha256(handle.read()).hexdigest(), rel))
    return "".join(sorted(lines, key=lambda line: line[66:]))


def write_sums(folder):
    with open(os.path.join(folder, SUMS), "w", encoding="ascii", newline="\n") as handle:
        handle.write(sums_of(folder))


def pack_tar(folder, top, path):
    """The folder as one tar file under the name top: members in order, root's, of fixed modes and time."""
    stamp = 315532800   # STAMP, in seconds
    with tarfile.open(path, "w", format=tarfile.USTAR_FORMAT) as tar:
        found = [(top, folder)]
        for base, folders, names in os.walk(folder):
            folders.sort()
            rel = os.path.relpath(base, folder)
            for name in sorted(folders) + sorted(names):
                found.append(("/".join(part for part in (top, "" if rel == "." else rel.replace(os.sep, "/"), name)
                                       if part), os.path.join(base, name)))
        for name, full in sorted(found):
            info = tar.gettarinfo(full, name)
            info.uid = info.gid = 0
            info.uname = info.gname = "root"
            info.mtime = stamp
            info.mode = 0o755 if info.isdir() or name.endswith(".sh") else 0o644
            if info.isdir():
                tar.addfile(info)
            else:
                with open(full, "rb") as handle:
                    tar.addfile(info, handle)


def carry_endpoint(agent_work, agent_name, server_work):
    """ADR-0007 decision 5: the endpoint's bundle, whole, into the server's, with its digest; returns the digest."""
    os.makedirs(os.path.join(server_work, ENDPOINT))
    path = os.path.join(server_work, ENDPOINT, agent_name + ".tar")
    pack_tar(agent_work, agent_name, path)
    digest = digest_of(path)
    with open(path + ".sha256", "w", encoding="ascii", newline="\n") as handle:
        handle.write("%s  %s\n" % (digest, agent_name + ".tar"))
    return digest


def carry_windows(path, version, server_work):
    """ADR-0010 F-3, G-7: the Windows endpoint's bundle of the same number, built by tools/build.sh --windows and given
    by --windows-bundle FILE, carried whole into the server's beside the Linux one's, with its digest - made HERE, at
    the carry, of the bytes read once (--windows writes none): of its one name, a zip whose every member's name is
    plain whole (name_checked: each part a plain name, no `..`, no root, no drive, no back slash, none twice) and
    lies under its one folder, and that holds its install.cmd. Returns the digest; Refused in words for anything
    else."""
    name = windows_name(version) + ".zip"
    if os.path.basename(path) != name:
        raise Refused("--windows-bundle %s: not the Windows endpoint's bundle of this number, %s" % (path, name))
    with open(path, "rb") as handle:
        data = handle.read(WINDOWS_MOST + 1)
    if len(data) > WINDOWS_MOST:
        raise Refused("--windows-bundle %s: larger than %d bytes" % (path, WINDOWS_MOST))
    top = windows_name(version) + "/"
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = archive.namelist()
    except (zipfile.BadZipFile, ValueError):
        raise Refused("--windows-bundle %s: not a zip" % path) from None
    seen = set()
    for member in names:
        name_checked(member.rstrip("/"), seen, "--windows-bundle %s" % path)
    if not names or any(not n.startswith(top) for n in names) or top + "install.cmd" not in names:
        raise Refused("--windows-bundle %s: not the Windows endpoint's bundle: its members do not all lie under %s, "
                      "or it holds no install.cmd" % (path, top))
    target = os.path.join(server_work, ENDPOINT, name)
    with open(target, "xb") as handle:
        handle.write(data)
    digest = hashlib.sha256(data).hexdigest()
    with open(target + ".sha256", "w", encoding="ascii", newline="\n") as handle:
        handle.write("%s  %s\n" % (digest, name))
    return digest


def fill(tree, work, wheels, scripts, target_line):
    for name in scripts + (README,):
        shutil.copyfile(os.path.join(tree, *PACKAGING, name), os.path.join(work, name))
        os.chmod(os.path.join(work, name), 0o755 if name.endswith(".sh") else 0o644)
    with open(os.path.join(work, WHEELS), "w", encoding="ascii", newline="\n") as handle:
        handle.write("".join("%s\n" % name for name in wheels))
    with open(os.path.join(work, TARGET), "w", encoding="ascii", newline="\n") as handle:
        handle.write(target_line + "\n")
    write_sums(work)


def needed_from_index(tree, find=importlib.metadata.distribution):
    """What tools/build.sh --fetch asks of the index: name==version of every wheel a server's bundle needs but
    raqib2's own and the engine's."""
    wanted, _notes = needed(tree, find)
    return ["%s==%s" % (name, version) for name, version, _role, _dist in wanted if normal(name) != "raqib"]


def build(tree, out, folders=(), pip_cache=None, find=importlib.metadata.distribution, say=print, python=None,
          fetched=None, lock_path=None, windows=None):
    """The two bundles under out, both whole or neither; returns (the endpoint's folder, the server's folder).
    windows: the Windows endpoint's bundle of this number (ADR-0010 F-3), carried in the server's; without it the
    build says that the server's bundle carries none."""
    version = version_of(tree)
    target = target_of(python, fetched is not None)
    (_major, minor), machine = target
    finals = [os.path.join(out, name) for name in names_of(tree, version, target)]
    works = [final + ".partial" for final in finals]
    lock_path = lock_path or os.path.join(tree, *LOCK)
    lock, added = lock_read(lock_path), {}
    try:
        for work in works:
            shutil.rmtree(work, ignore_errors=True)
            os.makedirs(os.path.join(work, "wheels"))
        own = os.path.basename(make_wheel(tree, os.path.join(works[0], "wheels")))
        shutil.copyfile(os.path.join(works[0], "wheels", own), os.path.join(works[1], "wheels", own))
        say("raqib2's own wheel, built from the tree: %s" % own)
        engine = os.path.basename(make_engine_wheel(tree, os.path.join(works[0], "wheels")))
        shutil.copyfile(os.path.join(works[0], "wheels", engine), os.path.join(works[1], "wheels", engine))
        say("the engine's wheel, built from engine/: %s" % engine)
        wanted, notes = needed(tree, find)
        for note in notes:
            say("note: %s" % note)
        found = list(candidates(folders, pip_cache, fetched))
        lists, impure = [[own, engine], [own, engine]], False
        for name, got, role, dist in wanted:
            chosen = pick(name, got, dist, found, target, lock, added, say)
            if chosen is None:
                raise Refused("no wheel of %s %s for CPython 3.%d on %s could be had: none whose members are whole "
                              "and whose files are those installed, or whose digest is its lock line, is in %s; give "
                              "one by --wheels DIR%s" % (
                                  name, got, minor, machine, "the folders given and pip's cache" if pip_cache else
                                  "the folders given", "" if normal(name) == "raqib" else ", or build with --fetch"))
            path, where, tags = chosen
            target_name = file_name(name, got, tags)
            if role == "agent":
                if not pure(tags):
                    raise Refused("%s: the endpoint's bundle holds pure wheels alone" % target_name)
                shutil.copyfile(path, os.path.join(works[0], "wheels", target_name))
                lists[0].append(target_name)
            impure = impure or not pure(tags)
            shutil.copyfile(path, os.path.join(works[1], "wheels", target_name))
            lists[1].append(target_name)
            say("%s %s (%s): %s, from %s" % (name, got, role, target_name, where))
        fill(tree, works[0], lists[0], AGENT_SCRIPTS, "agent any")
        carried = carry_endpoint(works[0], os.path.basename(finals[0]), works[1])
        say("the endpoint's bundle, carried whole in the server's: %s/%s.tar (SHA-256 %s)" % (
            ENDPOINT, os.path.basename(finals[0]), carried))
        if windows:
            carried = carry_windows(windows, version, works[1])
            say("the Windows endpoint's bundle, carried whole in the server's: %s/%s.zip (SHA-256 %s)" % (
                ENDPOINT, windows_name(version), carried))
        else:
            say("the server's bundle carries no Windows endpoint's bundle: Windows cannot be added from its console "
                "(build it by tools/build.sh --windows, and give it here by --windows-bundle FILE)")
        fill(tree, works[1], lists[1], SERVER_SCRIPTS, "server 3.%d %s" % (minor, machine) if impure else
             "server any")
        if added:
            lock.update(added)
            lock_write(lock_path, lock)
            say("the lock file %s: %d line(s) added" % (lock_path, len(added)))
        for work, final in zip(works, finals):
            if os.path.lexists(final):
                shutil.rmtree(final)
            os.replace(work, final)
    except BaseException:
        for work in works:
            shutil.rmtree(work, ignore_errors=True)
        raise
    for final in finals:
        say("the bundle: %s (no signature: open decision O-5)" % final)
    return tuple(finals)


# the Windows endpoint's bundle (ADR-0010 decision 4, Amendment A-1)

WINDOWS = ("packaging", "windows")
PYTHON_LOCK = WINDOWS + ("python.lock",)
WINDOWS_MAIN = "__main__.py"
WINDOWS_COMMANDS = ("install.cmd", "uninstall.cmd")   # ADR-0010 C-4: the bundle's two commands, beside its README
WINDOWS_MACHINE = "x64"
PYTHON_LOCK_LINE = re.compile(r"(python-([0-9]+\.[0-9]+\.[0-9]+)-embed-amd64\.zip) ([0-9]+\.[0-9]+\.[0-9]+) "
                              r"([0-9a-f]{64})\Z")
PYTHON_ORG = ("www", "python", "org")   # python.org's own host, said in parts (the address is made, not written)
PACKAGE_MOST = 64 * 1024 * 1024         # the bytes of the package, and of all it unpacks to, at most
WINDOWS_MOST = 256 * 1024 * 1024        # F-3: the Windows endpoint's bundle carried, at most (the console's bound)
MEMBER = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+-]*\Z")


def python_lock_read(path):
    """(the package's file name, its version, its sha256) of packaging/windows/python.lock: one line of its form,
    the version in the name its own; anything else stops the build."""
    found = []
    with open(path, encoding="ascii") as handle:
        for n, line in enumerate(handle, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            match = PYTHON_LOCK_LINE.match(line)
            if not match or match.group(2) != match.group(3):
                raise Refused("the lock file %s, line %d, is not of the form `python-X.Y.Z-embed-amd64.zip X.Y.Z "
                              "sha256`" % (path, n))
            found.append((match.group(1), match.group(3), match.group(4)))
    if len(found) != 1:
        raise Refused("the lock file %s holds %d lines of a package, not one" % (path, len(found)))
    return found[0]


def package_address(name, version):
    """Where --fetch takes the package from: python.org's ftp/python/<version>/<name>, by https."""
    return "https" + "://" + ".".join(PYTHON_ORG) + "/ftp/python/%s/%s" % (version, name)


def windows_name(version):
    return "raqib2-%s-windows-agent-%s" % (version, WINDOWS_MACHINE)


def agent_side(tree):
    """raqib2's agent-side code: its modules at the package's top, not the server's."""
    return [rel for rel in own_files(tree) if rel.count("/") == 1 and rel.endswith(".py")]


def name_checked(name, seen, what):
    """B-6: a member's name, relative, each part a plain name (no `..`, no root, no drive, no back slash), not seen
    before; else Refused in words."""
    if not isinstance(name, str) or not name or not all(MEMBER.match(part) for part in name.split("/")):
        raise Refused("%s's member %r is not of plain names: refused" % (what, str(name)[:80]))
    if name in seen:
        raise Refused("%s holds two members named %r: refused" % (what, name[:80]))
    seen.add(name)
    return name


def unpack_package(data, folder):
    """The package's members, from its bytes as read once, written under folder as they come: each a plain file of
    a plain name, no folder, no link, no name twice, the bytes its own (the archive's own check of each); returns
    their names."""
    names, total, seen = [], 0, set()
    with zipfile.ZipFile(io.BytesIO(data)) as package:
        for info in package.infolist():
            kind = (info.external_attr >> 16) & 0o170000
            if info.is_dir() or not MEMBER.match(info.filename) or kind not in (0, 0o100000):
                raise Refused("the package's member %r is not a plain file of a plain name: refused" %
                              info.filename[:80])
            name_checked(info.filename, seen, "the package")
            total += info.file_size
            if total > PACKAGE_MOST:
                raise Refused("the package unpacks to more than %d bytes: refused" % PACKAGE_MOST)
            target = os.path.join(folder, info.filename)
            with package.open(info) as source, open(target, "xb") as handle:
                shutil.copyfileobj(source, handle)
            names.append(info.filename)
    return names


def zip_folder(folder, top, path):
    """The folder as one zip under the name top: its files in order, of a fixed time and mode."""
    with zipfile.ZipFile(path, "w") as archive:
        found = []
        for base, folders, names in os.walk(folder):
            folders.sort()
            for name in names:
                full = os.path.join(base, name)
                found.append((top + "/" + os.path.relpath(full, folder).replace(os.sep, "/"), full))
        for name, full in sorted(found):
            with open(full, "rb") as handle:
                archive.writestr(*entry(name, handle.read()))


def build_windows(tree, out, folders=(), fetched=None, lock_path=None, say=print):
    """dist/raqib2-<version>-windows-agent-x64.zip, whole or not at all: the package (its digest its lock line)
    unpacked as it comes under python/, raqib2's agent-side code and the engine's package unpacked under app/ with
    our __main__.py, TARGET, README and SHA256SUMS of every file. Returns its path."""
    version = version_of(tree)
    name, python_version, digest = python_lock_read(lock_path or os.path.join(tree, *PYTHON_LOCK))
    places = [(folder, "the folder given") for folder in folders]
    if fetched:
        places.append((fetched, "the folder tools/build.sh --fetch filled"))
    found = [(os.path.join(folder, name), where) for folder, where in places
             if os.path.isfile(os.path.join(folder, name))]
    if not found:
        raise Refused("no %s could be had: give the folder that holds it by --package DIR, or build with --fetch"
                      % name)
    path, where = found[0]
    with open(path, "rb") as handle:   # B-6: read once; the digest and the members are of these bytes
        data = handle.read(PACKAGE_MOST + 1)
    got = hashlib.sha256(data).hexdigest()
    if len(data) > PACKAGE_MOST or got != digest:
        if fetched and where.startswith("the folder tools/build.sh --fetch"):
            os.unlink(path)   # B-6: what was fetched and refused is removed
        if len(data) > PACKAGE_MOST:
            raise Refused("%s (%s) is larger than %d bytes: refused" % (name, where, PACKAGE_MOST))
        raise Refused("%s (%s) differs from its line in the lock file: its sha256 is %s, not %s: refused%s" % (
            name, where, got, digest, "; the file fetched is removed" if fetched and where.startswith(
                "the folder tools/build.sh --fetch") else ""))
    say("python.org's package for embedding: %s, from %s, its sha256 its lock line" % (name, where))
    top = windows_name(version)
    os.makedirs(out, exist_ok=True)
    final, work = os.path.join(out, top + ".zip"), os.path.join(out, top + ".partial")
    try:
        shutil.rmtree(work, ignore_errors=True)
        here = os.path.join(work, top)
        for part in ("python", "app"):
            os.makedirs(os.path.join(here, part))
        members = unpack_package(data, os.path.join(here, "python"))
        say("python/: the package's %d files, as they come" % len(members))
        ours = set()
        for rel in agent_side(tree):
            name_checked(rel, ours, "raqib2's agent-side code")
            os.makedirs(os.path.join(here, "app", "raqib2"), exist_ok=True)
            shutil.copyfile(os.path.join(tree, *rel.split("/")), os.path.join(here, "app", *rel.split("/")))
        wheel = make_engine_wheel(tree, work)
        with zipfile.ZipFile(wheel) as archive:
            for member in archive.infolist():
                name_checked(member.filename, ours, "the engine's wheel")
                target = os.path.join(here, "app", *member.filename.split("/"))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with open(target, "xb") as handle:
                    handle.write(archive.read(member))
        os.unlink(wheel)
        shutil.copyfile(os.path.join(tree, *WINDOWS, WINDOWS_MAIN), os.path.join(here, "app", WINDOWS_MAIN))
        say("app/: raqib2's agent-side code (%d files), the engine's package %s, and our %s" % (
            len(agent_side(tree)), engine_version_of(tree), WINDOWS_MAIN))
        shutil.copyfile(os.path.join(tree, *WINDOWS, README), os.path.join(here, README))
        for name in WINDOWS_COMMANDS:   # ADR-0010 C-4: they call the bundle's own interpreter, and hold no logic
            shutil.copyfile(os.path.join(tree, *WINDOWS, name), os.path.join(here, name))
        with open(os.path.join(here, TARGET), "w", encoding="ascii", newline="\n") as handle:
            handle.write("agent windows %s python %s\n" % (WINDOWS_MACHINE, python_version))
        write_sums(here)
        zip_folder(here, top, final + ".partial")
        os.replace(final + ".partial", final)
    except BaseException:
        if os.path.lexists(final + ".partial"):
            os.unlink(final + ".partial")
        raise
    finally:
        shutil.rmtree(work, ignore_errors=True)
    say("the bundle: %s (no signature: D-19)" % final)
    return final


def main(argv=None):
    top = argparse.ArgumentParser(prog="tools/build.sh", description="Make the two bundles of ADR-0005, or with "
                                  "--windows the Windows endpoint's bundle of ADR-0010.")
    top.add_argument("--windows", action="store_true", help="the Windows endpoint's bundle (ADR-0010 A-1)")
    top.add_argument("--package", action="append", default=[], metavar="DIR",
                     help="with --windows: a folder that holds python.org's package for embedding")
    top.add_argument("--python-lock", metavar="FILE", help="with --windows: the package's lock file (default: "
                     "packaging/windows/python.lock)")
    top.add_argument("--address", action="store_true",
                     help="with --windows: say the package's file name and the address --fetch takes it from, and end")
    top.add_argument("--tree", default=TREE, metavar="DIR", help="the tree built (default: this one)")
    top.add_argument("--out", metavar="DIR", help="where the bundles are made (default: dist/ in the tree)")
    top.add_argument("--wheels", action="append", default=[], metavar="DIR", help="a folder of wheels to take from")
    top.add_argument("--pip-cache", metavar="DIR", help="pip's cache folder (default: none)")
    top.add_argument("--python", metavar="X.Y", help="the CPython version of the server's bundle (default: this one)")
    top.add_argument("--fetched", metavar="DIR", help="the folder tools/build.sh --fetch filled from the index")
    top.add_argument("--lock", metavar="FILE", help="the lock file (default: packaging/linux/wheels.lock)")
    top.add_argument("--needed", action="store_true", help="say name==version of what --fetch asks, and end")
    top.add_argument("--windows-bundle", metavar="FILE", help="the Windows endpoint's bundle of this number, made by "
                     "--windows, carried in the server's (ADR-0010 F-3)")
    args = top.parse_args(argv)
    try:
        if args.windows and args.windows_bundle:
            raise Refused("--windows makes the Windows endpoint's bundle; --windows-bundle FILE carries one in a "
                          "server's: give one of them, not both")
        if args.windows:
            if args.address:
                name, version, _digest = python_lock_read(args.python_lock or os.path.join(args.tree, *PYTHON_LOCK))
                print("%s %s" % (name, package_address(name, version)))
                return 0
            build_windows(args.tree, args.out or os.path.join(args.tree, "dist"), args.package,
                          fetched=args.fetched, lock_path=args.python_lock)
            return 0
        if args.needed:
            print("\n".join(needed_from_index(args.tree)))
            return 0
        build(args.tree, args.out or os.path.join(args.tree, "dist"), args.wheels, args.pip_cache,
              python=args.python, fetched=args.fetched, lock_path=args.lock, windows=args.windows_bundle)
    except (Refused, OSError) as exc:
        print("tools/build.sh: refused: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
