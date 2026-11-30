"""The gate's output and its exit (decisions 3 and 5; Amendment A, A-5 and A-10), by running it on made-up trees."""

import os
import subprocess
import sys

import gate
from conftest import CLEAN, ROOT, track_link

TITLES = [gate.TITLE_A, gate.TITLE_B, gate.TITLE_C, gate.TITLE_D, gate.TITLE_E, gate.TITLE_F, gate.TITLE_G]
BAD_IPV4 = ".".join(["10", "1", "2", "3"])

# A-10, word for word: what the gate does not see, each on a line of its own.
A_10 = [
    "a name in plain prose",
    "a name built from parts when a program runs",
    "a user and a host written with no dot, a share's path, an account's name inside a public site's URL",
    "an IPv4 address not written as four numbers, and an IPv6 address of short groups around one double colon",
    "a file not yet added (the gate reads what git tracks: it is run after `git add`)",
    "the engine's files against its base",
]


def check_lines(lines):
    return [line for line in lines if line.startswith(("ok ", "FAIL "))]


def engine_file():
    with open(os.path.join(ROOT, "raqib2", "engine.py"), encoding="ascii") as handle:
        return handle.read()


def test_a_clean_tree_is_green_with_one_ok_line_per_check_in_order(make_tree, green_kwargs):
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 0
    assert lines[-1] == "GATE: GREEN"
    checks = check_lines(lines)
    assert len(checks) == 7
    for line, title in zip(checks, TITLES):
        assert line.startswith("ok   " + title + ": "), line
    assert "(e) the engine: THE TREE'S ENGINE: " in checks[4]
    assert checks[5].endswith(": 3 passed in 0.01s")


def test_the_lines_before_the_verdict_say_what_is_not_seen_word_for_word_one_each(make_tree, green_kwargs):
    for root in (make_tree(CLEAN), make_tree(CLEAN, track=False)):
        code, lines = gate.gate(root, **green_kwargs)
        unseen = lines[-1 - len(A_10):-1]
        assert unseen == list(gate.UNSEEN_LINES)
        for line, words in zip(unseen, A_10):
            assert line.startswith("not seen: " + words), line
        assert unseen[-1].endswith("the engine's files against BASE.sha256 by a test of the tests' run")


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
    assert "FAIL (e) the engine: NOT KNOWN: the tree holds no engine at engine/raqib/ (a stand-in)" in lines


def test_not_the_tree_s_engine_is_red(make_tree, green_kwargs, standin):
    green_kwargs["reader"] = standin(version="0.16.0")
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and any(line.startswith("FAIL (e) the engine: NOT THE TREE'S ENGINE: ") for line in lines)


def test_failing_tests_are_red(make_tree, green_kwargs):
    green_kwargs["runner"] = lambda root: (1, "FAILED tests/test_x.py::test_y\n1 failed in 0.1s\n")
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and "       FAILED tests/test_x.py::test_y" in lines


def test_a_skipped_run_is_red(make_tree, green_kwargs):
    green_kwargs["runner"] = lambda root: (0, "..s\n2 passed, 1 skipped in 0.1s\n")
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and lines[-1] == "GATE: RED"
    assert check_lines(lines)[5].startswith("FAIL " + gate.TITLE_F + ": not every test passed - 1 skipped")


class _RaisingReader:
    def version(self):
        raise RuntimeError("a reader that breaks")


def _raising_runner(root):
    raise OSError("a runner that breaks")


def test_a_check_that_raises_is_that_check_failed_and_every_other_line_is_printed(make_tree, green_kwargs):
    green_kwargs.update(reader=_RaisingReader(), runner=_raising_runner)
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and lines[-1] == "GATE: RED"
    checks = check_lines(lines)
    assert len(checks) == 7
    assert checks[4] == "FAIL " + gate.TITLE_E + ": the check raised RuntimeError: a reader that breaks"
    assert checks[5] == "FAIL " + gate.TITLE_F + ": the check raised OSError: a runner that breaks"
    for line in checks[:4] + checks[6:]:
        assert line.startswith("ok   "), line
    assert lines[-1 - len(A_10):-1] == list(gate.UNSEEN_LINES)


def test_a_content_check_that_raises_is_that_check_failed(make_tree, green_kwargs, monkeypatch):
    def breaks(line):
        raise ValueError("a rule that breaks")
    monkeypatch.setattr(gate, "name_offences", breaks)
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1
    assert "FAIL " + gate.TITLE_C + ": the check raised ValueError: a rule that breaks" in lines
    assert len(check_lines(lines)) == 7


def test_a_tree_with_a_symbolic_link_is_red_and_the_other_checks_still_run(make_tree, green_kwargs):
    root = make_tree(CLEAN)
    track_link(root, "pkg/link", "mod.py")
    code, lines = gate.gate(root, **green_kwargs)
    checks = check_lines(lines)
    assert code == 1 and checks[6].startswith("FAIL " + gate.TITLE_G)
    for line in checks[:6]:
        assert line.startswith("ok   "), line


def test_a_tree_that_is_not_a_git_checkout_is_red_and_every_check_says_so(make_tree, green_kwargs):
    code, lines = gate.gate(make_tree(CLEAN, track=False), **green_kwargs)
    assert code == 1 and lines[-1] == "GATE: RED"
    checks = check_lines(lines)
    for line, title in zip(checks[:4], TITLES[:4]):
        assert line == "FAIL " + title + ": cannot run: the tracked tree is not known (see (g))"
    assert checks[6].startswith("FAIL " + gate.TITLE_G + ": the root given is not a git checkout git will read: ")


def test_a_pin_that_cannot_be_read_from_the_tree_is_red(make_tree, green_kwargs):
    del green_kwargs["words"]
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1
    assert "FAIL (e) the engine: the engine's words cannot be read from raqib2/engine.py (FileNotFoundError)" in lines


def test_the_pin_is_read_from_the_tree_given(make_tree, green_kwargs):
    del green_kwargs["words"]
    files = dict(CLEAN)
    files["raqib2/engine.py"] = engine_file()
    code, lines = gate.gate(make_tree(files), **green_kwargs)
    assert code == 0 and lines[-1] == "GATE: GREEN"


# --- the program itself, and gate.sh -----------------------------------------------------------------------------
def green_tree(make_tree):
    files = dict(CLEAN)
    files["raqib2/engine.py"] = engine_file()
    with open(os.path.join(ROOT, "engine", "raqib", "__init__.py"), encoding="ascii") as handle:
        files["engine/raqib/__init__.py"] = handle.read()   # the tree's engine says its version; no engine/tests/
    for name in ("ALLOWED", "BASE.sha256"):   # B-2: a tree that holds engine/ holds the lists the gate fixes
        with open(os.path.join(ROOT, "engine", name), encoding="ascii") as handle:
            files["engine/" + name] = handle.read()
    files["tests/test_one.py"] = "def test_one():\n    assert True\n"
    return make_tree(files)


def test_the_program_ends_green_and_exits_zero_on_a_clean_tree(make_tree):
    done = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gate.py"), green_tree(make_tree)],
                          capture_output=True)
    out = done.stdout.decode("ascii").splitlines()
    assert done.returncode == 0, out
    assert out[-1] == "GATE: GREEN"
    assert [line[:5] for line in check_lines(out)] == ["ok   "] * 7


def test_gate_sh_runs_the_program_with_the_python_it_is_given(make_tree):
    env = dict(os.environ, PYTHON=sys.executable.replace("\\", "/"))
    done = subprocess.run(["sh", "tools/gate.sh", green_tree(make_tree)], cwd=ROOT, capture_output=True, env=env)
    out = done.stdout.decode("ascii").splitlines()
    assert done.returncode == 0, (out, done.stderr)
    assert out[-1] == "GATE: GREEN"


def test_the_program_exits_one_and_ends_red_on_a_folder_that_is_not_a_checkout(make_tree):
    root = make_tree({}, track=False)
    done = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gate.py"), root], capture_output=True)
    out = done.stdout.decode("ascii").splitlines()
    assert done.returncode == 1
    assert out[-1] == "GATE: RED"
    assert out[-1 - len(A_10):-1] == list(gate.UNSEEN_LINES)
    assert len(check_lines(out)) == 7
