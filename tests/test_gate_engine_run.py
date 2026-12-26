"""ADR-0006 A-3 and B-3: the engine's own tests are run by the gate as their own run, from engine/, where the working
tree - what git tracks and what it does not - differs from main under engine/, in pyproject.toml or in tools/gate.py,
or where main is not found; otherwise it says they were not run and why. The count deselected is held to the ids
engine/LEFT names, the engine's skips to the count the gate holds, and the files not brought are said; a
skip of this repository's own tests is refused still, but one taken by ADR-0028 A-1, and said."""

import os
import subprocess

import pytest

import gate

OURS = (0, "...\n3 passed in 0.01s\n")
LEFT = ("tests/test_a.py  not brought: a reason\n"
        "tests/test_b.py::test_c  not run: another reason\n"
        "tests/test_b.py::test_d  not run: another reason\n")


def tree(tmp_path, engine=True, left=LEFT):
    if engine:
        (tmp_path / "engine" / "tests").mkdir(parents=True)
        (tmp_path / "engine" / "LEFT").write_text(left)
    return str(tmp_path)


# ADR-0001 D-4: a test of the gate says which system it speaks of - the platform the gate reads, given as check_tests
# takes it - with a case for Linux and a case for another system; none holds Linux's line elsewhere.
SYSTEMS = ["linux", "win32"]


def never(root):
    raise AssertionError("the engine's run was made")


def run(tmp_path, summary, code=0, changed=True, skips_most=5, ours=OURS, system="linux"):
    return gate.check_tests(tree(tmp_path), lambda root: ours, True, lambda root: (code, summary),
                            lambda root: (changed, "why"), skips_most, system=system)


def not_made_elsewhere(tmp_path, system, changed=True, ours=OURS):
    """On a system that is not Linux the engine's run is not made, whatever the tree differs by (ADR-0007 A-8):
    this repository's own run alone, and the gate's line that says so, naming the system."""
    result = gate.check_tests(tree(tmp_path), lambda root: ours, True, never, lambda root: (changed, "why"), 5,
                              system=system)
    assert result.unseen == gate.ENGINE_RUN_LINUX_ALONE % (system, 1)
    return result


def test_with_no_engine_tests_in_the_tree_nothing_is_run_and_that_is_said(tmp_path):
    result = gate.check_tests(tree(tmp_path, engine=False), lambda root: OURS, True, never)
    assert result.ok and result.unseen == gate.ENGINE_RUN_NONE


@pytest.mark.parametrize("system", SYSTEMS)
def test_where_the_tree_does_not_differ_it_is_not_run_and_why_and_the_files_not_brought_are_said(tmp_path, system):
    result = gate.check_tests(tree(tmp_path), lambda root: OURS, True, never,
                              lambda root: (False, "the working tree does not differ"), system=system)
    assert result.ok and result.detail == "3 passed in 0.01s"
    if system == "linux":
        assert result.unseen == gate.ENGINE_RUN_NOT % ("the working tree does not differ", 1)
    else:   # the gate's own rule first: not run because the system is not Linux, whatever the tree
        assert result.unseen == gate.ENGINE_RUN_LINUX_ALONE % (system, 1)


@pytest.mark.parametrize("system", SYSTEMS)
@pytest.mark.parametrize("changed", [True, None])
def test_where_it_differs_or_cannot_be_told_it_is_run_and_its_counts_are_said(tmp_path, changed, system):
    if system != "linux":
        result = not_made_elsewhere(tmp_path, system, changed)
        assert result.ok and result.detail == "3 passed in 0.01s"
        return
    result = run(tmp_path, "..s\n10 passed, 3 skipped, 2 deselected in 1.00s\n", changed=changed, system=system)
    assert result.ok and result.detail == ("3 passed in 0.01s; the engine's own run (engine/; why): 10 passed, "
                                           "3 skipped, 2 deselected in 1.00s")
    assert result.unseen == gate.ENGINE_SKIPPED % (3, 5, 2, 1)


@pytest.mark.parametrize("summary, words", [
    ("10 passed, 1 deselected in 1.00s\n", "1 deselected, not the 2 ids engine/LEFT names"),
    ("10 passed, 9 deselected in 1.00s\n", "9 deselected, not the 2 ids engine/LEFT names"),
    ("10 passed, 6 skipped, 2 deselected in 1.00s\n", "6 skipped by the engine, past the 5 the gate holds")])
@pytest.mark.parametrize("system", SYSTEMS)
def test_a_count_deselected_not_left_s_or_skips_past_the_gate_s_count_is_red(tmp_path, summary, words, system):
    if system != "linux":   # no engine's run elsewhere, so no count of it to hold: this repository's run alone
        result = not_made_elsewhere(tmp_path, system)
        assert result.ok and result.detail == "3 passed in 0.01s" and words not in result.detail
        return
    result = run(tmp_path, summary, system=system)
    assert not result.ok and result.detail.endswith(words)


@pytest.mark.parametrize("system", SYSTEMS)
def test_an_engine_run_that_fails_is_red_and_names_its_failures(tmp_path, system):
    if system != "linux":
        result = not_made_elsewhere(tmp_path, system)
        assert result.ok and result.offences == () and "the engine's run" not in result.detail
        return
    result = run(tmp_path, "FAILED tests/test_x.py::test_y\n1 failed, 9 passed, 2 deselected in 1.00s\n", code=1,
                 system=system)
    assert not result.ok and result.offences == ("engine/tests: FAILED tests/test_x.py::test_y",)
    assert "the engine's run does not pass (pytest exit 1)" in result.detail


@pytest.mark.parametrize("system", SYSTEMS)
def test_our_own_skip_is_still_refused_whatever_the_engine_s_run(tmp_path, system):
    ours = (0, ".s\n1 passed, 1 skipped in 0.1s\n")
    result = (run(tmp_path, "5 passed, 2 deselected in 1.00s\n", ours=ours, system=system) if system == "linux" else
              not_made_elsewhere(tmp_path, system, ours=ours))
    assert not result.ok and "1 skipped" in result.detail and "a test that did not run" in result.detail


@pytest.mark.parametrize("system", SYSTEMS)
@pytest.mark.parametrize("holds", [False, True])
def test_our_own_skip_for_what_the_machine_lacks_is_taken_and_said_beside_the_engine_s_run(
        tmp_path, monkeypatch, system, holds):
    """ADR-0028 A-1: taken, and carried through the engine's own run with its line; the engine's skips are never
    counted among ours, and where the gate's own look finds the thing here the run is red."""
    monkeypatch.setattr(gate, "SKIPS", (("a made-up lack", lambda: holds),))
    ours = (0, ".s\nSKIPPED [1] tests/test_a.py:3: a made-up lack\n1 passed, 1 skipped in 0.1s\n")
    result = (run(tmp_path, "5 passed, 3 skipped, 2 deselected in 1.00s\n", ours=ours, system=system)
              if system == "linux" else not_made_elsewhere(tmp_path, system, ours=ours))
    assert result.ok is not holds
    assert result.skips == (None if holds else gate.SKIPPED_TAKEN % (1, "1 - a made-up lack"))
    if holds:
        assert "not every test passed - 1 skipped; a test that did not run" in result.detail


def test_the_gate_says_the_engine_s_line_before_the_lines_of_what_it_does_not_see(make_tree, green_kwargs):
    code, lines = gate.gate(make_tree({"HANDOFF.md": "# a made-up task\n", "pkg/a.py": "A = 1\n"}), **green_kwargs)
    at = lines.index(gate.ENGINE_RUN_NONE)
    assert lines[at + 1:at + 1 + len(gate.UNSEEN_LINES)] == list(gate.UNSEEN_LINES)


def git(root, *args):
    subprocess.run(["git", "-C", root, "-c", "user.name=tests", "-c", "user.email=tests@example.com"] + list(args),
                   check=True, capture_output=True, timeout=900)


def write(root, path, text):
    os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
    with open(os.path.join(root, path), "w") as handle:
        handle.write(text)


@pytest.mark.parametrize("path, differs", [("engine/a.py", True), ("engine/new.py", True),
                                           ("pyproject.toml", True), ("tools/gate.py", True),
                                           ("pkg/other.py", False)])
def test_engine_differs_reads_the_working_tree_tracked_or_not_against_main(tmp_path, path, differs):
    root = str(tmp_path)
    git(root, "init", "-q", "-b", "main")
    assert gate.engine_differs(root)[0] is None   # no main yet: cannot be told, so the run is made
    for name in ("engine/a.py", "pyproject.toml", "tools/gate.py", "pkg/other.py"):
        write(root, name, "A = 1\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "one")
    assert gate.engine_differs(root) == (False, "the working tree does not differ from main under engine/, in "
                                                "pyproject.toml or in tools/gate.py")
    write(root, path, "A = 2\n")   # not added: the gate's checks read the working tree, and so does its trigger
    assert gate.engine_differs(root)[0] is differs


def test_the_list_of_what_was_left_is_read_and_its_ids_are_deselected_from_the_root(tmp_path):
    root = tree(tmp_path)
    left = gate.read_left(root)
    assert left[0] == ("tests/test_a.py", "not brought: a reason") and len(left) == 3
    assert gate.engine_command(root)[-4:] == ["--deselect", "engine/tests/test_b.py::test_c", "--deselect",
                                             "engine/tests/test_b.py::test_d"]
    (tmp_path / "engine" / "LEFT").write_text("not a line of it\n")
    with pytest.raises(ValueError, match="not a line of the list of what was left"):
        gate.read_left(root)


@pytest.mark.parametrize("system", ["win32", "darwin"])
def test_the_engine_s_own_run_is_made_on_linux_alone_by_the_gate_s_own_rule_and_said(tmp_path, system):
    # ADR-0007 A-8 (ADR-0006 D-3): on another system the run is not made, whatever the tree differs by, and the
    # gate says why in its own line
    result = gate.check_tests(tree(tmp_path), lambda root: OURS, True, never, differs=lambda root: (True, "differs"),
                              system=system)
    assert result.ok and "they are made on Linux alone (ADR-0006 D-3" in result.unseen and system in result.unseen
