"""ADR-0006 with its Amendment A: the engine of engine/ is the base brought from the public repository, byte for
byte, and the changes this repository's ADRs name (decision 1, A-2); the allowance holds the lines of the base that
check (c) finds and no other (A-1, D-15); the tests left are named (A-3); the engine imported is the tree's, and its
version says the base and the count (decision 3, A-4)."""

import hashlib
import os
import tomllib

import gate
import raqib
import raqib2
from raqib2 import engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, "engine")
# The files of the base this repository has changed, each with the ADR that names the change.
CHANGED = {
    "engine/raqib/__init__.py": "ADR-0006 decision 3: the version says the base and this repository's count",
    "engine/raqib/host.py": "ADR-0006 decision 4: the record of rounds bounded and turned over, and said",
    "engine/raqib/cli.py": "ADR-0006 decision 4: the watch's flag of the bound, --record-most",
    "engine/raqib/event.py": "ADR-0006 decision 3: the version of this build read as its base's numbers (HA-2)",
}
# The files this repository has added under engine/, each with why.
ADDED = {
    "engine/BASE.sha256": "decision 1: the digests of the base, written at the bringing",
    "engine/ALLOWED": "A-1: the allowance, written at the bringing",
    "engine/LEFT": "A-3: the engine's tests not brought, and those not run, each with its reason",
    "engine/tests/test_record_bound.py": "decision 4: the bound tested in the engine's own run",
}
# A-1: the digest of the allowance as it was written at the bringing; it changes by a ruling, never by a task.
ALLOWED_DIGEST = "a970ddfa0e605572c9387be48e74a44bdbb737e87b4e1c883e798a11e1ecd102"


def digest(path):
    with open(os.path.join(ROOT, path), "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def base():
    with open(os.path.join(ENGINE, "BASE.sha256"), encoding="ascii") as handle:
        return dict(reversed(line.split("  ", 1)) for line in handle.read().splitlines())


def under_engine():
    return sorted(os.path.relpath(os.path.join(top, name), ROOT).replace(os.sep, "/")
                  for top, folders, names in os.walk(ENGINE) if "__pycache__" not in top for name in names)


def test_every_file_of_the_base_is_there_and_unchanged_but_those_named_changed():
    held = base()
    assert len(held) == 400 and all(path.startswith(("engine/raqib/", "engine/tests/")) or path == "engine/LICENSE"
                                    for path in held)
    assert under_engine() == sorted(set(held) | set(ADDED))
    for path, was in held.items():
        if path in CHANGED:
            assert digest(path) != was, "%s is named as changed and is not" % path
        else:
            assert digest(path) == was, path
    assert set(CHANGED) <= set(held) and not set(ADDED) & set(held)


def test_the_tests_left_are_named_with_a_reason_and_those_not_brought_are_not_in_the_tree():
    left = gate.read_left(ROOT)
    assert len(left) == 25 + 151 and all(why.startswith(("not brought: ", "not run: ")) for _name, why in left)
    for name, why in left:
        path = os.path.join(ENGINE, *name.partition("::")[0].split("/"))
        assert os.path.exists(path) == why.startswith("not run: "), name
        assert ("::" in name) == why.startswith("not run: "), name
    assert ("tests/test_gate.py", "not brought: it tests the public repository's own gate (tools/gate.py) against "
            "its own checkout (A-3)") in left


def test_the_allowance_is_the_one_written_at_the_bringing_and_holds_the_base_s_lines_and_no_other():
    assert digest("engine/ALLOWED") == ALLOWED_DIGEST
    entries = gate.read_allowance(ROOT)
    held = base()
    assert {path for _d, path, _k in entries} <= set(held)
    for path in held:
        if path in CHANGED:
            continue
        with open(os.path.join(ROOT, path), "rb") as handle:
            assert gate.allowance_of(path, handle.read()) == {e for e in entries if e[1] == path}, path
    for path in CHANGED:   # a changed file of the engine brings no new line: every line check (c) finds is allowed
        with open(os.path.join(ROOT, path), "rb") as handle:
            assert gate.allowance_of(path, handle.read()) <= entries, path


def test_the_gate_passes_an_allowed_line_in_its_own_file_alone(make_tree):
    line = "ADDRESS = '%s'" % ".".join(["10", "1", "2", "3"])
    key = (hashlib.sha256(line.encode("ascii")).hexdigest(), "engine/raqib/a.py",
           "an IPv4 address outside the documentation ranges")
    files = {"engine/ALLOWED": gate.allowance_text({key}), "engine/raqib/a.py": line + "\n"}
    result = gate.check_names(make_tree(files), sorted(files))
    assert result.ok and result.detail.endswith("; 1 line(s) of the engine passed by the allowance fixed at its "
                                                "bringing (ADR-0006 A-1, D-15)")
    for path, text in (("engine/raqib/b.py", line + "\n"), ("pkg/a.py", line + "\n"),
                       ("engine/raqib/a.py", line + "  # moved\n"),
                       ("engine/raqib/a.py", line + "\nOTHER = '%s'\n" % ".".join(["10", "9", "8", "7"]))):
        files = {"engine/ALLOWED": gate.allowance_text({key}), path: text}
        result = gate.check_names(make_tree(files), sorted(files))
        assert not result.ok and len(result.offences) == 1 and "an IPv4 address" in result.offences[0], (path, text)


def test_an_allowance_not_of_its_form_fails_the_check_and_never_passes_more(make_tree):
    files = {"engine/ALLOWED": "not a line of it\n", "pkg/a.py": "A = 1\n"}
    try:
        gate.check_names(make_tree(files), sorted(files))
    except ValueError as exc:
        assert "engine/ALLOWED:1: not a line of the allowance" in str(exc)
    else:
        raise AssertionError("an allowance not of its form was read")


def test_the_engine_imported_is_the_tree_s_and_its_version_says_the_base_and_the_count():
    assert os.path.dirname(os.path.abspath(raqib.__file__)) == os.path.join(ENGINE, "raqib")
    assert raqib.__version__ == engine.VERSION == "%s+r2.%d" % (engine.BASE, engine.CHANGES) == "0.19.0+r2.1"
    assert engine.COMMIT == "5ed39bd2a619bf5585da7fc131891926ed43b02a" and engine.REPOSITORY.endswith("/raqib")
    assert gate.read_words(ROOT) == (engine.REPOSITORY, engine.COMMIT, engine.VERSION)


def test_pyproject_names_no_engine_and_the_tests_find_the_tree_s():
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as handle:
        data = tomllib.load(handle)
    assert data["project"]["dependencies"] == [] and "git+" not in str(data)
    assert data["tool"]["pytest"]["ini_options"]["pythonpath"] == [".", "tools", "engine"]
    assert data["tool"]["setuptools"]["packages"] == ["raqib2", "raqib2.server"]
    assert raqib2.__version__ == data["project"]["version"] == "0.5.0" and data["project"]["requires-python"] == ">=3.11"
