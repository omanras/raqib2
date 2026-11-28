"""Made-up trees and a stand-in for the installed engine, for the tests of the gate (ADR-0001, Amendment A)."""

import os
import subprocess
import tempfile

import pytest

import gate

# ADR-0005 A-9: collected on Linux alone; the gate says so in its own line of what was not seen.
collect_ignore = [] if gate.linux_alone_line() is None else [path.split("/", 1)[1] for path in gate.LINUX_ALONE]
from raqib2 import engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIN = gate.Pin(engine.REPOSITORY, engine.COMMIT, engine.VERSION)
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
    done = subprocess.run(["git"] + list(args), check=True, capture_output=True, env=git_env(), input=stdin)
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
    """Stands in for gate.InstalledEngine. `version` None: no engine. `record` None: no record. `location`
    None: the module has no file. `files` None: the distribution lists none."""

    def __init__(self, version=engine.VERSION, record="pinned", location="inside", files="the engine's"):
        self._version = version
        self._record = record
        self._location = location
        self._files = files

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

    def location(self):
        if self._location is None:
            raise gate.Unknown("the engine imported has no file (a stand-in)")
        return os.path.join(SITE, "__init__.py") if self._location == "inside" else self._location

    def files(self):
        if self._files is None:
            raise gate.Unknown("its distribution lists no files (a stand-in)")
        if self._files == "the engine's":
            return [os.path.join(SITE, "__init__.py"), os.path.join(SITE, "rules.py")]
        return self._files


@pytest.fixture
def standin():
    return StandIn


def passing_runner(root):
    return 0, "...\n3 passed in 0.01s\n"


@pytest.fixture
def green_kwargs():
    """Everything but the tree stood in as green: the engine pinned, the tests passing, the pin given."""
    return {"reader": StandIn(), "runner": passing_runner, "pytest_found": True, "pin": PIN}
