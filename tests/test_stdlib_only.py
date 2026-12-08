"""E6: the standard library only in raqib2/ and tools/, but raqib2/server/, which may import the engine and the
dependencies named in pyproject.toml's `server` extra, each at one exact version (ADR-0002, decision 7); ASCII in
every file this task writes; gate.sh is one line to gate.py."""

import ast
import importlib.metadata
import os
import re
import subprocess
import sys
import tomllib

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OURS = {"raqib2", "gate"}
SERVER = os.path.join(ROOT, "raqib2", "server") + os.sep
ENGINE = "raqib"
EXACT = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([0-9]+\.[0-9]+\.[0-9]+)")
# A dependency of the `server` extra that no code of ours imports: python-multipart, which starlette's own form
# parser imports (as python_multipart) to read a posted form (ADR-0003, decision 1).
NEEDED_NOT_IMPORTED = {"python-multipart": "python_multipart"}


# ADR-0010 C-1: the Windows service's runner and the install use the engine's measured calls to the service manager
# and its reading of a service (raqib.winservice, raqib.winmanager), which take a service's name as a thing given
WINDOWS = {os.path.join(ROOT, "raqib2", name) for name in ("winsvc.py", "wininstall.py")}
# ADR-0012 decision 7: the endpoint judges a policy again by its own engine - in the judging's child alone, whose
# function (raqib2/policy.py judged) imports the engine's overlay and form; the agent's own process imports none of it
POLICY = os.path.join(ROOT, "raqib2", "policy.py")
# ADR-0015 decision 6: the status app kept running hands each notice to the system's notifier through the engine's own
# (raqib.notify), imported in engine_notifier() alone; P4.6 (ADR-0015 C-4): and on Windows the engine's own tray icon
# (raqib.tray), in engine_tray() alone; nothing else of raqib2/notice.py names the engine
NOTICE = os.path.join(ROOT, "raqib2", "notice.py")


def extra(name):
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as handle:
        return tomllib.load(handle)["project"]["optional-dependencies"][name]


def server_modules():
    """The names the server may import beside the standard library, ours and the engine: the `server` extra's."""
    names = {EXACT.fullmatch(line).group(1).lower() for line in extra("server")}
    return names - set(NEEDED_NOT_IMPORTED)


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
def test_only_the_standard_library_is_imported_but_by_the_server(folder):
    paths = list(python_files(folder))
    assert paths
    for path in paths:
        allowed = server_modules() | {ENGINE} if path.startswith(SERVER) else {ENGINE} if path in WINDOWS | {
            POLICY, NOTICE} else set()
        for name in imported(path):
            assert name in sys.stdlib_module_names or name in OURS or name in allowed, (path, name)


def test_the_endpoint_s_policy_imports_the_engine_in_the_judging_s_child_alone():
    """ADR-0012 decision 7: raqib2/policy.py names the engine inside judged() alone (the child's), never at its top;
    no other module of the endpoint's but the Windows service's names it."""
    with open(POLICY, "rb") as handle:
        tree = ast.parse(handle.read())
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            assert ENGINE not in list(imported_of(node)), ast.dump(node)
    holders = [f.name for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and any(
        ENGINE in list(imported_of(n)) for n in ast.walk(f) if isinstance(n, (ast.Import, ast.ImportFrom)))]
    assert holders == ["judged"]
    with open(NOTICE, "rb") as handle:   # ADR-0015 decision 6: the engine's notifier, in the app's own function alone
        tree = ast.parse(handle.read())
    assert [f.name for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and any(
        ENGINE in list(imported_of(n)) for n in ast.walk(f) if isinstance(n, (ast.Import, ast.ImportFrom)))] == [
        "engine_tray", "engine_notifier"]
    for path in python_files("raqib2"):
        if not path.startswith(SERVER) and path not in WINDOWS | {POLICY, NOTICE}:
            assert ENGINE not in set(imported(path)), path


def imported_of(node):
    if isinstance(node, ast.Import):
        for alias in node.names:
            yield alias.name.partition(".")[0]
    elif node.level == 0:
        yield node.module.partition(".")[0]


def test_nothing_outside_the_server_imports_it_but_the_command_s_own_entry():
    """ADR-0002 A-5: an endpoint's module never imports the server; cli.py does, inside the functions of its
    commands alone, so that `raqib2 --version` runs on the standard library."""
    for path in python_files("raqib2"):
        if path.startswith(SERVER):
            continue
        with open(path, "rb") as handle:
            tree = ast.parse(handle.read())
        top = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        for node in ast.walk(tree):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import) else
                     [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            server = [n for n in names if n.startswith("raqib2.server")] or (
                ["raqib2.server"] if isinstance(node, ast.ImportFrom) and node.module == "raqib2" and any(
                    a.name == "server" for a in node.names) else [])
            if server:
                assert os.path.basename(path) == "cli.py" and node not in top, (path, server)
    done = subprocess.run([sys.executable, "-I", "-S", "-c", "import sys; sys.path.insert(0, %r); "
                           "from raqib2 import cli; cli.main(['--version'])" % ROOT], capture_output=True, text=True, timeout=300)
    assert done.stdout.startswith("raqib2 "), done.stderr


def test_the_server_imports_what_its_extra_names():
    found = set()
    for path in python_files(os.path.join("raqib2", "server")):
        found.update(name for name in imported(path) if name not in sys.stdlib_module_names and name not in OURS)
    assert found == server_modules() | {ENGINE}


def test_a_dependency_no_code_of_ours_imports_is_one_the_server_s_dependencies_import():
    from starlette import formparsers
    names = {EXACT.fullmatch(line).group(1).lower() for line in extra("server")}
    assert set(NEEDED_NOT_IMPORTED) <= names
    assert formparsers.multipart.__name__ == NEEDED_NOT_IMPORTED["python-multipart"]


@pytest.mark.parametrize("name", ["server", "postgresql"])
def test_each_server_dependency_is_named_at_one_exact_version_the_one_installed(name):
    """The `server` extra is installed wherever the tests run (the workflow installs it); a database's driver only
    where its server is, and where it is installed it is the version named."""
    lines = extra(name)
    assert lines
    for line in lines:
        match = EXACT.fullmatch(line)
        assert match, line
        try:
            installed = importlib.metadata.version(match.group(1))
        except importlib.metadata.PackageNotFoundError:
            assert name != "server", line
            continue
        assert installed == match.group(2), line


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
    done = subprocess.run(["git", "-C", ROOT, "ls-files", "-s", "tools/gate.sh"], capture_output=True, text=True, timeout=300)
    assert done.stdout.startswith("100755 "), done.stdout
