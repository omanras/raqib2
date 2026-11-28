"""The bundle (ADR-0005 decision 3), made by tools/build.sh: dist/raqib2-<version>-linux/, the standard library alone.

It holds wheels/ - the wheel of raqib2, built here from the tree; the wheel of the engine at its pin; the wheels of
the server's dependencies at their exact versions (the `server` extra, and the `postgresql` extra where the build's
Python has it installed) with what they need - the two install scripts and the uninstall script of
packaging/linux/, its README, WHEELS (which wheel each install takes: "agent" ones by both, "server" ones by the
server alone), TARGET (the Python and the machine a role's wheels are for, or "any" where they are all pure), and
SHA256SUMS of every other file. It carries no signature (open decision O-5).

No network: a wheel is taken from a folder given (--wheels DIR) or from pip's own cache (its wheels/ folder, and
the bodies of its http cache that are wheels), never fetched. What is needed is read from the build's Python: each
distribution named, at the version installed there, and what its metadata requires - a requirement under an
extra is not followed, and one under another marker is followed where the build's Python has it installed. A
wheel is taken only where its files are the files installed (by its RECORD against the installed RECORD), and
the engine only where it was installed from the pinned commit: the bundle holds what the tests ran on. Where a
wheel cannot be had so, the build stops and names it, and leaves no bundle half made.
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
import tomllib
import zipfile

TREE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGING = ("packaging", "linux")
SCRIPTS = ("install-server.sh", "install-agent.sh", "uninstall.sh")
README = "README"
SUMS, WHEELS, TARGET = "SHA256SUMS", "WHEELS", "TARGET"
STAMP = (1980, 1, 1, 0, 0, 0)          # every entry of the wheel built here: the same bytes from the same tree
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
EXACT = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9][0-9A-Za-z.+!-]*)\Z")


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


def pin_of(tree):
    text = read_text(tree, "raqib2", "engine.py")
    return word_of(text, "COMMIT"), word_of(text, "VERSION")


def project_of(tree):
    with open(os.path.join(tree, "pyproject.toml"), "rb") as handle:
        return tomllib.load(handle)["project"]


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
    info = "raqib2-%s.dist-info" % version
    entries = []
    for rel in own_files(tree):
        with open(os.path.join(tree, *rel.split("/")), "rb") as handle:
            entries.append(entry(rel, handle.read()))
    scripts = "".join("%s = %s\n" % pair for pair in sorted(project.get("scripts", {}).items()))
    entries.append(entry(info + "/METADATA", metadata_text(project, version).encode("utf-8")))
    entries.append(entry(info + "/WHEEL", b"Wheel-Version: 1.0\nGenerator: raqib2.bundle\nRoot-Is-Purelib: true\n"
                                          b"Tag: py3-none-any\n"))
    entries.append(entry(info + "/entry_points.txt", ("[console_scripts]\n" + scripts).encode("ascii")))
    record = io.StringIO()
    writer = csv.writer(record, lineterminator="\n")
    for zinfo, data in entries:
        writer.writerow([zinfo.filename, record_hash(data), len(data)])
    writer.writerow([info + "/RECORD", "", ""])
    entries.append(entry(info + "/RECORD", record.getvalue().encode("utf-8")))
    path = os.path.join(folder, "raqib2-%s-py3-none-any.whl" % version)
    with zipfile.ZipFile(path, "w") as archive:
        for zinfo, data in entries:
            archive.writestr(zinfo, data)
    return path


# the wheels found with no network

def facts_of(path):
    """(name, version, tags, the RECORD's (path, hash) pairs) of a wheel at path, read from its own dist-info; None
    where path is not a wheel."""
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
    except (OSError, KeyError, zipfile.BadZipFile, ValueError):
        return None
    name = re.search(r"^Name: *(\S+)", meta, re.M)
    version = re.search(r"^Version: *(\S+)", meta, re.M)
    tags = re.findall(r"^Tag: *(\S+)", wheel, re.M)
    if not name or not version or not tags:
        return None
    pairs = {(row[0], row[1]) for row in csv.reader(io.StringIO(record)) if len(row) >= 2 and row[1]}
    return name.group(1), version.group(1), tags, pairs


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
    """A wheel's tag this Python takes: pure, abi3 of an earlier CPython, or this CPython's own; any platform, or
    this Linux machine's."""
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


def candidates(folders, pip_cache):
    """(path, where, facts) of every wheel in the folders given and in pip's cache, read with no network."""
    places = [(folder, "the folder given") for folder in folders]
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


# what is needed, from the build's Python

def needed(tree, find=importlib.metadata.distribution):
    """[(name, version, role, the distribution)] in order: the engine at its pin and what it needs (role "agent"),
    the server's extras and what they need (role "server"); the notes said beside."""
    commit, engine_version = pin_of(tree)
    extras = project_of(tree).get("optional-dependencies", {})
    roots = [("raqib", engine_version, "agent", True)]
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
        if name == "raqib":
            direct = json.loads(dist.read_text("direct_url.json") or "{}")
            if direct.get("vcs_info", {}).get("commit_id") != commit:
                raise Refused("the engine in the build's Python was not installed from the pinned commit %s" % commit)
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


def pick(name, version, dist, found):
    """The wheel of name at version whose files are those installed, pure ones first; None where there is none."""
    want = kept_pairs(installed_pairs(dist))
    fitting = []
    for path, where, (got_name, got_version, tags, pairs) in found:
        if normal(got_name) != normal(name) or got_version != version:
            continue
        if not any(tag_fits(tag) for tag in tags) or kept_pairs(pairs) != want:
            continue
        fitting.append((not pure(tags), path, where, tags))
    return min(fitting) if fitting else None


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


def build(tree, out, folders=(), pip_cache=None, find=importlib.metadata.distribution, say=print):
    """The bundle under out, whole or not at all; returns its folder."""
    version = version_of(tree)
    final = os.path.join(out, "raqib2-%s-linux" % version)
    work = final + ".partial"
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(os.path.join(work, "wheels"))
    try:
        listed = [("agent", os.path.basename(make_wheel(tree, os.path.join(work, "wheels"))))]
        say("raqib2's own wheel, built from the tree: %s" % listed[0][1])
        wanted, notes = needed(tree, find)
        for note in notes:
            say("note: %s" % note)
        found = list(candidates(folders, pip_cache))
        targets = {"agent": set(), "server": set()}
        for name, got, role, dist in wanted:
            chosen = pick(name, got, dist, found)
            if chosen is None:
                raise Refused("no wheel of %s %s could be had with no network: none whose files are those installed "
                              "is in %s; put one in a folder and give it by --wheels DIR" % (
                                  name, got, "the folders given and pip's cache" if pip_cache else "the folders given"))
            _impure, path, where, tags = chosen
            target = file_name(name, got, tags)
            shutil.copyfile(path, os.path.join(work, "wheels", target))
            listed.append((role, target))
            mark = "any" if pure(tags) else "%d.%d %s" % (sys.version_info[0], sys.version_info[1], platform.machine())
            for each in (("agent", "server") if role == "agent" else ("server",)):
                targets[each].add(mark)
            say("%s %s (%s): %s, from %s" % (name, got, role, target, where))
        for name in SCRIPTS + (README,):
            shutil.copyfile(os.path.join(tree, *PACKAGING, name), os.path.join(work, name))
            os.chmod(os.path.join(work, name), 0o755 if name.endswith(".sh") else 0o644)
        with open(os.path.join(work, WHEELS), "w", encoding="ascii", newline="\n") as handle:
            handle.write("".join("%s %s\n" % pair for pair in listed))
        with open(os.path.join(work, TARGET), "w", encoding="ascii", newline="\n") as handle:
            for role in ("agent", "server"):
                marks = sorted(targets[role] - {"any"})
                handle.write("%s %s\n" % (role, marks[0] if marks else "any"))
        write_sums(work)
        if os.path.lexists(final):
            shutil.rmtree(final)
        os.replace(work, final)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    say("the bundle: %s (no signature: open decision O-5)" % final)
    return final


def main(argv=None):
    top = argparse.ArgumentParser(prog="tools/build.sh", description="Make the bundle of ADR-0005, with no network.")
    top.add_argument("--tree", default=TREE, metavar="DIR", help="the tree built (default: this one)")
    top.add_argument("--out", metavar="DIR", help="where the bundle is made (default: dist/ in the tree)")
    top.add_argument("--wheels", action="append", default=[], metavar="DIR", help="a folder of wheels to take from")
    top.add_argument("--pip-cache", metavar="DIR", help="pip's cache folder (default: none)")
    args = top.parse_args(argv)
    try:
        build(args.tree, args.out or os.path.join(args.tree, "dist"), args.wheels, args.pip_cache)
    except (Refused, OSError) as exc:
        print("tools/build.sh: refused: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
