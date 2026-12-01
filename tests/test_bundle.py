"""ADR-0005 decision 3: tools/build.sh and the bundle, with no network. The build is run both ways against folders
of the test's own - pip's cache stood in for by an empty folder - so that it holds on any machine, with or without
the wheels in its own cache: where a wheel cannot be had it stops and names it; where every wheel is given it
makes the bundle whole, with SHA256SUMS of all of it. The wheels given are made here from what the tests' Python
has installed (its RECORD and its files), as a person's folder of wheels would hold them."""

import ast
import pytest
import hashlib
import importlib.metadata
import os
import shutil
import subprocess
import sys
import zipfile

from raqib2 import bundle, engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "tools", "build.sh")


def build_sh(tmp_path, *args):
    args = args + ("--lock", str(tmp_path / "wheels.lock"))
    env = {"PATH": os.environ.get("PATH", ""), "PYTHON": sys.executable, "HOME": str(tmp_path), "LANG": "C"}
    return subprocess.run(["sh", BUILD] + list(args), capture_output=True, text=True, env=env, timeout=600)


def repack(dist, folder):
    """A wheel of an installed distribution, made of its own files and its own RECORD's hashes."""
    files = [f for f in dist.files if f.hash is not None and ".dist-info/" not in str(f).replace(os.sep, "/")
             and not str(f).startswith("..") and ".data/" not in str(f).replace(os.sep, "/")]
    info = [str(f).replace(os.sep, "/").split("/")[0] for f in dist.files
            if str(f).replace(os.sep, "/").endswith(".dist-info/METADATA")][0]
    wheel = dist.read_text("WHEEL")
    tags = [line.split(":", 1)[1].strip() for line in wheel.splitlines() if line.startswith("Tag:")]
    path = os.path.join(folder, bundle.file_name(dist.metadata["Name"], dist.version, tags))
    record = ["%s,%s=%s,%s" % (str(f).replace(os.sep, "/"), f.hash.mode, f.hash.value, f.size or "") for f in files]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as archive:
        for f in files:
            archive.write(str(dist.locate_file(f)), str(f).replace(os.sep, "/"))
        meta = dist.read_text("METADATA").encode("utf-8")
        archive.writestr(info + "/METADATA", meta)
        archive.writestr(info + "/WHEEL", wheel.encode("utf-8"))
        record += ["%s/METADATA,%s,%d" % (info, bundle.record_hash(meta), len(meta)),
                   "%s/WHEEL,%s,%d" % (info, bundle.record_hash(wheel.encode("utf-8")), len(wheel.encode("utf-8")))]
        archive.writestr(info + "/RECORD", "\n".join(record + [info + "/RECORD,,"]) + "\n")
    return path


def test_raqib2_s_own_wheel_is_built_from_the_tree_alike_each_time(tmp_path):
    one, two = tmp_path / "one", tmp_path / "two"
    one.mkdir()
    two.mkdir()
    first, second = bundle.make_wheel(ROOT, str(one)), bundle.make_wheel(ROOT, str(two))
    with open(first, "rb") as a, open(second, "rb") as b:
        assert a.read() == b.read()
    assert os.path.basename(first) == "raqib2-%s-py3-none-any.whl" % bundle.version_of(ROOT)
    with zipfile.ZipFile(first) as archive:
        names = archive.namelist()
        for name in ("raqib2/agent.py", "raqib2/service.py", "raqib2/cli.py", "raqib2/server/templates/base.html",
                     "raqib2/server/static/console.css"):
            assert name in names
        assert not [n for n in names if "__pycache__" in n or n.endswith(".pyc")]
        info = "raqib2-%s.dist-info/" % bundle.version_of(ROOT)
        meta = archive.read(info + "METADATA").decode("ascii")
        assert not [n for n in meta.splitlines() if n.startswith("Requires-Dist: raqib")]   # the engine is the tree's
        assert 'Requires-Dist: SQLAlchemy==2.1.9; extra == "server"' in meta.splitlines()
        assert archive.read(info + "entry_points.txt") == b"[console_scripts]\nraqib2 = raqib2.cli:main\n"
        facts = bundle.facts_of(first)
        assert facts[:3] == ("raqib2", bundle.version_of(ROOT), ["py3-none-any"]) and facts[4] is True
        for path, digest in facts[3]:
            assert bundle.record_hash(archive.read(path)) == digest


def test_a_wheel_s_tags_are_taken_for_this_python_alone():
    v, m = (3, 13), "x86_64"
    assert bundle.tag_fits("py3-none-any", v, m)
    assert bundle.tag_fits("cp313-cp313-manylinux_2_17_x86_64", v, m)
    assert not bundle.tag_fits("cp312-cp312-manylinux_2_17_x86_64", v, m)
    assert bundle.tag_fits("cp310-abi3-manylinux2014_x86_64", v, m)
    assert not bundle.tag_fits("cp313-cp313-win_amd64", v, m)
    assert not bundle.tag_fits("cp313-cp313-manylinux_2_17_aarch64", v, m)
    assert bundle.file_name("SQLAlchemy", "2.1.9", ["cp313-cp313-manylinux_2_17_x86_64",
                                                     "cp313-cp313-manylinux2014_x86_64"]) == (
        "SQLAlchemy-2.1.9-cp313-cp313-manylinux_2_17_x86_64.manylinux2014_x86_64.whl")

def found_of(*paths, where="the folder given"):
    return [(path, where, bundle.facts_of(path)) for path in paths]


TARGET = ((3, sys.version_info[1]), __import__("platform").machine())


def test_a_wheel_whose_files_are_not_those_installed_or_whose_bytes_differ_from_its_own_record_is_not_taken(tmp_path):
    dist = importlib.metadata.distribution("Jinja2")
    good = repack(dist, str(tmp_path))
    assert bundle.pick("Jinja2", dist.version, dist, found_of(good), TARGET, {}, {})[0] == good
    facts = bundle.facts_of(good)
    # ADR-0005 C-8: a named pair is dropped - the first of the package's own files, sorted, outside its dist-info -
    # never the first a set gives, whose order follows the hash seed
    dropped = sorted(pair for pair in facts[3] if ".dist-info/" not in str(pair[0]))[0]
    changed = (facts[0], facts[1], facts[2], set(facts[3]) - {dropped}, facts[4])
    assert bundle.pick("Jinja2", dist.version, dist, [(good, "the folder given", changed)], TARGET, {}, {}) is None
    assert bundle.pick("Jinja2", "0.0.1", dist, found_of(good), TARGET, {}, {}) is None
    # A-7: a member whose bytes differ, its RECORD left as it was: not taken
    other = tmp_path / "other"
    other.mkdir()
    bad = os.path.join(str(other), os.path.basename(good))
    with zipfile.ZipFile(good) as source, zipfile.ZipFile(bad, "w") as target:
        for member in source.infolist():
            data = source.read(member.filename)
            if member.filename == "jinja2/__init__.py":
                data += b"# changed\n"
            target.writestr(member, data)
    assert bundle.facts_of(bad)[3] == facts[3] and bundle.facts_of(bad)[4] is False
    said = []
    assert bundle.pick("Jinja2", dist.version, dist, found_of(bad), TARGET, {}, {}, say=said.append) is None
    assert said and "not those its own RECORD names" in said[0]


def test_a_wheel_is_taken_by_its_lock_line_and_one_that_differs_from_its_line_is_refused(tmp_path):
    dist = importlib.metadata.distribution("starlette")
    good = repack(dist, str(tmp_path))
    facts = bundle.facts_of(good)
    key = (bundle.normal("starlette"), dist.version, bundle.tag_key(facts[2]))
    elsewhere = (3, 99), "x86_64"   # another Python: pure, so its files are still those installed
    assert bundle.pick("starlette", dist.version, dist, found_of(good), elsewhere, {}, {})[0] == good
    with pytest.raises(bundle.Refused, match="differs from its line in the lock file"):
        bundle.pick("starlette", dist.version, dist, found_of(good), TARGET, {key: "0" * 64}, {})
    lying = importlib.metadata.distribution("Jinja2")   # a distribution whose installed files are not the wheel's
    assert bundle.pick("starlette", dist.version, lying, found_of(good), TARGET, {}, {}) is None
    digest = bundle.digest_of(good)
    assert bundle.pick("starlette", dist.version, lying, found_of(good), TARGET, {key: digest}, {})[0] == good
    added = {}
    fetched = found_of(good, where="the folder tools/build.sh --fetch filled")
    assert bundle.pick("starlette", dist.version, lying, fetched, TARGET, {}, added)[0] == good
    assert added == {key: digest}   # a wheel of the index with no line yet is given one
    lock = tmp_path / "wheels.lock"
    bundle.lock_write(str(lock), added)
    assert bundle.lock_read(str(lock)) == added
    lock.write_text("not a line of the lock file\n")
    with pytest.raises(bundle.Refused, match="is not of the form"):
        bundle.lock_read(str(lock))


def test_the_build_stops_and_names_a_wheel_it_cannot_have_with_no_network(tmp_path):
    empty, out = tmp_path / "cache", tmp_path / "out"
    empty.mkdir()
    done = build_sh(tmp_path, "--out", str(out), "--pip-cache", str(empty), "--wheels", str(empty))
    assert done.returncode == 2, done.stderr
    assert "no wheel of SQLAlchemy 2.1.9 for CPython 3.%d" % sys.version_info[1] in done.stderr
    assert os.listdir(str(out)) == []   # no bundle half made


def test_the_build_makes_the_two_bundles_whole_from_wheels_given_with_sums_of_all_of_it(tmp_path):
    given, empty, out = tmp_path / "wheels", tmp_path / "cache", tmp_path / "out"
    given.mkdir()
    empty.mkdir()
    wanted, _notes = bundle.needed(ROOT)
    for _name, _version, _role, dist in wanted:
        repack(dist, str(given))
    done = build_sh(tmp_path, "--out", str(out), "--pip-cache", str(empty), "--wheels", str(given))
    assert done.returncode == 0, done.stderr
    version = bundle.version_of(ROOT)
    agent_folder, server_folder = bundle.names_of(ROOT, version, bundle.target_of())
    assert sorted(os.listdir(str(out))) == sorted([agent_folder, server_folder])
    assert agent_folder == "raqib2-%s-linux-agent" % version
    assert server_folder == "raqib2-%s-linux-server-cp3%d-%s" % (version, sys.version_info[1], bundle.target_of()[1])
    for name, scripts, role in ((agent_folder, bundle.AGENT_SCRIPTS, "agent"),
                                (server_folder, bundle.SERVER_SCRIPTS, "server")):
        folder = out / name
        for script in scripts:
            assert os.stat(str(folder / script)).st_mode & 0o777 == 0o755
        assert not (folder / ("install-server.sh" if role == "agent" else "install-agent.sh")).exists()
        with open(str(folder / bundle.WHEELS)) as handle:
            listed = handle.read().splitlines()
        assert listed[0] == "raqib2-%s-py3-none-any.whl" % version
        assert "raqib-%s-py3-none-any.whl" % engine.VERSION in listed
        assert sorted(os.listdir(str(folder / "wheels"))) == sorted(listed)
        with open(str(folder / bundle.TARGET)) as handle:
            target = handle.read().split()
        assert target[0] == role and (target[1:] == ["any"] if role == "agent" else True)
        with open(str(folder / bundle.SUMS)) as handle:
            sums = [line.split("  ", 1) for line in handle.read().splitlines()]
        every = sorted(os.path.relpath(os.path.join(base, n), str(folder)).replace(os.sep, "/")
                       for base, _d, names in os.walk(str(folder)) for n in names)
        assert sorted(path for _, path in sums) == [p for p in every if p != bundle.SUMS]
        for digest, path in sums:
            with open(str(folder / path), "rb") as handle:
                assert hashlib.sha256(handle.read()).hexdigest() == digest, path
        check = subprocess.run(["sha256sum", "--check", "--quiet", "--strict", bundle.SUMS], cwd=str(folder),
                               capture_output=True, text=True, timeout=300)   # not conditional (A-10): the installs need it
        assert check.returncode == 0, check.stdout
    with open(str(out / server_folder / bundle.WHEELS)) as handle:
        assert len(handle.read().splitlines()) == len(wanted) + 2   # raqib2's and the engine's, built here
    assert "no signature" in done.stdout


def test_the_build_reads_no_network_but_by_fetch():
    for module in (bundle,):
        with open(module.__file__, encoding="ascii") as handle:
            tree = ast.parse(handle.read())
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(alias.name.partition(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                names.add((node.module or "").partition(".")[0])
        assert not names & {"socket", "http", "urllib", "ssl", "ftplib", "smtplib", "subprocess"}, names
    with open(BUILD, encoding="ascii") as handle:
        code = [line for line in handle.read().splitlines() if not line.lstrip().startswith("#")]
    text = "\n".join(code)
    for word in ("wget", "pip install", "--index-url"):
        assert word not in text
    # ADR-0010 A-1: --windows --fetch takes python.org's package by curl, https alone - inside the Windows part,
    # inside its fetch, ended (exec) before the Linux build's words; the Linux fetch is pip download alone
    windows = text.index('if [ -n "$windows" ]; then')
    windows_fetch = text.index('    if [ -n "$fetch" ]; then', windows)
    assert text.count("curl ") == 1 and windows < windows_fetch < text.index("curl ") < text.index("\n    fi\n",
                                                                                                   windows_fetch)
    assert "--proto =https" in text and "--location" not in text and "-L " not in text   # B-6: no redirect
    windows_end = text.index("\nfi\n", windows)
    assert 'exec "$python" -I "$tree/raqib2/bundle.py" --tree "$tree" "$@"\nfi' in text[windows:windows_end + 4]
    fetch = text.index('if [ -n "$fetch" ]; then', windows_end)
    assert text.count("pip download") == 1 and fetch < text.index("pip download") < text.index("\nfi\n", fetch)
    assert "--only-binary=:all:" in text and "--no-deps" in text


def test_the_index_is_asked_for_every_wheel_a_server_needs_but_raqib2_s_and_the_engine_s():
    asked = bundle.needed_from_index(ROOT)
    assert asked and not [line for line in asked if line.split("==")[0].lower() in ("raqib", "raqib2")]
    assert all(bundle.EXACT.match(line) for line in asked)
    assert "SQLAlchemy==2.1.9" in asked


def test_the_engine_s_wheel_is_built_from_engine_alike_each_time_with_its_data_its_licence_and_its_commands(tmp_path):
    one, two = tmp_path / "one", tmp_path / "two"
    one.mkdir()
    two.mkdir()
    first, second = bundle.make_engine_wheel(ROOT, str(one)), bundle.make_engine_wheel(ROOT, str(two))
    with open(first, "rb") as a, open(second, "rb") as b:
        assert a.read() == b.read()
    assert os.path.basename(first) == "raqib-%s-py3-none-any.whl" % engine.VERSION
    info = "raqib-%s.dist-info/" % engine.VERSION
    with zipfile.ZipFile(first) as archive:
        names = archive.namelist()
        for name in ("raqib/__init__.py", "raqib/host.py", "raqib/hooks/capture.py", "raqib/discover/endpoints.yaml",
                     "raqib/rules/catalog/NEW-AGENT.yaml", "raqib/rules/hostdata/inventories.json", info + "LICENSE"):
            assert name in names, name
        assert not [n for n in names if "__pycache__" in n or n.startswith(("tests/", "engine/"))]
        with open(os.path.join(ROOT, "engine", "raqib", "host.py"), "rb") as handle:
            assert archive.read("raqib/host.py") == handle.read()
        meta = archive.read(info + "METADATA").decode("ascii").splitlines()
        assert "Name: raqib" in meta and "Version: %s" % engine.VERSION in meta and "License: CC0-1.0" in meta
        points = archive.read(info + "entry_points.txt").decode("ascii")
        assert "raqib = raqib.cli:main" in points and "raqib-app = raqib.app:gui_main" in points
    facts = bundle.facts_of(first)
    assert facts[:3] == ("raqib", engine.VERSION, ["py3-none-any"]) and facts[4] is True


# --- ADR-0010 A-1: tools/build.sh --windows, by a folder given and by --fetch (curl stood in for: no network) -------

FAKE_CURL = """#!/bin/sh
out=""
while [ "$#" -gt 1 ]; do
    case "$1" in --output) out=$2; shift ;; esac
    shift
done
printf '%s\\n' "$1" > "$SAID"
[ -n "$GIVEN" ] || exit 22
cp "$GIVEN" "$out"
"""


def test_build_sh_windows_takes_the_package_from_a_folder_or_by_fetch_and_refuses_one_that_differs(tmp_path):
    from test_bundle_windows import NAME, lock, package
    given = str(tmp_path / "given")
    digest = package(given)
    plock = lock(tmp_path / "python.lock", digest)
    out = str(tmp_path / "out")
    top = bundle.windows_name(bundle.version_of(ROOT))
    done = build_sh(tmp_path, "--windows", "--package", given, "--python-lock", plock, "--out", out)
    assert done.returncode == 0, done.stderr
    assert sorted(os.listdir(out)) == [top + ".zip"] and "the bundle: " in done.stdout
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "curl").write_text(FAKE_CURL)
    (bin_ / "curl").chmod(0o755)
    said = tmp_path / "said"
    env = {"PATH": "%s:%s" % (bin_, os.environ.get("PATH", "")), "PYTHON": sys.executable, "HOME": str(tmp_path),
           "LANG": "C", "SAID": str(said), "GIVEN": os.path.join(given, NAME)}
    os.unlink(os.path.join(out, top + ".zip"))
    fetch = ["sh", BUILD, "--windows", "--fetch", "--python-lock", plock, "--out", out]
    done = subprocess.run(fetch, capture_output=True, text=True, env=env, timeout=600)
    assert done.returncode == 0, done.stderr
    assert said.read_text() == bundle.package_address(NAME, "3.99.1") + "\n"
    assert os.path.isfile(os.path.join(out, ".fetched-windows", NAME)) and os.path.isfile(os.path.join(out, top + ".zip"))
    assert "from the folder tools/build.sh --fetch filled" in done.stdout
    package(str(tmp_path / "other"), {"python.exe": b"another"})
    env["GIVEN"] = str(tmp_path / "other" / NAME)
    done = subprocess.run(fetch, capture_output=True, text=True, env=env, timeout=600)
    assert done.returncode == 2 and "differs from its line in the lock file" in done.stderr
    assert not os.path.exists(os.path.join(out, ".fetched-windows", NAME))   # B-6: what was refused, removed
    env["GIVEN"] = ""
    done = subprocess.run(fetch, capture_output=True, text=True, env=env, timeout=600)
    assert done.returncode == 2 and "%s could not be fetched from https://" % NAME in done.stderr
    # the Linux bundles are not made by --windows
    assert sorted(n for n in os.listdir(out) if not n.startswith(".")) == [top + ".zip"]


# read on GitHub's Windows: the whole server's build takes the server's wheels as pip keeps them, which is
# Linux's build (this file is Linux alone) - so its test of the Windows bundle carried lies here
def test_the_whole_server_build_says_it_carries_no_windows_bundle_and_carries_one_given(tmp_path):
    import pathlib
    from test_windows_console import windows_zip
    given = tmp_path / "wheels"
    given.mkdir()
    for _name, _version, _role, dist in bundle.needed(ROOT)[0]:
        repack(dist, str(given))
    said = []
    finals = bundle.build(ROOT, str(tmp_path / "a"), [str(given)], None, say=said.append,
                          lock_path=str(tmp_path / "wheels.lock"))
    assert [line for line in said if "carries no Windows endpoint's bundle" in line]
    assert list((pathlib.Path(finals[1]) / "endpoint").glob("*.zip")) == []
    version = bundle.version_of(ROOT)
    path = tmp_path / (bundle.windows_name(version) + ".zip")
    path.write_bytes(windows_zip(version))
    said = []
    finals = bundle.build(ROOT, str(tmp_path / "b"), [str(given)], None, say=said.append,
                          lock_path=str(tmp_path / "wheels.lock"), windows=str(path))
    server = pathlib.Path(finals[1])
    assert (server / "endpoint" / path.name).read_bytes() == path.read_bytes()
    assert "endpoint/%s" % path.name in (server / "SHA256SUMS").read_text()
    assert [line for line in said if "the Windows endpoint's bundle, carried whole" in line]
