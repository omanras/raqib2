"""E4: the gate's output and its exit (decisions 3 and 5), by running it on made-up trees."""

import os
import subprocess
import sys

import gate
from conftest import CLEAN, ROOT

TITLES = [gate.TITLE_A, gate.TITLE_B, gate.TITLE_C, gate.TITLE_D, gate.TITLE_E, gate.TITLE_F, gate.TITLE_G]
BAD_IPV4 = ".".join(["10", "1", "2", "3"])


def check_lines(lines):
    return [line for line in lines if line.startswith(("ok ", "FAIL "))]


def test_a_clean_tree_is_green_with_one_ok_line_per_check_in_order(make_tree, green_kwargs):
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 0
    assert lines[-1] == "GATE: GREEN"
    checks = check_lines(lines)
    assert len(checks) == 7
    for line, title in zip(checks, TITLES):
        assert line.startswith("ok   " + title + ": "), line
    assert "(e) the engine: THE PINNED ENGINE: " in checks[4]
    assert checks[5].endswith(": 3 passed in 0.01s")


def test_the_last_lines_before_the_verdict_say_what_the_gate_cannot_see(make_tree, green_kwargs):
    for root in (make_tree(CLEAN), make_tree(CLEAN, track=False)):
        code, lines = gate.gate(root, **green_kwargs)
        assert lines[-3:-1] == [gate.NOT_SEEN_BY_C, gate.ENGINE_NOT_CHECKED]
        assert "plain prose" in lines[-3] and "not compared with its commit" in lines[-2]


def test_an_offence_is_red_with_its_file_and_line(make_tree, green_kwargs):
    files = dict(CLEAN)
    files["pkg/conf.txt"] = "first\nserver = " + BAD_IPV4 + "\n"
    code, lines = gate.gate(make_tree(files), **green_kwargs)
    assert code == 1 and lines[-1] == "GATE: RED"
    assert lines.index("FAIL " + gate.TITLE_C + ": 1 offence(s) in 5 files read") + 1 == \
        lines.index("       pkg/conf.txt:2: an IPv4 address outside the documentation ranges: '%s'" % BAD_IPV4)


def test_an_engine_not_known_is_red(make_tree, green_kwargs, standin):
    green_kwargs["reader"] = standin(version=None)
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and lines[-1] == "GATE: RED"
    assert "FAIL (e) the engine: NOT KNOWN: no engine is installed (a stand-in)" in lines


def test_not_the_pinned_engine_is_red(make_tree, green_kwargs, standin):
    green_kwargs["reader"] = standin(version="0.16.0")
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and any(line.startswith("FAIL (e) the engine: NOT THE PINNED ENGINE: ") for line in lines)


def test_failing_tests_are_red(make_tree, green_kwargs):
    green_kwargs["runner"] = lambda root: (1, "FAILED tests/test_x.py::test_y\n1 failed in 0.1s\n")
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and "       FAILED tests/test_x.py::test_y" in lines


def test_a_tree_that_is_not_a_git_checkout_is_red_and_every_check_says_so(make_tree, green_kwargs):
    code, lines = gate.gate(make_tree(CLEAN, track=False), **green_kwargs)
    assert code == 1 and lines[-1] == "GATE: RED"
    checks = check_lines(lines)
    for line, title in zip(checks[:4], TITLES[:4]):
        assert line == "FAIL " + title + ": cannot run: the tracked tree is not known (see (g))"
    assert checks[6] == "FAIL " + gate.TITLE_G + ": the root given is not a git checkout"


def test_a_pin_that_cannot_be_read_from_the_tree_is_red(make_tree, green_kwargs):
    del green_kwargs["pin"]
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1
    assert "FAIL (e) the engine: the pin cannot be read from raqib2/engine.py (FileNotFoundError)" in lines


def test_the_pin_is_read_from_the_tree_given(make_tree, green_kwargs):
    del green_kwargs["pin"]
    files = dict(CLEAN)
    with open(os.path.join(ROOT, "raqib2", "engine.py"), encoding="ascii") as handle:
        files["raqib2/engine.py"] = handle.read()
    code, lines = gate.gate(make_tree(files), **green_kwargs)
    assert code == 0 and lines[-1] == "GATE: GREEN"


def test_the_program_exits_one_and_ends_red_on_a_folder_that_is_not_a_checkout(make_tree):
    root = make_tree({}, track=False)
    done = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gate.py"), root], capture_output=True)
    out = done.stdout.decode("ascii").splitlines()
    assert done.returncode == 1
    assert out[-1] == "GATE: RED"
    assert out[-3:-1] == [gate.NOT_SEEN_BY_C, gate.ENGINE_NOT_CHECKED]
    assert "FAIL " + gate.TITLE_G + ": the root given is not a git checkout" in out
    assert len(check_lines(out)) == 7
