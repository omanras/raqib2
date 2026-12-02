"""Made-up trees and a stand-in for the installed engine, for the tests of the gate (ADR-0001, Amendment A)."""

import os
import subprocess
import tempfile

import pytest

import gate

# ADR-0005 A-9: collected on Linux alone; the gate says so in its own line of what was not seen.
collect_ignore = [] if gate.linux_alone_line() is None else [path.split("/", 1)[1] for path in gate.LINUX_ALONE]
# ADR-0014 I-1: collected as root on Linux alone; the gate says so in its own line of what was not seen.
collect_ignore += [] if gate.root_alone_line() is None else [path.split("/", 1)[1] for path in gate.ROOT_ALONE]
from raqib2 import agent, engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = gate.Words(engine.REPOSITORY, engine.COMMIT, engine.VERSION)
SITE = os.path.join(os.sep, "site", "raqib")

CLEAN = {
    "HANDOFF.md": "# HANDOFF - a made-up task\n\nScope:\n  pkg/\n",
    "README.md": "See https://github.com/omanras/raqib and write to alice@example.com.\n",
    "pkg/mod.py": "HOST = 'console.example'\nADDRESS = '192.0.2.10'\nHOME = '/home/user/work'\n",
    "docs/notes.md": "Notes, not ASCII here: \u00e9t\u00e9.\n",
}


def git_env():
    env = dict(os.environ)
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(name, None)
    return env


def git(*args, stdin=None):
    done = subprocess.run(["git"] + list(args), check=True, capture_output=True, env=git_env(), input=stdin, timeout=300)
    return done.stdout.decode("ascii").strip()


def track_link(root, path, target):
    """Record `path` in the index as a symbolic link to `target`, as git says of a link (mode 120000), with no
    link made on the file system: the same on every system."""
    blob = git("-C", root, "hash-object", "-w", "--stdin", stdin=target.encode("ascii"))
    git("-C", root, "update-index", "--add", "--cacheinfo", "120000,%s,%s" % (blob, path))


@pytest.fixture
def make_tree(tmp_path):
    """make_tree(files, track=True): a new folder holding `files` (path to text or bytes), a git checkout with
    every file added when `track` is true; returns its root as a string."""
    def make(files, track=True):
        root = tempfile.mkdtemp(dir=str(tmp_path))
        for rel, content in files.items():
            path = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(content.encode("utf-8") if isinstance(content, str) else content)
        if track:
            git("init", "-q", root)
            git("-C", root, "add", "-A", "-f", ".")
        return root
    return make


class StandIn:
    """Stands in for gate.TreeEngine. `version` None: the tree's engine cannot be read. `others` None: what this
    Python has installed cannot be read; else the other engines it has installed beside the tree's."""

    def __init__(self, version=engine.VERSION, others=()):
        self._version = version
        self._others = others

    def version(self):
        if self._version is None:
            raise gate.Unknown("the tree holds no engine at engine/raqib/ (a stand-in)")
        return self._version

    def others(self):
        if self._others is None:
            raise gate.Unknown("its distributions cannot be read (a stand-in)")
        return list(self._others)


@pytest.fixture(scope="session")
def code_folder(tmp_path_factory):
    return str(tmp_path_factory.mktemp("agent-code"))


@pytest.fixture(autouse=True)
def agent_code(code_folder, monkeypatch):
    """ADR-0010 decision 3: on Windows the agent judges the folder its code is imported from. In the tests that is
    this checkout, whose list is the runner's, no place of the agent's (not measured): every test gives the agent a
    code folder of the tests' own, made as a temporary folder is (on Windows by the system's own reading, judged as
    any other); the tests that speak of the code's folder set their own."""
    monkeypatch.setattr(agent, "CODE", code_folder)


@pytest.fixture
def standin():
    return StandIn


def passing_runner(root):
    return 0, "...\n3 passed in 0.01s\n"


@pytest.fixture
def green_kwargs():
    """Everything but the tree stood in as green: the tree's engine, the tests passing, the engine's words given."""
    return {"reader": StandIn(), "runner": passing_runner, "pytest_found": True, "words": WORDS}
