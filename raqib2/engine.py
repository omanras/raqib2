"""The engine Raqib 2 is built on, named by a commit (ADR-0001, decision 1).

Three words: the repository, the commit (forty hex digits), and the version that commit says of itself.
pyproject.toml holds the one dependency, the engine at this repository and this commit, and a test ties the two
files so that neither moves alone. The pin moves only by a commit of the Table's that names the Raqib changelog
entry it moves to; never a branch, a tag alone, or a range of versions. Nothing of the engine is copied here.
"""

REPOSITORY = "https://github.com/omanras/raqib"
COMMIT = "b9b4e8b7ec454c3127799d6abc9a049938947d1b"
VERSION = "0.17.0"
