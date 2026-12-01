"""ADR-0010 decision 4, Amendment A-1: the Windows endpoint's bundle, built on any system with no network. The tests
give a package of their own (a small zip, its digest in a lock file of the test's) in place of python.org's; the
lock file of the tree is held against the measurement. The bundle is unpacked and its app folder run by the tests'
own Python, as python.org's package runs it on Windows (measured: the folder's __main__, the code beside it)."""

import hashlib
import io
import os
import subprocess
import sys
import urllib.parse
import zipfile

import pytest

from raqib2 import bundle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEASURED = ("python-3.13.17-embed-amd64.zip", "3.13.17",
            "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38")
PTH = b"python313.zip\n.\n\n# Uncomment to run site.main() automatically\n#import site\n"
MEMBERS = {"python.exe": b"MZ not a program: the test's own\x00", "python313._pth": PTH,
           "python313.zip": b"PK not a library\x00", "LICENSE.txt": b"the test's own\n"}
NAME = "python-3.99.1-embed-amd64.zip"


def package(folder, members=MEMBERS, name=NAME):
    """A package of the test's own in folder; returns its sha256."""
    os.makedirs(folder, exist_ok=True)
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        for member, content in members.items():
            archive.writestr(member, content)
    with open(os.path.join(folder, name), "wb") as handle:
        handle.write(data.getvalue())
    return hashlib.sha256(data.getvalue()).hexdigest()


def lock(path, digest, name=NAME, version="3.99.1"):
    with open(path, "w", encoding="ascii") as handle:
        handle.write("# a lock of the test's own\n%s %s %s\n" % (name, version, digest))
    return str(path)


@pytest.fixture
def given(tmp_path):
    folder = str(tmp_path / "given")
    digest = package(folder)
    return {"folder": folder, "lock": lock(tmp_path / "python.lock", digest), "out": str(tmp_path / "out"),
            "said": []}


def build(given, **kwargs):
    return bundle.build_windows(ROOT, given["out"], [given["folder"]], lock_path=given["lock"],
                                say=given["said"].append, **kwargs)


def test_the_tree_s_lock_holds_the_package_measured_and_the_address_is_python_org_s():
    assert bundle.python_lock_read(os.path.join(ROOT, *bundle.PYTHON_LOCK)) == MEASURED
    with open(os.path.join(ROOT, "docs", "measurements", "2026-12-01-windows-runner.md"), encoding="utf-8") as h:
        first = [line for line in h.read().splitlines() if line.startswith("A | the package |")]
    assert first == ["A | the package | %s (python.org, under ftp/python/%s/), 11441267 bytes, sha256 %s" % MEASURED]
    address = bundle.package_address(*MEASURED[:2])
    parts = urllib.parse.urlsplit(address)
    assert parts.scheme == "https" and parts.hostname == ".".join(("www", "python", "org"))
    assert parts.path == "/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip" and not parts.query
    assert bundle.main(["--tree", ROOT, "--windows", "--address"]) == 0


def test_the_bundle_holds_the_package_as_it_comes_our_code_the_engine_s_and_every_file_s_digest(given):
    path = build(given)
    version = bundle.version_of(ROOT)
    top = "raqib2-%s-windows-agent-x64" % version
    assert path == os.path.join(given["out"], top + ".zip") and sorted(os.listdir(given["out"])) == [top + ".zip"]
    with zipfile.ZipFile(path) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    assert all(name.startswith(top + "/") for name in files)
    files = {name[len(top) + 1:]: data for name, data in files.items()}
    assert {n[len("python/"):]: d for n, d in files.items() if n.startswith("python/")} == MEMBERS   # as it comes
    app = sorted(n for n in files if n.startswith("app/"))
    own = sorted("app/" + rel for rel in bundle.agent_side(ROOT))
    assert "app/raqib2/agent.py" in own and "app/raqib2/winlist.py" in own and "app/raqib2/cli.py" in own
    assert not [n for n in app if n.startswith("app/raqib2/server")]
    engine = sorted("app/" + rel for rel in bundle.engine_files(ROOT))
    info = "app/raqib-%s.dist-info/" % bundle.engine_version_of(ROOT)
    assert app == sorted(own + engine + ["app/__main__.py"] + [info + n for n in (
        "LICENSE", "METADATA", "WHEEL", "entry_points.txt", "RECORD")])
    for rel in own:
        with open(os.path.join(ROOT, *rel[len("app/"):].split("/")), "rb") as handle:
            assert files[rel] == handle.read(), rel
    with open(os.path.join(ROOT, "packaging", "windows", "__main__.py"), "rb") as handle:
        assert files["app/__main__.py"] == handle.read()
    with open(os.path.join(ROOT, "packaging", "windows", "README"), "rb") as handle:
        assert files["README"] == handle.read()
    assert files["TARGET"] == b"agent windows x64 python 3.99.1\n"
    sums = files.pop("SHA256SUMS").decode("ascii").splitlines()
    assert sorted(line[66:] for line in sums) == sorted(files) and all(line[64:66] == "  " for line in sums)
    for line in sums:
        assert hashlib.sha256(files[line[66:]]).hexdigest() == line[:64], line
    # no pip, no venv, no file an interpreter reads at its start written by us: the package's own ._pth alone
    for name in files:
        base = name.rsplit("/", 1)[-1]
        assert base not in ("pyvenv.cfg", "sitecustomize.py", "usercustomize.py") and not base.endswith(".pth")
        assert not base.endswith("._pth") or name == "python/python313._pth"
        assert "pip" not in name.split("/")[:2]
    assert given["said"][0].startswith("python.org's package for embedding: %s, from the folder given" % NAME)
    with open(path, "rb") as handle:
        first = handle.read()
    os.unlink(path)
    with open(build(given), "rb") as handle:
        assert handle.read() == first   # the same bytes from the same tree and package


def test_a_package_whose_digest_differs_is_refused_and_nothing_is_made(given):
    package(given["folder"], dict(MEMBERS, **{"python.exe": b"another"}))
    with pytest.raises(bundle.Refused, match="%s \\(the folder given\\) differs from its line in the lock file: its "
                                             "sha256 is [0-9a-f]{64}, not [0-9a-f]{64}: refused" % NAME):
        build(given)
    assert not os.path.exists(given["out"]) or os.listdir(given["out"]) == []


def test_no_package_is_refused_with_how_to_give_one(given, tmp_path):
    with pytest.raises(bundle.Refused, match="no %s could be had: give the folder that holds it by --package DIR, "
                                             "or build with --fetch" % NAME):
        bundle.build_windows(ROOT, given["out"], [str(tmp_path)], lock_path=given["lock"], say=list().append)
    fetched = str(tmp_path / "fetched")
    package(fetched)
    said = []
    bundle.build_windows(ROOT, given["out"], (), fetched=fetched, lock_path=given["lock"], say=said.append)
    assert "from the folder tools/build.sh --fetch filled" in said[0]


def test_two_members_of_one_name_are_refused_in_words_and_every_name_is_checked(given):
    # ADR-0010 B-6: the package's, the engine wheel's and ours
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("python.exe", b"MZ")
        archive.writestr("python.exe", b"MZ, again")
    with open(os.path.join(given["folder"], NAME), "wb") as handle:
        handle.write(data.getvalue())
    lock(given["lock"], hashlib.sha256(data.getvalue()).hexdigest())
    with pytest.raises(bundle.Refused, match="the package holds two members named 'python.exe': refused"):
        build(given)
    assert os.listdir(given["out"]) == []
    for name in ("../x", "a/../b", "/x", "C:x", "a\\b", "a//b", "", ".hidden/x"):
        with pytest.raises(bundle.Refused, match="is not of plain names: refused"):
            bundle.name_checked(name, set(), "the engine's wheel")
    seen = set()
    assert bundle.name_checked("raqib-0.19.0+r2.1.dist-info/RECORD", seen, "w") in seen


def test_a_fetched_package_whose_digest_differs_is_removed(given, tmp_path):
    fetched = str(tmp_path / "fetched")
    package(fetched, {"python.exe": b"another"})
    with pytest.raises(bundle.Refused, match="refused; the file fetched is removed"):
        bundle.build_windows(ROOT, given["out"], (), fetched=fetched, lock_path=given["lock"], say=list().append)
    assert os.listdir(fetched) == []
    with pytest.raises(bundle.Refused, match="differs from its line"):   # a folder given is not ours to empty
        package(given["folder"], {"python.exe": b"another"})
        build(given)
    assert os.listdir(given["folder"]) == [NAME]


@pytest.mark.parametrize("member", ["sub/python.exe", "../python.exe", "C:python.exe", ".pth", "a b"])
def test_a_package_member_that_is_not_a_plain_file_of_a_plain_name_is_refused(given, member):
    digest = package(given["folder"], {member: b"x", "python.exe": b"MZ"})
    lock(given["lock"], digest)
    with pytest.raises(bundle.Refused, match="is not a plain file of a plain name: refused"):
        build(given)
    assert os.listdir(given["out"]) == []


@pytest.mark.parametrize("text", ["", "python-3.13.17-embed-amd64.zip 3.13.16 %s\n" % ("0" * 64),
                                  "python-3.13.17-embed-arm64.zip 3.13.17 %s\n" % ("0" * 64),
                                  "python-3.13.17-embed-amd64.zip 3.13.17 %s\n" % ("0" * 63),
                                  ("python-3.13.17-embed-amd64.zip 3.13.17 %s\n" % ("0" * 64)) * 2])
def test_a_lock_not_of_its_form_is_refused(given, text):
    with open(given["lock"], "w", encoding="ascii") as handle:
        handle.write(text)
    with pytest.raises(bundle.Refused, match="the lock file"):
        build(given)


def test_the_unpacked_bundle_s_app_runs_by_a_python_given_the_folder(given, tmp_path):
    """The folder app, run as python.org's package runs it (measured: `python.exe app`, isolated): here by the
    tests' own Python with -I, so that nothing of this tree or of its install is on its path."""
    path = build(given)
    place = str(tmp_path / "unpacked")
    with zipfile.ZipFile(path) as archive:
        archive.extractall(place)
    top = os.path.join(place, bundle.windows_name(bundle.version_of(ROOT)))
    env = {"PATH": os.environ.get("PATH", ""), "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}

    def run(*args):
        return subprocess.run([sys.executable, "-I", "app"] + list(args), cwd=top, capture_output=True, text=True,
                              env=env, timeout=120)
    said = run("--version")
    assert (said.returncode, said.stdout) == (0, "raqib2 %s\n" % bundle.version_of(ROOT)), said.stderr
    home = str(tmp_path / "home")
    said = run("agent", "status", "--home", home)   # on Windows: the unpacked app judged whole (ADR-0010 B-3)
    assert said.returncode == 2 and said.stdout.splitlines()[:1] == [
        "raqib2 agent status: not enrolled (no state file in %s)" % home], said.stderr
    said = run("engine", "--version")
    assert (said.returncode, said.stdout) == (0, "raqib %s\n" % bundle.engine_version_of(ROOT)), said.stderr
