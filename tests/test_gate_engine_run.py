"""ADR-0006 A-3: the engine's own tests are run by the gate as their own run, from engine/, where the tracked tree
differs from main under engine/; otherwise it says they were not run and why. The engine's own skips and the tests
engine/LEFT names are counted and said; this repository's own tests still refuse a skip."""

import os
import subprocess

import pytest

import gate

OURS = (0, "...\n3 passed in 0.01s\n")
SAID = []


def tree(tmp_path, engine=True):
    if engine:
        (tmp_path / "engine" / "tests").mkdir(parents=True)
    return str(tmp_path)


def never(root):
    raise AssertionError("the engine's run was made")


def test_with_no_engine_tests_in_the_tree_nothing_is_run_and_that_is_said(tmp_path):
    result = gate.check_tests(tree(tmp_path, engine=False), lambda root: OURS, True, never)
    assert result.ok and result.unseen == gate.ENGINE_RUN_NONE


def test_where_the_tree_does_not_differ_from_main_under_engine_it_is_not_run_and_why_is_said(tmp_path):
    result = gate.check_tests(tree(tmp_path), lambda root: OURS, True, never,
                              lambda root: (False, "the tree does not differ from main under engine/"))
    assert result.ok and result.detail == "3 passed in 0.01s"
    assert result.unseen == gate.ENGINE_RUN_NOT % "the tree does not differ from main under engine/"


@pytest.mark.parametrize("changed", [True, None])
def test_where_it_differs_or_cannot_be_told_it_is_run_and_its_skips_and_deselected_are_said(tmp_path, changed):
    result = gate.check_tests(tree(tmp_path), lambda root: OURS, True,
                              lambda root: (0, "..s\n10 passed, 3 skipped, 2 deselected in 1.00s\n"),
                              lambda root: (changed, "why"))
    assert result.ok and result.detail == ("3 passed in 0.01s; the engine's own run (engine/; why): 10 passed, "
                                           "3 skipped, 2 deselected in 1.00s")
    assert result.unseen == gate.ENGINE_SKIPPED % (3, 2)


def test_an_engine_run_that_fails_is_red_and_names_its_failures(tmp_path):
    result = gate.check_tests(tree(tmp_path), lambda root: OURS, True,
                              lambda root: (1, "FAILED tests/test_x.py::test_y\n1 failed, 9 passed in 1.00s\n"),
                              lambda root: (True, "why"))
    assert not result.ok and result.offences == ("engine/tests: FAILED tests/test_x.py::test_y",)
    assert result.detail.endswith("the engine's run does not pass (pytest exit 1)")


def test_our_own_skip_is_still_refused_whatever_the_engine_s_run(tmp_path):
    result = gate.check_tests(tree(tmp_path), lambda root: (0, ".s\n1 passed, 1 skipped in 0.1s\n"), True,
                              lambda root: (0, "5 passed in 1.00s\n"), lambda root: (True, "why"))
    assert not result.ok and "1 skipped" in result.detail and "a test that did not run" in result.detail


def test_the_gate_says_the_engine_s_line_before_the_lines_of_what_it_does_not_see(make_tree, green_kwargs):
    code, lines = gate.gate(make_tree({"HANDOFF.md": "# a made-up task\n", "pkg/a.py": "A = 1\n"}), **green_kwargs)
    at = lines.index(gate.ENGINE_RUN_NONE)
    assert lines[at + 1:at + 1 + len(gate.UNSEEN_LINES)] == list(gate.UNSEEN_LINES)


def git(root, *args):
    subprocess.run(["git", "-C", root, "-c", "user.name=tests", "-c", "user.email=tests@example.com"] + list(args),
                   check=True, capture_output=True)


def test_engine_differs_reads_the_index_against_main(tmp_path):
    root = str(tmp_path)
    git(root, "init", "-q", "-b", "main")
    assert gate.engine_differs(root)[0] is None   # no main yet: cannot be told, so the run is made
    os.makedirs(os.path.join(root, "engine"))
    with open(os.path.join(root, "engine", "a.py"), "w") as handle:
        handle.write("A = 1\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "one")
    assert gate.engine_differs(root) == (False, "the tree does not differ from main under engine/")
    with open(os.path.join(root, "engine", "a.py"), "w") as handle:
        handle.write("A = 2\n")
    assert gate.engine_differs(root)[0] is False   # not added: the gate reads what git tracks
    git(root, "add", "-A")
    assert gate.engine_differs(root) == (True, "the tree differs from main under engine/")


def test_the_list_of_what_was_left_is_read_and_its_tests_are_deselected(tmp_path):
    (tmp_path / "engine").mkdir()
    (tmp_path / "engine" / "LEFT").write_text("tests/test_a.py  not brought: a reason\n"
                                              "tests/test_b.py::test_c  not run: another reason\n")
    left = gate.read_left(str(tmp_path))
    assert left == [("tests/test_a.py", "not brought: a reason"), ("tests/test_b.py::test_c", "not run: another reason")]
    assert gate.engine_command(str(tmp_path))[-2:] == ["--deselect", "engine/tests/test_b.py::test_c"]
