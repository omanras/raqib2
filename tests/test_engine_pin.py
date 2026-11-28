"""E1: the engine is named by a commit and the version beside it, and pyproject.toml holds the same pin."""

import os
import re
import tomllib

import gate
import raqib2
from raqib2 import engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _project():
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as handle:
        return tomllib.load(handle)["project"]


def test_engine_names_the_repository_a_commit_and_a_version():
    assert engine.REPOSITORY == "https://github.com/omanras/raqib"
    assert re.fullmatch(r"[0-9a-f]{40}", engine.COMMIT)
    assert re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", engine.VERSION)


def test_pyproject_has_the_one_dependency_the_engine_at_that_commit():
    assert _project()["dependencies"] == ["raqib @ git+%s@%s" % (engine.REPOSITORY, engine.COMMIT)]


def test_the_dependency_names_no_branch_tag_or_range():
    (line,) = _project()["dependencies"]
    ref = line.rpartition("@")[2]
    assert ref == engine.COMMIT
    for sign in ("<", ">", "=", "~", "*", ","):
        assert sign not in line


def test_the_version_of_raqib2_and_the_python_it_needs():
    assert raqib2.__version__ == "0.5.0"
    project = _project()
    assert project["version"] == raqib2.__version__
    assert project["requires-python"] == ">=3.11"


def test_the_gate_reads_the_same_three_words_from_the_tree():
    assert gate.read_pin(ROOT) == (engine.REPOSITORY, engine.COMMIT, engine.VERSION)
