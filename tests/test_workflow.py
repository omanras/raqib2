"""The workflow of decision 6, A-11 and Amendment D (D-2, D-3), read by its lines (the standard library has no YAML reader), and
pyproject.toml's `test` extra; the install line reads the `server` extra too (ADR-0002, decision 7)."""

import importlib.metadata
import os
import re
import tomllib

import pytest

from raqib2 import engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, ".github", "workflows", "gate.yml")
SYSTEMS = ["linux", "windows"]   # D-2: no macOS job; it returns with macOS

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


def block(key):
    """The lines under a top-level key, up to the next one."""
    start = CODE.index(key + ":")
    lines = []
    for line in CODE[start + 1:]:
        if not line.startswith(" "):
            break
        lines.append(line)
    return lines


def test_no_commit_and_no_engine_url_is_typed_in_the_workflow():
    assert not re.search(r"[0-9a-fA-F]{40}", TEXT)
    assert engine.COMMIT not in TEXT
    assert engine.REPOSITORY not in TEXT
    assert "omanras" not in TEXT and "git+" not in TEXT and "raqib @" not in TEXT


def test_it_runs_at_a_push_to_main_and_when_asked_by_hand_and_at_no_other_push():
    # D-3: a branch is read before its merge by a run asked by hand; not at every push, for the minutes
    assert block("on") == ["  push:", '    branches: ["main"]', "  workflow_dispatch:"]
    assert "tags" not in TEXT and "pull_request" not in TEXT and "schedule" not in TEXT


def test_permissions_are_contents_read_and_no_secret_is_used():
    assert block("permissions") == ["  contents: read"]
    assert "secrets" not in TEXT and not re.search(r":\s*write\b", TEXT)


def test_a_run_is_one_of_a_group_named_by_its_event_and_its_ref():
    assert block("concurrency") == [
        "  group: gate-${{ github.event_name }}-${{ github.ref }}-${{ (github.event_name == 'push' && github.ref != "
        "'refs/heads/main') && 'push' || github.run_id }}",
        "  cancel-in-progress: ${{ github.event_name == 'push' && github.ref != 'refs/heads/main' }}",
    ]


def test_one_job_per_system_linux_and_windows_and_none_for_macos():
    assert sorted(jobs()) == sorted(SYSTEMS)
    assert "runs-on: ubuntu-latest" in jobs()["linux"]
    assert "runs-on: windows-latest" in jobs()["windows"]
    assert "macos" not in "".join(CODE).lower()


def test_each_job_runs_at_every_run_of_the_workflow_with_no_condition_of_its_own():
    for name in SYSTEMS:
        assert not [line for line in jobs()[name] if line.startswith("if:")]


def test_its_own_words_at_its_head_say_when_it_runs_and_that_there_is_no_macos_job():
    head = " ".join(line.lstrip("# ") for line in LINES[:LINES.index("name: gate")])
    assert "Linux and Windows (ADR-0001, decision 6, A-11 and Amendment D)" in head
    assert "at a push to main, and when asked by hand (workflow_dispatch)" in " ".join(head.split())
    assert "There is no macOS job: it returns with macOS (D-2)" in " ".join(head.split())


@pytest.mark.parametrize("name", SYSTEMS)
def test_the_linux_job_ends_after_twenty_minutes_and_the_others_after_ten(name):
    # ADR-0007 decision 7: the Linux job makes the engine's own run too
    want = "timeout-minutes: 20" if name == "linux" else "timeout-minutes: 10"
    assert [line for line in jobs()[name] if line.startswith("timeout-minutes:")] == [want]


GATE = "run: python tools/gate.py"


@pytest.mark.parametrize("name", SYSTEMS)
def test_each_job_runs_the_gate_as_it_is_and_the_workflow_injects_nothing(name):
    # ADR-0007 A-8: the engine's run on Linux alone is the gate's own rule (tests/test_gate_engine_run.py)
    assert GATE in jobs()[name]
    assert "differs=" not in TEXT and "import gate" not in TEXT and "python -c" not in "".join(
        line for line in jobs()[name] if "gate" in line)


@pytest.mark.parametrize("name", SYSTEMS)
def test_the_linux_job_alone_takes_the_history_it_needs_to_find_main(name):
    lines = jobs()[name]
    deep = "fetch-depth: 0" in lines
    finds = "run: git rev-parse --verify --quiet refs/heads/main > /dev/null || git branch main origin/main" in lines
    assert deep == finds == (name == "linux")


@pytest.mark.parametrize("name", SYSTEMS)
def test_each_checkout_keeps_no_credential(name):
    lines = jobs()[name]
    checkout = lines.index("uses: actions/checkout@v4")
    assert lines[checkout + 1:checkout + 3] == ["with:", "persist-credentials: false"]
    assert not [line for line in lines if "persist-credentials: true" in line]


@pytest.mark.parametrize("name", SYSTEMS)
def test_each_job_checks_out_without_line_ending_conversion_then_installs_then_runs_the_gate(name):
    lines = jobs()[name]
    no_conversion = lines.index("run: git config --global core.autocrlf false")
    checkout = lines.index("uses: actions/checkout@v4")
    python = lines.index('python-version: "3.12"')
    installs = [i for i, line in enumerate(lines) if "pip" in line and "install" in line]
    gate_run = lines.index(GATE)
    assert len(installs) == 1
    assert no_conversion < checkout < python < installs[0] < gate_run


@pytest.mark.parametrize("name", SYSTEMS)
def test_the_install_line_installs_from_the_tree_s_pyproject_toml_with_no_pin(name):
    # ADR-0007 decision 7: the engine is the tree's own (ADR-0006); nothing names a pin
    (install,) = [line for line in jobs()[name] if "pip" in line and "install" in line and "python -c" in line]
    assert "project = tomllib.load(open('pyproject.toml', 'rb'))['project']" in install
    assert ("'install', *project['optional-dependencies']['test'], *project['optional-dependencies']['server']]"
            in install)
    assert "['dependencies']" not in install and "pin" not in install.lower()


VENV = "run: sudo apt-get install --yes python3-venv"
VENV_SAYS = 'run: /usr/bin/python3 -I -c "import ensurepip, sys, venv; print(sys.version, ensurepip.version())"'


@pytest.mark.parametrize("name", SYSTEMS)
def test_the_linux_job_alone_sees_the_system_s_own_python_has_its_venv_before_the_gate(name):
    # ADR-0001 E-1: the test of the whole install takes the system's own Python, and is red where none fits
    lines = jobs()[name]
    steps = [i for i, line in enumerate(lines) if "apt-get" in line or "/usr/bin/python3" in line]
    if name != "linux":
        assert steps == []
        return
    assert steps == [lines.index(VENV), lines.index(VENV_SAYS)] and steps[0] < steps[1] < lines.index(GATE)
    assert lines.index('python-version: "3.12"') < lines.index(VENV)
    head = " ".join(" ".join(line.lstrip("# ") for line in LINES[:LINES.index("name: gate")]).split())
    assert "has its venv (the package python3-venv, by apt-get as root)" in head
    assert "the test of the endpoint's whole install takes that Python, and is red where none fits" in head


def test_pytest_s_version_is_typed_nowhere_in_the_workflow():
    assert not re.search(r"pytest\s*[=<>~!]", TEXT)
    assert "'pytest'" not in TEXT
    assert not re.search(r"[0-9]+\.[0-9]+\.[0-9]+", TEXT)


def test_one_python_for_every_job():
    assert set(re.findall(r"python-version: \"([0-9.]+)\"", TEXT)) == {"3.12"}


def test_pyproject_names_pytest_at_one_exact_version_the_one_running():
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as handle:
        extra = tomllib.load(handle)["project"]["optional-dependencies"]
    assert list(extra) == ["test", "server", "postgresql"]
    line, *others = extra["test"]
    match = re.fullmatch(r"pytest==([0-9]+\.[0-9]+\.[0-9]+)", line)
    assert match, line
    assert match.group(1) == pytest.__version__
    assert others == ["httpx==0.29.0"]   # the test client's own (ADR-0003); the only other line
    assert importlib.metadata.version("httpx") == "0.29.0"   # the one installed (ADR-0003 B-12)
