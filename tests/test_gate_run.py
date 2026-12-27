"""The gate's output and its exit (decisions 3 and 5; Amendment A, A-5 and A-10), by running it on made-up trees."""

import os
import subprocess
import sys
import time

import pytest

import gate
import needs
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


# ADR-0001 D-4: a test of the gate says which system it speaks of - the platform the gate reads (sys.platform, read
# when it runs) set for it - with a case for Linux and a case for another system; none holds Linux's line elsewhere.
SYSTEMS = ["linux", "win32"]
TOOLS = os.path.join(ROOT, "tools")


def check_lines(lines):
    return [line for line in lines if line.startswith(("ok ", "FAIL "))]


def said_last(system):
    """The lines the gate prints after A-10's and before its verdict on `system`: the line of openssl where this
    machine has none, then the line of the tests collected on Linux alone where the system is not Linux, then the
    line of the tests collected as root alone where this run is not root's on Linux (ADR-0014 I-1)."""
    return [line for line in (gate.openssl_line(), gate.linux_alone_line(system), gate.root_alone_line(system))
            if line is not None]


def unseen_of(lines, system):
    """A-10's lines, read before the lines said last on `system`, which are held here word for word."""
    last = said_last(system)
    assert lines[len(lines) - 1 - len(last):-1] == last
    return lines[len(lines) - 1 - len(last) - len(A_10):len(lines) - 1 - len(last)]


def program(root, system):
    """tools/gate.py's main run as the program runs it, on `root`, the platform it reads set to `system` once its
    modules are imported."""
    code = ("import sys; sys.path.insert(0, %r); import gate; sys.platform = %r; sys.exit(gate.main([%r]))"
            % (TOOLS, system, root))
    return subprocess.run([sys.executable, "-c", code], capture_output=True, timeout=900)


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


@pytest.mark.parametrize("system", SYSTEMS)
def test_the_lines_before_the_verdict_say_what_is_not_seen_word_for_word_one_each(make_tree, green_kwargs,
                                                                                  monkeypatch, system):
    for root in (make_tree(CLEAN), make_tree(CLEAN, track=False)):
        with monkeypatch.context() as patch:
            patch.setattr(sys, "platform", system)
            code, lines = gate.gate(root, **green_kwargs)
        unseen = unseen_of(lines, system)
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


WAITED = ("Timeout (0:05:00)!\nThread 0x00007f0000000001 (most recent call first):\n"
          "  File \"/tmp/tree/tests/test_x.py\", line 3 in test_waits\n  File \"/tmp/py/_pytest/python.py\", line 166 "
          "in pytest_pyfunc_call\n")


def test_a_run_ended_by_a_wait_is_red_and_the_gate_prints_the_error_stream_that_names_the_test(make_tree,
                                                                                              green_kwargs):
    green_kwargs["runner"] = lambda root: (1, "..\n", "made-up noise before\n" + WAITED)   # ADR-0010 H-3
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and lines[-1] == "GATE: RED"
    assert check_lines(lines)[5].startswith("FAIL " + gate.TITLE_F + ": the tests do not pass (pytest exit 1)")
    at = lines.index("       pytest's error stream (ADR-0010 H-3), 4 lines of it:")
    assert lines[at + 1:at + 3] == ["       | Timeout (0:05:00)!",
                                    "       | Thread 0x00007f0000000001 (most recent call first):"]
    assert '       |   File "/tmp/tree/tests/test_x.py", line 3 in test_waits' in lines
    assert not any("made-up noise" in line for line in lines)   # from the wait's own line where there is one
    green_kwargs["runner"] = lambda root: (0, "...\n3 passed in 0.01s\n", "a warning on the error stream\n")
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 0 and not any("error stream" in line for line in lines)   # green: not printed


THREADS = ("Timeout (0:05:00)!\nThread 0x00007f0000000002 (most recent call first):\n"
           "  File \"/tmp/py/threading.py\", line 359 in wait\n"
           "Thread 0x00007f0000000001 (most recent call first):\n"
           "  File \"/tmp/tree/tests/test_x.py\", line 3 in test_waits\n"
           "  File \"/tmp/py/_pytest/python.py\", line 166 in pytest_pyfunc_call\n")


def test_the_thread_that_ran_the_test_is_printed_first_wherever_it_lies_in_the_dump():
    lines = gate.error_lines(THREADS)   # ADR-0011 A-8
    assert lines[1:4] == ("| Timeout (0:05:00)!", "| Thread 0x00007f0000000001 (most recent call first):",
                          '|   File "/tmp/tree/tests/test_x.py", line 3 in test_waits')
    assert lines[-2] == "| Thread 0x00007f0000000002 (most recent call first):"
    current = THREADS.replace("Thread 0x00007f0000000002", "Current thread 0x00007f0000000002")
    assert gate.error_lines(current)[2] == "| Current thread 0x00007f0000000002 (most recent call first):"


def test_the_engine_s_run_is_kept_as_ours_and_printed_where_it_is_not_green(make_tree, green_kwargs, monkeypatch):
    # ADR-0001 D-4: this test speaks of Linux, where the engine's own run is made (read red on GitHub's Windows)
    monkeypatch.setattr(sys, "platform", "linux")
    root = make_tree(dict(CLEAN, **{"engine/tests/test_e.py": "def test_e():\n    pass\n"}))
    green_kwargs["engine_runner"] = lambda root: (1, "..\n", WAITED)
    green_kwargs["differs"] = lambda root: (True, "made-up")
    code, lines = gate.gate(root, **green_kwargs)
    assert code == 1 and '       engine/tests: |   File "/tmp/tree/tests/test_x.py", line 3 in test_waits' in lines


def test_a_run_past_its_bound_is_ended_by_the_gate_said_and_red(make_tree, green_kwargs, monkeypatch):
    green_kwargs["runner"] = lambda root: (gate.RUN_ENDED, "..\n", "")
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and check_lines(lines)[5] == (
        "FAIL " + gate.TITLE_F + ": the tests' run was ended by the gate at its bound of 60 minutes: 2 tests "
        "had ended (of how many is not said); its output names no file")   # ADR-0028 B-2: where it stood
    files = dict(CLEAN, **{"tests/test_sleeps.py": (   # the real run: a test that sleeps, with no bound of its own
        "import time\n\n\ndef test_sleeps():\n    open('it-sleeps', 'w').close()\n    time.sleep(600)\n")})
    root, asked, runs = make_tree(files), [], []

    class Run(subprocess.Popen):
        """ADR-0023 T-1: the run's bound is of the test's own clock: once its test is seen to sleep, all of it
        passes."""

        def communicate(self, input=None, timeout=None):
            if timeout is None:
                return super().communicate(input)
            runs.append(self)
            ends = time.monotonic() + 120
            while not os.path.exists(os.path.join(str(root), "it-sleeps")):
                assert self.poll() is None and time.monotonic() < ends, "the test that sleeps never began"
                time.sleep(0.02)
            asked.append(timeout)
            raise subprocess.TimeoutExpired(self.args, timeout)
    monkeypatch.setattr(subprocess, "Popen", Run)
    code, out, _errors = gate.run_pytest(root)
    assert code == gate.RUN_ENDED and asked == [60 * 60]   # its bound, exactly, asked for once
    assert runs[0].poll() is not None   # and ended there by the gate, not by the test's own end
    os.remove(os.path.join(str(root), "it-sleeps"))   # ADR-0028 B-1: a run told a part is given forty
    code, out, _errors = gate.run_pytest(root, ["tests/test_sleeps.py"], gate.PART_MINUTES)
    assert code == gate.RUN_ENDED and asked == [60 * 60, 40 * 60] and runs[1].poll() is not None


HOW_FAR = """============================= test session starts ==============================
platform made-up -- Python 3.12.0, pytest-9.2.0, pluggy-1.6.0
rootdir: made-up
configfile: pyproject.toml
collected %s

tests%stest_a.py ..s.x.F.                                          [ 40%%]
...                                                                      [ 60%%]
tests%stest_b.py %s"""


@pytest.mark.parametrize("collected, sep, last, ended", [
    ("20 items", "/", ".", 12), ("20 items", "\\", "", 11),
    ("24 items / 4 deselected / 20 selected", "/", "..", 13)],
    ids=["a test stands", "the first test of a file, on Windows", "some deselected"])
def test_a_run_the_gate_ended_says_how_many_tests_had_ended_of_how_many_and_the_last_file_named(
        make_tree, green_kwargs, collected, sep, last, ended):
    """ADR-0028 B-2: read from pytest's own lines of how far it is, one begun for each file."""
    out = HOW_FAR % (collected, sep, sep, last)
    said = "%d tests had ended, of 20 collected; the last file its output names is tests/test_b.py" % ended
    assert gate.stood(out) == said
    green_kwargs["runner"] = lambda root: (gate.RUN_ENDED, out, "")
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and check_lines(lines)[5] == (
        "FAIL %s: the tests' run was ended by the gate at its bound of 60 minutes: %s" % (gate.TITLE_F, said))


def test_where_a_run_stood_is_read_from_its_marks_alone_and_a_run_that_said_nothing_is_said_so():
    out = HOW_FAR % ("12 items", "/", "/", ".\n\n=================== FAILURES ============\nF\n.\n")
    assert gate.stood(out).startswith("12 tests had ended, of 12 collected; ")   # the report's lines: no marks
    assert gate.stood("") == "0 tests had ended (of how many is not said); its output names no file"
    assert gate.stood("collecting ... \ncollected 1 item\n") == (
        "0 tests had ended, of 1 collected; its output names no file")


def test_the_gate_reads_where_a_real_run_stood_when_it_was_ended(make_tree):
    """ADR-0028 B-2, by pytest's own output: what it had written when it was ended reaches the gate, the name of
    the file it stands in among it."""
    root = make_tree(dict(CLEAN, **{
        "tests/test_a.py": "import pytest\n\n\n"
                           "@pytest.mark.parametrize('n', range(100))\ndef test_a(n):\n    pass\n",
        "tests/test_b.py": "import time\n\n\ndef test_first():\n    pass\n\n\n"
                           "def test_stands():\n    time.sleep(600)\n"}))
    for minutes in (0.1, 0.5, 2):   # a machine too slow to come so far in it: asked again of a longer one
        code, out, _errors = gate.run_pytest(root, minutes=minutes)
        assert code == gate.RUN_ENDED
        if "test_b.py ." in out:
            break
    assert gate.stood(out) == "101 tests had ended, of 102 collected; the last file its output names is " \
                              "tests/test_b.py", out


def test_the_tests_databases_address_is_never_printed(make_tree, green_kwargs, monkeypatch):
    address = "postgresql+psycopg://" + "someone@db.example:5432/made-up"   # made up, built from parts
    monkeypatch.setenv(gate.DATABASES, address)
    green_kwargs["runner"] = lambda root: (1, "FAILED tests/test_x.py::test_y[%s]\n1 failed in 0.1s\n" % address,
                                           "connecting to %s refused\n" % address)
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and not [line for line in lines if address in line]
    assert any(gate.DATABASES_WORD in line for line in lines)


def test_the_tests_databases_host_and_name_standing_alone_are_never_printed(make_tree, green_kwargs, monkeypatch):
    """ADR-0011 C-6: a driver's words name the host, or the database's name, on their own."""
    address = "postgresql+psycopg://" + "someone@db-host.example:5432/made-up-name"   # made up, built from parts
    monkeypatch.setenv(gate.DATABASES, address)
    said = ('connection to server at "db-host.example" (192.0.2.10), port 5432 failed\n'
            'FATAL:  database "made-up-name" does not exist\nat db-host.example:5432\n')
    green_kwargs["runner"] = lambda root: (1, "FAILED tests/test_x.py::test_y - %s1 failed in 0.1s\n" % said, said)
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and not [line for line in lines if "db-host" in line or "made-up-name" in line]
    assert gate.database_parts("not a url") == set() and gate.database_parts(address) == {
        "db-host.example", "db-host.example:5432", "made-up-name"}


def test_the_error_stream_printed_is_bounded_and_ascii():
    lines = gate.error_lines("".join("line %d \u00e9 %s\n" % (n, "x" * 400) for n in range(500)))
    assert len(lines) == 1 + gate.ERRORS_LINES and lines[1].startswith("| line 380 ? xxx")
    assert all(len(line) <= 2 + gate.ERRORS_WIDTH and line.isascii() for line in lines)
    assert gate.error_lines("") == () and gate.error_lines(None) == ()


def test_a_test_that_waits_past_its_bound_ends_the_run_and_the_gate_names_it(make_tree, green_kwargs):
    files = dict(CLEAN)
    files["tests/test_waits.py"] = ("import time\n\n\ndef test_one_that_passes():\n    assert True\n\n\n"
                                    "def test_one_that_waits_with_no_end():\n    time.sleep(600)\n")
    green_kwargs["runner"] = gate.run_pytest   # the real run, as the gate makes it, of pytest's own settings
    for bound in (1, 5, 30):   # S-1: a machine that stood still past the bound inside the test that passes would end
        files["pyproject.toml"] = (   # the run there: asked again of a longer one, and only then
            "[tool.pytest.ini_options]\ntestpaths = [\"tests\"]\nfaulthandler_timeout = %d\n"
            "faulthandler_exit_on_timeout = true\n" % bound)
        root, begun = make_tree(files), time.monotonic()
        code, lines = gate.gate(root, **green_kwargs)
        assert time.monotonic() - begun < 600   # ended by its bound, not by the test's own end
        if not any("in test_one_that_passes" in line for line in lines):
            break
    assert code == 1 and lines[-1] == "GATE: RED"
    assert any("in test_one_that_waits_with_no_end" in line and line.startswith("       | ") for line in lines)
    assert any(line.startswith("       | Timeout (0:00:%02d)!" % bound) for line in lines)


def test_this_repository_s_own_settings_end_a_run_whose_test_waits_past_its_bound():
    import tomllib
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as handle:
        settings = tomllib.load(handle)["tool"]["pytest"]["ini_options"]
    assert settings["faulthandler_timeout"] == 300 and settings["faulthandler_exit_on_timeout"] is True


def test_a_skipped_run_is_red(make_tree, green_kwargs):
    green_kwargs["runner"] = lambda root: (0, "..s\n2 passed, 1 skipped in 0.1s\n")
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and lines[-1] == "GATE: RED"
    assert check_lines(lines)[5].startswith("FAIL " + gate.TITLE_F + ": not every test passed - 1 skipped")
    assert "       1 skipped, and 0 named with a reason (ADR-0028 A-1)" in lines   # no reason of it is known


def test_the_skips_taken_are_said_by_reason_in_a_line_of_the_gate_s_own_and_none_is_said_as_none(
        make_tree, green_kwargs, monkeypatch):
    """ADR-0028 A-1: the line stands before what the gate does not see; with no skip it says none."""
    reason = needs.NO_ZONES
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 0 and lines[7] == (
        "this repository's own tests skipped for what this machine lacks (ADR-0028 A-1): none")
    green_kwargs["runner"] = lambda root: (0, "..s\nSKIPPED [1] tests/test_a.py:4: %s\n2 passed, 1 skipped in "
                                              "0.1s\n" % reason)
    monkeypatch.setattr(gate, "SKIPS", ((reason, lambda: False),))
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 0 and lines[-1] == "GATE: GREEN" and lines[7] == gate.SKIPPED_TAKEN % (1, "1 - " + reason)
    monkeypatch.setattr(gate, "SKIPS", ((reason, lambda: True),))   # held here, whatever the test says
    code, lines = gate.gate(make_tree(CLEAN), **green_kwargs)
    assert code == 1 and lines[-1] == "GATE: RED"
    assert not [line for line in lines if "for what this machine" in line]


SKIPS_OF_A_TREE = """import zoneinfo
import pytest


@pytest.mark.skipif(not zoneinfo.available_timezones(), reason=%r)
@pytest.mark.parametrize("n", [1, 2])
def test_of_a_zone(n):
    assert zoneinfo.available_timezones()


def test_one():
    assert True
"""


def test_the_program_reads_the_skips_of_a_real_run_and_a_machine_that_holds_zones_hides_none(make_tree):
    """ADR-0028 A-1, by the program itself and pytest's own words: a run told by its environment that there are
    no zones skips its tests of them; the gate's own look, not that word, decides - red where this machine holds
    zones, taken and counted where it holds none."""
    root = green_tree(make_tree, {"tests/test_zones.py": SKIPS_OF_A_TREE % needs.NO_ZONES})
    done = subprocess.run([sys.executable, os.path.join(TOOLS, "gate.py"), root], capture_output=True,
                          timeout=900, env=dict(os.environ, PYTHONTZPATH=""))
    out = done.stdout.decode("ascii").splitlines()
    assert " 2 passed, 2 skipped in " in check_lines(out)[5], out
    if needs.ZONES:
        assert done.returncode == 1 and out[-1] == "GATE: RED"
        (line,) = [line for line in out if "SKIPPED [2] " in line]
        assert line.endswith(": %s - the gate's own look finds that this machine holds it (ADR-0028 A-1)"
                             % needs.NO_ZONES)
    else:
        assert done.returncode == 0 and gate.SKIPPED_TAKEN % (2, "2 - " + needs.NO_ZONES) in out


class _RaisingReader:
    def version(self):
        raise RuntimeError("a reader that breaks")


def _raising_runner(root):
    raise OSError("a runner that breaks")


@pytest.mark.parametrize("system", SYSTEMS)
def test_a_check_that_raises_is_that_check_failed_and_every_other_line_is_printed(make_tree, green_kwargs,
                                                                                  monkeypatch, system):
    green_kwargs.update(reader=_RaisingReader(), runner=_raising_runner)
    root = make_tree(CLEAN)
    with monkeypatch.context() as patch:
        patch.setattr(sys, "platform", system)
        code, lines = gate.gate(root, **green_kwargs)
    assert code == 1 and lines[-1] == "GATE: RED"
    checks = check_lines(lines)
    assert len(checks) == 7
    assert checks[4] == "FAIL " + gate.TITLE_E + ": the check raised RuntimeError: a reader that breaks"
    assert checks[5] == "FAIL " + gate.TITLE_F + ": the check raised OSError: a runner that breaks"
    for line in checks[:4] + checks[6:]:
        assert line.startswith("ok   "), line
    assert unseen_of(lines, system) == list(gate.UNSEEN_LINES)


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
def green_tree(make_tree, others=()):
    files = dict(CLEAN, **dict(others))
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
                          capture_output=True, timeout=900)
    out = done.stdout.decode("ascii").splitlines()
    assert done.returncode == 0, out
    assert out[-1] == "GATE: GREEN"
    assert [line[:5] for line in check_lines(out)] == ["ok   "] * 7


def slowest_line(out):
    """The gate's line of the slowest tests: one, after the skips' and before what the gate does not see."""
    (at,) = [n for n, line in enumerate(out) if line.startswith(gate.SLOWEST_SAID)]
    assert "skipped for what this machine lacks" in out[at - 1] and out[at + 1].startswith("not seen: ")
    return out[at][len(gate.SLOWEST_SAID):]


@pytest.mark.parametrize("end, code", [("True", 0), ("False", 1)], ids=["green", "red"])
def test_the_program_says_the_slowest_tests_of_a_real_run_in_a_line_of_its_own_green_or_red(
        make_tree, end, code):
    """ADR-0028 G-1, ADR-0029 I-5: by the program itself and pytest's own words, whose last line, count and
    skips are read as before."""
    slow = "import time\n\n\ndef test_slow():\n    time.sleep(0.2)\n    assert %s\n" % end
    root = green_tree(make_tree, {"tests/test_slow.py": slow})
    done = subprocess.run([sys.executable, os.path.join(TOOLS, "gate.py"), root], capture_output=True,
                          timeout=900)
    out = done.stdout.decode("ascii").splitlines()
    assert done.returncode == code and out[-1] == ("GATE: RED" if code else "GATE: GREEN"), out
    assert ("1 failed, 1 passed in " if code else ": 2 passed in ") in check_lines(out)[5]
    assert gate.SKIPPED_NONE in out
    named = slowest_line(out).split("; ")
    assert len(named) <= gate.SLOWEST == 20
    seconds, when, test = named[0].split(" ")
    assert float(seconds[:-1]) >= 0.2 and (when, test) == ("call", "tests/test_slow.py::test_slow")


def test_a_run_that_named_no_slow_test_or_was_ended_is_said_so_in_the_same_line(make_tree, green_kwargs):
    for runner in (green_kwargs["runner"], lambda root: (gate.RUN_ENDED, "..\n", "")):
        _code, lines = gate.gate(make_tree(CLEAN), **dict(green_kwargs, runner=runner))
        assert gate.SLOWEST_SAID + "pytest named none" in lines


PARTED = {"tests/test_%s.py" % name: "def test_it():\n    assert True\n" for name in "abcde"}


def test_a_part_told_to_the_program_runs_its_share_of_the_files_alone_and_check_f_says_which(make_tree):
    """ADR-0028 B-1, by the program itself: each part's run is of its own files, said in check (f)'s line -
    which part of how many, how many files; one part red leaves the others as they are; the parts are the
    whole."""
    files = dict(PARTED, **{"tests/test_c.py": "def test_c():\n    assert False\n"})   # and test_one.py: six
    root, ran = green_tree(make_tree, files), 0
    names = sorted(files) + ["tests/test_one.py"]
    assert gate.test_files(root) == names
    for k in (1, 2, 3, 4):
        mine = names[k - 1::4]
        done = subprocess.run([sys.executable, os.path.join(TOOLS, "gate.py"), root, "--part", "%d/4" % k],
                              capture_output=True, timeout=900)
        out = done.stdout.decode("ascii").splitlines()
        red = "tests/test_c.py" in mine
        said = ": part %d of 4, %d of the 6 test files collected on this system (ADR-0028 B-1): " % (
            k, len(mine))
        assert done.returncode == int(red) and said in check_lines(out)[5], out
        assert check_lines(out)[5].startswith("FAIL " if red else "ok   ")
        assert out[-1] == ("GATE: RED" if red else "GATE: GREEN")
        assert ("1 failed" if red else "%d passed" % len(mine)) in check_lines(out)[5]
        ran += len(mine)
    assert ran == len(names)


def test_a_part_is_given_its_own_files_and_its_own_bound_and_one_of_no_file_is_red_and_runs_nothing(
        make_tree, green_kwargs):
    root, asked = green_tree(make_tree, PARTED), []

    def runner(root_, files, minutes):
        asked.append((files, minutes))
        return gate.RUN_ENDED, "..\n", ""
    green_kwargs["runner"] = runner
    code, lines = gate.gate(root, part=(2, 4), **green_kwargs)
    assert code == 1 and asked == [(["tests/test_b.py", "tests/test_one.py"], 40)]
    assert check_lines(lines)[5] == (
        "FAIL %s: part 2 of 4, 2 of the 6 test files collected on this system (ADR-0028 B-1): the tests' run "
        "was ended by the gate at its bound of 40 minutes: 2 tests had ended (of how many is not said); its "
        "output names no file" % gate.TITLE_F)
    code, lines = gate.gate(root, part=(7, 9), **green_kwargs)
    assert code == 1 and len(asked) == 1   # pytest given no file would run every one: it is not run
    assert check_lines(lines)[5].endswith("part 7 of 9, 0 of the 6 test files collected on this system "
                                          "(ADR-0028 B-1): no test file is of this part")


@pytest.mark.parametrize("told", [["0/4"], ["5/4"], ["1"], ["1/0"], ["a/b"], ["1/4 "], ["01/4"], ["1/100"], []])
def test_a_part_that_is_none_is_red_in_words_and_nothing_is_run(monkeypatch, capsys, told):
    monkeypatch.setattr(gate, "gate", lambda *a, **k: pytest.fail("a check was run"))
    assert gate.main(["made-up", "--part"] + told) == 1
    assert capsys.readouterr().out == (
        "FAIL the part told is not one (--part K/N: the K-th of N parts, K from 1 to N, N at most 99)\n"
        "GATE: RED\n")


@pytest.mark.parametrize("argv, root, part", [
    (["there"], "there", None), (["there", "--part", "3/4"], "there", (3, 4)),
    (["--part", "4/4", "there"], "there", (4, 4)), (["--part", "1/1"], ROOT, (1, 1)), ([], ROOT, None)])
def test_the_program_takes_its_root_and_its_part_in_either_order_and_neither_is_this_whole_tree(
        monkeypatch, argv, root, part):
    asked = []
    monkeypatch.setattr(gate, "gate", lambda root_, part=None: asked.append((root_, part)) or (0, []))
    assert gate.main(argv) == 0 and asked == [(root, part)]


def test_gate_sh_runs_the_program_with_the_python_it_is_given(make_tree):
    env = dict(os.environ, PYTHON=sys.executable.replace("\\", "/"))
    done = subprocess.run(["sh", "tools/gate.sh", green_tree(make_tree)], cwd=ROOT, capture_output=True, env=env, timeout=900)
    out = done.stdout.decode("ascii").splitlines()
    assert done.returncode == 0, (out, done.stderr)
    assert out[-1] == "GATE: GREEN"


@pytest.mark.parametrize("system", SYSTEMS)
def test_the_program_exits_one_and_ends_red_on_a_folder_that_is_not_a_checkout(make_tree, system):
    root = make_tree({}, track=False)
    done = program(root, system)
    out = done.stdout.decode("ascii").splitlines()
    assert done.returncode == 1, (out, done.stderr)
    assert out[-1] == "GATE: RED"
    assert unseen_of(out, system) == list(gate.UNSEEN_LINES)
    assert len(check_lines(out)) == 7


def test_the_program_s_own_file_exits_one_and_ends_red_on_a_folder_that_is_not_a_checkout_on_this_system(
        make_tree):
    # ADR-0001 E-5 (finding 8): a red result read by running tools/gate.py itself, its __main__ and its exit, on the
    # real system; the lines said last are this system's own
    root = make_tree({}, track=False)
    done = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "gate.py"), root], capture_output=True, timeout=900)
    out = done.stdout.decode("ascii").splitlines()
    assert done.returncode == 1, (out, done.stderr)
    assert out[-1] == "GATE: RED"
    assert unseen_of(out, sys.platform) == list(gate.UNSEEN_LINES)
    assert len(check_lines(out)) == 7 and all(line.startswith("FAIL ") for line in check_lines(out)[:4])


def test_the_line_of_openssl_word_for_word_where_there_is_none_and_none_where_there_is_one(tmp_path):
    # ADR-0001 E-5 (finding 9): its words held on every system, not by the function that makes them
    missing = str(tmp_path / "no-openssl")
    assert gate.openssl_line(missing) == (
        "not seen: a certificate made by install-server.sh --self-signed, and the agent's check of it - this system "
        "has no %s, and those tests read the install's refusal in words alone (ADR-0005 C-8)" % missing)
    there = tmp_path / "openssl"
    there.write_text("#!/bin/sh\nexit 0\n")
    os.chmod(str(there), 0o755)
    assert gate.openssl_line(str(there)) is None
    assert gate.OPENSSL == "/usr/bin/openssl"


@pytest.mark.parametrize("system, euid, said", [("linux", 0, False), ("linux", 1001, True), ("win32", 0, True),
                                                ("win32", 1, True), ("darwin", 0, True)])
def test_the_line_of_root_alone_names_each_file_of_its_list_and_is_none_for_root_on_linux_alone(system, euid, said):
    # ADR-0014 I-1: a test that needs root is not collected elsewhere, never skipped, and the gate says so
    line = gate.root_alone_line(system, euid)
    assert gate.ROOT_ALONE == ("tests/test_whole_watch.py", "tests/test_notice_root.py")
    if not said:
        assert line is None
        return
    assert line == ("not seen: the tests that need root on Linux (tests/test_whole_watch.py, "
                    "tests/test_notice_root.py) - collected as root on Linux alone (ADR-0014 I-1, ADR-0015 decision "
                    "9), not run by this run's user on %s; the workflow runs each as root on GitHub's Linux in a "
                    "step of its own" % system)
    assert not set(gate.ROOT_ALONE) & set(gate.LINUX_ALONE)


@pytest.mark.parametrize("system", SYSTEMS + ["darwin"])
def test_the_line_of_linux_alone_names_each_file_of_its_list_and_the_system_and_none_on_linux(system):
    # ADR-0005 A-9, ADR-0001 D-6: the tests collected on Linux alone, each a file of this tree, said elsewhere
    line = gate.linux_alone_line(system)
    for path in gate.LINUX_ALONE:
        assert os.path.isfile(os.path.join(ROOT, *path.split("/"))), path
    if system == "linux":
        assert line is None
        return
    assert line == ("not seen: the tests that need a POSIX shell and its signals, or a socket of a path (the "
                    "service's road to the person), the server's tests of a fact of POSIX (a file's mode, the "
                    "lock of the console's judging folder and that folder's mode; of the key folder and the "
                    "customers' stores, a mode judged, a file removed while it is held open and its lock, a "
                    "path under a file, a link's own text - fifteen tests, moved whole but for one, of "
                    "which one case of two is, so that what else each holds is not seen either: each "
                    "customer's own store and own key, a key missing or another, an export whole and with "
                    "nothing of another customer, a store made already read through a link, an init and an "
                    "adding whose place another run took) and the agent's judging of its files by their "
                    "POSIX owner and modes "
                    "(tests/test_service.py, tests/test_install_linux.py, "
                    "tests/test_bundle.py, tests/test_server_posix.py, tests/test_stores_posix.py, "
                    "tests/test_agent_posix.py, tests/test_installation.py) - collected on "
                    "Linux alone (ADR-0005 A-9, ADR-0001 D-6, ADR-0028 C-2, D-4, E-1), not run on %s" % system)
