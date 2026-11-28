"""ADR-0005 decision 3: tools/build.sh and the bundle, with no network. The build is run both ways against folders
of the test's own - pip's cache stood in for by an empty folder - so that it holds on any machine, with or without
the wheels in its own cache: where a wheel cannot be had it stops and names it; where every wheel is given it
makes the bundle whole, with SHA256SUMS of all of it. The wheels given are made here from what the tests' Python
has installed (its RECORD and its files), as a person's folder of wheels would hold them."""

import ast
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
        archive.writestr(info + "/METADATA", dist.read_text("METADATA"))
        archive.writestr(info + "/WHEEL", wheel)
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
        assert "Requires-Dist: raqib @ git+%s@%s" % (engine.REPOSITORY, engine.COMMIT) in meta.splitlines()
        assert 'Requires-Dist: SQLAlchemy==2.1.9; extra == "server"' in meta.splitlines()
        assert archive.read(info + "entry_points.txt") == b"[console_scripts]\nraqib2 = raqib2.cli:main\n"
        facts = bundle.facts_of(first)
        assert facts[:3] == ("raqib2", bundle.version_of(ROOT), ["py3-none-any"])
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


def test_a_wheel_whose_files_are_not_those_installed_is_not_taken(tmp_path):
    dist = importlib.metadata.distribution("raqib")
    good = repack(dist, str(tmp_path))
    facts = bundle.facts_of(good)
    found = [(good, "the folder given", facts)]
    assert bundle.pick("raqib", dist.version, dist, found)[1] == good
    changed = (facts[0], facts[1], facts[2], set(list(facts[3])[1:]))
    assert bundle.pick("raqib", dist.version, dist, [(good, "the folder given", changed)]) is None
    assert bundle.pick("raqib", "0.0.1", dist, found) is None


def test_the_build_stops_and_names_a_wheel_it_cannot_have_with_no_network(tmp_path):
    empty, out = tmp_path / "cache", tmp_path / "out"
    empty.mkdir()
    done = build_sh(tmp_path, "--out", str(out), "--pip-cache", str(empty), "--wheels", str(empty))
    assert done.returncode == 2, done.stderr
    assert "no wheel of raqib %s could be had with no network" % engine.VERSION in done.stderr
    assert os.listdir(str(out)) == []   # no bundle half made


def test_the_build_makes_the_bundle_whole_from_wheels_given_with_sums_of_all_of_it(tmp_path):
    given, empty, out = tmp_path / "wheels", tmp_path / "cache", tmp_path / "out"
    given.mkdir()
    empty.mkdir()
    wanted, _notes = bundle.needed(ROOT)
    for _name, _version, _role, dist in wanted:
        repack(dist, str(given))
    done = build_sh(tmp_path, "--out", str(out), "--pip-cache", str(empty), "--wheels", str(given))
    assert done.returncode == 0, done.stderr
    folder = out / ("raqib2-%s-linux" % bundle.version_of(ROOT))
    assert sorted(os.listdir(str(out))) == [folder.name]
    for name in bundle.SCRIPTS:
        assert os.stat(str(folder / name)).st_mode & 0o777 == 0o755
    with open(str(folder / bundle.WHEELS)) as handle:
        listed = [line.split() for line in handle.read().splitlines()]
    assert listed[0] == ["agent", "raqib2-%s-py3-none-any.whl" % bundle.version_of(ROOT)]
    assert ["agent", "raqib-%s-py3-none-any.whl" % engine.VERSION] in listed
    assert {role for role, _ in listed[2:]} == {"server"} and len(listed) == len(wanted) + 1
    assert sorted(os.listdir(str(folder / "wheels"))) == sorted(name for _, name in listed)
    with open(str(folder / bundle.TARGET)) as handle:
        target = handle.read().splitlines()
    assert target[0] == "agent any" and target[1].startswith("server ")
    with open(str(folder / bundle.SUMS)) as handle:
        sums = [line.split("  ", 1) for line in handle.read().splitlines()]
    every = sorted(os.path.relpath(os.path.join(base, n), str(folder)).replace(os.sep, "/")
                   for base, _d, names in os.walk(str(folder)) for n in names)
    assert sorted(path for _, path in sums) == [p for p in every if p != bundle.SUMS]
    for digest, path in sums:
        with open(str(folder / path), "rb") as handle:
            assert hashlib.sha256(handle.read()).hexdigest() == digest, path
    if shutil.which("sha256sum"):
        check = subprocess.run(["sha256sum", "--check", "--quiet", "--strict", bundle.SUMS], cwd=str(folder),
                               capture_output=True, text=True)
        assert check.returncode == 0, check.stdout
    assert "no signature" in done.stdout


def test_the_build_reads_no_network():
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
        text = handle.read()
    for word in ("curl", "wget", "pip download", "pip install", "--index-url"):
        assert word not in text
