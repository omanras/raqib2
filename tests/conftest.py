"""Made-up trees and a stand-in for the installed engine, for the tests of the gate (ADR-0001)."""

import os
import subprocess
import tempfile

import pytest

import gate
from raqib2 import engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIN = gate.Pin(engine.REPOSITORY, engine.COMMIT, engine.VERSION)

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


def git(*args):
    subprocess.run(["git"] + list(args), check=True, capture_output=True, env=git_env())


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
    """Stands in for gate.InstalledEngine: `version` None means no engine; `record` None means no record."""

    def __init__(self, version=engine.VERSION, record="pinned"):
        self._version = version
        self._record = record

    def version(self):
        if self._version is None:
            raise gate.Unknown("no engine is installed (a stand-in)")
        return self._version

    def record(self):
        if self._record is None:
            raise gate.Unknown("its distribution holds no direct_url.json (a stand-in)")
        if self._record == "pinned":
            return '{"url": "%s", "vcs_info": {"vcs": "git", "commit_id": "%s"}}' % (engine.REPOSITORY,
                                                                                    engine.COMMIT)
        return self._record


@pytest.fixture
def standin():
    return StandIn


def passing_runner(root):
    return 0, "...\n3 passed in 0.01s\n"


@pytest.fixture
def green_kwargs():
    """Everything but the tree stood in as green: the engine pinned, the tests passing, the pin given."""
    return {"reader": StandIn(), "runner": passing_runner, "pytest_found": True, "pin": PIN}
