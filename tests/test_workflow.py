"""E5: the workflow of decision 6, read by its lines (the standard library has no YAML reader)."""

import os
import re

import pytest

from raqib2 import engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, ".github", "workflows", "gate.yml")

with open(PATH, encoding="ascii") as _handle:
    TEXT = _handle.read()
LINES = TEXT.splitlines()
CODE = [line for line in LINES if line.strip() and not line.lstrip().startswith("#")]


def jobs():
    """Each job's name and its lines: a job starts at a two-space key under `jobs:`."""
    start = LINES.index("jobs:")
    found, name = {}, None
    for line in LINES[start + 1:]:
        match = re.fullmatch(r"  ([a-z0-9_-]+):", line)
        if match:
            name = match.group(1)
            found[name] = []
        elif name and line.strip():
            found[name].append(line.strip())
    return found


def test_no_commit_and_no_engine_url_is_typed_in_the_workflow():
    assert not re.search(r"[0-9a-fA-F]{40}", TEXT)
    assert engine.COMMIT not in TEXT
    assert engine.REPOSITORY not in TEXT
    assert "omanras" not in TEXT and "git+" not in TEXT and "raqib @" not in TEXT


def test_it_runs_at_every_push_and_by_hand():
    assert CODE[CODE.index("on:") + 1:CODE.index("on:") + 3] == ["  push:", "  workflow_dispatch:"]


def test_permissions_are_contents_read_and_no_secret_is_used():
    assert CODE[CODE.index("permissions:") + 1] == "  contents: read"
    assert "secrets" not in TEXT and not re.search(r":\s*write\b", TEXT)


def test_one_job_per_system():
    assert sorted(jobs()) == ["linux", "macos", "windows"]
    assert "runs-on: ubuntu-latest" in jobs()["linux"]
    assert "runs-on: windows-latest" in jobs()["windows"]
    assert "runs-on: macos-latest" in jobs()["macos"]


def test_macos_runs_only_at_pushes_to_main_and_when_asked_by_hand():
    conditions = [line for line in jobs()["macos"] if line.startswith("if:")]
    assert conditions == ["if: github.event_name == 'workflow_dispatch' || "
                          "(github.event_name == 'push' && github.ref == 'refs/heads/main')"]
    for name in ("linux", "windows"):
        assert not [line for line in jobs()[name] if line.startswith("if:")]


@pytest.mark.parametrize("name", ["linux", "windows", "macos"])
def test_each_job_checks_out_without_line_ending_conversion_then_installs_then_runs_the_gate(name):
    lines = jobs()[name]
    no_conversion = lines.index("run: git config --global core.autocrlf false")
    checkout = lines.index("uses: actions/checkout@v4")
    python = lines.index('python-version: "3.12"')
    installs = [i for i, line in enumerate(lines) if "pip" in line and "install" in line]
    gate_run = lines.index("run: python tools/gate.py")
    assert len(installs) == 1
    assert no_conversion < checkout < python < installs[0] < gate_run


@pytest.mark.parametrize("name", ["linux", "windows", "macos"])
def test_the_install_line_reads_pyproject_toml_and_installs_pytest(name):
    (install,) = [line for line in jobs()[name] if "pip" in line and "install" in line]
    assert "tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies']" in install
    assert "'install', 'pytest', *deps" in install


def test_one_python_for_every_job():
    versions = set(re.findall(r"python-version: \"([0-9.]+)\"", TEXT))
    assert versions == {"3.12"}
