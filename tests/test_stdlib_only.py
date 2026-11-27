"""E6: the standard library only in raqib2/ and tools/; ASCII in every file this task writes; gate.sh is one
line to gate.py."""

import ast
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OURS = {"raqib2", "gate"}


def python_files(folder):
    for base, _dirs, names in os.walk(os.path.join(ROOT, folder)):
        for name in names:
            if name.endswith(".py"):
                yield os.path.join(base, name)


def imported(path):
    with open(path, "rb") as handle:
        tree = ast.parse(handle.read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name.partition(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            yield node.module.partition(".")[0]


@pytest.mark.parametrize("folder", ["raqib2", "tools"])
def test_only_the_standard_library_is_imported(folder):
    paths = list(python_files(folder))
    assert paths
    for path in paths:
        for name in imported(path):
            assert name in sys.stdlib_module_names or name in OURS, (path, name)


def test_every_file_of_this_task_is_ascii():
    paths = [os.path.join(ROOT, name) for name in ("pyproject.toml", os.path.join("tools", "gate.sh"),
                                                   os.path.join(".github", "workflows", "gate.yml"))]
    for folder in ("raqib2", "tools", "tests"):
        paths += list(python_files(folder))
    for path in paths:
        with open(path, "rb") as handle:
            assert handle.read().isascii(), path


def test_gate_sh_is_one_line_to_gate_py():
    with open(os.path.join(ROOT, "tools", "gate.sh"), encoding="ascii") as handle:
        lines = [line for line in handle.read().splitlines() if line.strip()]
    assert lines == ["#!/bin/sh", 'exec "${PYTHON:-python3}" "$(dirname "$0")/gate.py" "$@"']


def test_gate_sh_is_executable_in_the_tree():
    done = subprocess.run(["git", "-C", ROOT, "ls-files", "-s", "tools/gate.sh"], capture_output=True, text=True)
    assert done.stdout.startswith("100755 "), done.stdout
