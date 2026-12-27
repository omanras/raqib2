"""The workflow of decision 6, A-11 and Amendment D (D-2, D-3), read by its lines (the standard library has no YAML reader), and
pyproject.toml's `test` extra; the install line reads the `server` extra too (ADR-0002, decision 7)."""

import hashlib
import importlib.metadata
import json
import os
import re
import tomllib

import pytest

from raqib2 import engine

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, ".github", "workflows", "gate.yml")
SYSTEMS = ["linux", "windows"]   # D-2: no macOS job; it returns with macOS

with open(PATH, encoding="ascii") as _handle:
    TEXT = _handle.read()
LINES = TEXT.splitlines()
CODE = [line for line in LINES if line.strip() and not line.lstrip().startswith("#")]


def jobs():
    """Each job's name and its lines: a job starts at a two-space key under `jobs:`."""
    start = LINES.index("jobs:")
    found, name = {}, None
    for line in LINES[start + 1:]:
        match = re.fullmatch(r"  ([a-z0-9_-]+):", line)
        if match:
            name = match.group(1)
            found[name] = []
        elif name and line.strip():
            found[name].append(line.strip())
    return found


def block(key):
    """The lines under a top-level key, up to the next one."""
    start = CODE.index(key + ":")
    lines = []
    for line in CODE[start + 1:]:
        if not line.startswith(" "):
            break
        lines.append(line)
    return lines


def test_no_commit_and_no_engine_url_is_typed_in_the_workflow():
    assert not re.search(r"[0-9a-fA-F]{40}", TEXT)
    assert engine.COMMIT not in TEXT
    assert engine.REPOSITORY not in TEXT
    assert "omanras" not in TEXT and "git+" not in TEXT and "raqib @" not in TEXT


def test_it_runs_at_a_push_to_main_and_when_asked_by_hand_and_at_no_other_push():
    # D-3: a branch is read before its merge by a run asked by hand; not at every push, for the minutes
    assert block("on") == ["  push:", '    branches: ["main"]', "  workflow_dispatch:"]
    assert "tags" not in TEXT and "pull_request" not in TEXT and "schedule" not in TEXT


def test_permissions_are_contents_read_and_no_secret_is_used():
    assert block("permissions") == ["  contents: read"]
    assert "secrets" not in TEXT and not re.search(r":\s*write\b", TEXT)


def test_a_run_is_one_of_a_group_named_by_its_event_and_its_ref():
    assert block("concurrency") == [
        "  group: gate-${{ github.event_name }}-${{ github.ref }}-${{ (github.event_name == 'push' && github.ref != "
        "'refs/heads/main') && 'push' || github.run_id }}",
        "  cancel-in-progress: ${{ github.event_name == 'push' && github.ref != 'refs/heads/main' }}",
    ]


def test_one_job_per_system_linux_and_windows_and_none_for_macos():
    assert sorted(jobs()) == sorted(SYSTEMS)
    assert "runs-on: ubuntu-latest" in jobs()["linux"]
    assert "runs-on: windows-latest" in jobs()["windows"]
    assert "macos" not in "".join(CODE).lower()


def test_each_job_runs_at_every_run_of_the_workflow_with_no_condition_of_its_own():
    # a job's own key stands four spaces in; a step's condition eight: the Linux job's three as root: the
    # engine's path helper (ADR-0014 decision 9) and the tests of the gate's ROOT_ALONE, a whole watch with a
    # place a policy named (ADR-0014 I-1) and the road to the person (ADR-0015 decision 9); then the Windows
    # job's two (ADR-0010 B-8), in the first part's job alone (ADR-0028 B-1)
    assert not [line for line in LINES if line.startswith("    if:")]
    assert [line.strip() for line in LINES if line.lstrip().startswith("if:")] == [
        "if: success() || failure()"] * 3 + ["if: matrix.part == 1 && (success() || failure())"] * 2
    whole = [line.strip() for line in LINES if "tests/test_whole_watch.py" in line]
    assert whole == ['run: sudo env PYTHONDONTWRITEBYTECODE=1 "$(command -v python)" -m pytest -q -p no:cacheprovider '
                     '-rs tests/test_whole_watch.py']
    road = [line.strip() for line in LINES if "tests/test_notice_root.py" in line]   # ADR-0015 decision 9
    assert road == ['run: sudo env PYTHONDONTWRITEBYTECODE=1 "$(command -v python)" -m pytest -q -p no:cacheprovider '
                    '-rs tests/test_notice_root.py']


def test_its_own_words_at_its_head_say_when_it_runs_and_that_there_is_no_macos_job():
    head = " ".join(line.lstrip("# ") for line in LINES[:LINES.index("name: gate")])
    assert "Linux and Windows (ADR-0001, decision 6, A-11 and Amendment D)" in head
    assert "at a push to main, and when asked by hand (workflow_dispatch)" in " ".join(head.split())
    assert "There is no macOS job: it returns with macOS (D-2)" in " ".join(head.split())


@pytest.mark.parametrize("name", SYSTEMS)
def test_each_job_ends_after_its_minutes(name):
    # ADR-0028 decision 7: forty-five, the tests having grown with thirteen phases (thirteen minutes of the
    # Linux job's twenty by P13.3, whose job was ended); B-1: sixty for each of Windows' parts. Before:
    # twenty on Linux (ADR-0007 decision 7); on Windows thirty (ADR-0011 A-8), and one hundred for the whole of
    # the tests in one job (ADR-0028 A-3)
    want = "timeout-minutes: %d" % {"linux": 45, "windows": 60}[name]
    assert [line for line in jobs()[name] if line.startswith("timeout-minutes:")] == [want]


def test_each_windows_job_outlives_the_gate_s_own_bound_and_the_workflow_s_words_say_the_limits_that_are():
    # ADR-0028 A-3, B-1: a job ended before the gate's own bound of a run told a part leaves the gate silent
    import gate
    assert gate.RUN_MINUTES == 60 and gate.PART_MINUTES == 40   # the first's build and rig come after it
    head = " ".join(" ".join(line.lstrip("# ") for line in LINES[:LINES.index("name: gate")]).split())
    assert "The Linux job has forty-five minutes, and the history it needs to find main" in head
    assert ("Each has sixty minutes: longer than the forty past which the gate itself ends a run told a part "
            "and says where it stood") in head
    for older in ("twenty minutes", "job's twenty", "ended at ten", "one hundred", "timeout-minutes: 100"):
        assert older not in TEXT


def test_the_workflow_s_words_no_longer_call_the_repository_private():
    # ADR-0028 B-6 (D-23): it is public, and what a job prints is read by anyone
    head = " ".join(" ".join(line.lstrip("# ") for line in LINES[:LINES.index("name: gate")]).split())
    assert "private" not in TEXT and "The repository is public (D-23)" in head


GATES = {"linux": "run: python tools/gate.py",   # told no part: every test file
         "windows": "run: python tools/gate.py --part ${{ matrix.part }}/6"}   # ADR-0028 B-1, G-1: six


def test_the_windows_job_s_parts_are_together_every_test_file_and_share_none():
    """ADR-0028 B-1: what the matrix tells the gate, read from the workflow, is each part of as many as there
    are jobs; the gate's own shares of this tree's test files, on Windows and on Linux, are together the files a
    run told no part takes, none twice and none left out - and those are the files of tests/ named as tests, but
    the ones the gate says it does not collect there. One part's failure ends no other (fail-fast off)."""
    import gate
    lines = jobs()["windows"]
    at = lines.index("strategy:")
    assert lines[at + 1:at + 4] == ["fail-fast: false", "matrix:", "part: [1, 2, 3, 4, 5, 6]"]   # G-1
    assert "strategy:" not in jobs()["linux"] and TEXT.count("matrix:") == 1
    told = json.loads(lines[at + 3].split(": ")[1])
    (of,) = {int(line.rpartition("/")[2]) for line in lines if line.startswith("run: python tools/gate.py")}
    parts = [gate.part_of("%d/%d" % (k, of)) for k in told]
    assert parts == [(k, of) for k in range(1, of + 1)]
    named = {"tests/" + name for name in os.listdir(os.path.join(ROOT, "tests"))
             if name.startswith("test_") and name.endswith(".py")}
    root_alone, linux_alone = set(gate.ROOT_ALONE), set(gate.LINUX_ALONE)
    for system, left in (("win32", linux_alone | root_alone), ("linux", root_alone)):
        whole = gate.test_files(ROOT, system, 1001)
        shares = [gate.part_files(whole, part) for part in parts]
        assert sorted(name for share in shares for name in share) == whole == sorted(named - left)
        assert len(set(whole)) == len(whole) and min(map(len, shares)) >= 1
        assert max(map(len, shares)) - min(map(len, shares)) <= 1
    assert gate.test_files(ROOT, "linux", 0) == sorted(named)
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as handle:
        settings = tomllib.load(handle)["tool"]["pytest"]["ini_options"]
    assert settings["testpaths"] == ["tests"]   # and pytest's own names of a test file, which the gate takes
    assert not {"python_files", "norecursedirs", "addopts"} & set(settings)


@pytest.mark.parametrize("name", SYSTEMS)
def test_each_job_runs_the_gate_as_it_is_and_the_workflow_injects_nothing(name):
    # ADR-0007 A-8: the engine's run on Linux alone is the gate's own rule (tests/test_gate_engine_run.py)
    assert [line for line in jobs()[name] if "gate.py" in line and not line.startswith("#")] == [GATES[name]]
    assert "differs=" not in TEXT and "import gate" not in TEXT and "python -c" not in "".join(
        line for line in jobs()[name] if "gate" in line)


@pytest.mark.parametrize("name", SYSTEMS)
def test_the_linux_job_alone_takes_the_history_it_needs_to_find_main(name):
    lines = jobs()[name]
    deep = "fetch-depth: 0" in lines
    finds = "run: git rev-parse --verify --quiet refs/heads/main > /dev/null || git branch main origin/main" in lines
    assert deep == finds == (name == "linux")


@pytest.mark.parametrize("name", SYSTEMS)
def test_each_checkout_keeps_no_credential(name):
    lines = jobs()[name]
    checkout = lines.index("uses: actions/checkout@v4")
    assert lines[checkout + 1:checkout + 3] == ["with:", "persist-credentials: false"]
    assert not [line for line in lines if "persist-credentials: true" in line]


@pytest.mark.parametrize("name", SYSTEMS)
def test_each_job_checks_out_without_line_ending_conversion_then_installs_then_runs_the_gate(name):
    lines = jobs()[name]
    no_conversion = lines.index("run: git config --global core.autocrlf false")
    checkout = lines.index("uses: actions/checkout@v4")
    python = lines.index('python-version: "3.12"')
    installs = [i for i, line in enumerate(lines) if "pip" in line and "install" in line]
    gate_run = lines.index(GATES[name])
    assert len(installs) == 1
    assert no_conversion < checkout < python < installs[0] < gate_run


@pytest.mark.parametrize("name", SYSTEMS)
def test_the_install_line_installs_from_the_tree_s_pyproject_toml_with_no_pin(name):
    # ADR-0007 decision 7: the engine is the tree's own (ADR-0006); nothing names a pin
    (install,) = [line for line in jobs()[name] if "pip" in line and "install" in line and "python -c" in line]
    assert "project = tomllib.load(open('pyproject.toml', 'rb'))['project']" in install
    assert ("'install', *project['optional-dependencies']['test'], *project['optional-dependencies']['server']]"
            in install)
    assert "['dependencies']" not in install and "pin" not in install.lower()


VENV = "run: sudo apt-get install --yes python3-venv"
VENV_SAYS = 'run: /usr/bin/python3 -I -c "import ensurepip, sys, venv; print(sys.version, ensurepip.version())"'


@pytest.mark.parametrize("name", SYSTEMS)
def test_the_linux_job_alone_sees_the_system_s_own_python_has_its_venv_before_the_gate(name):
    # ADR-0001 E-1: the test of the whole install takes the system's own Python, and is red where none fits
    lines = jobs()[name]
    steps = [i for i, line in enumerate(lines) if "apt-get" in line or "/usr/bin/python3" in line]
    if name != "linux":
        assert steps == []
        return
    assert steps == [lines.index(VENV), lines.index(VENV_SAYS)]
    assert steps[0] < steps[1] < lines.index(GATES[name])
    assert lines.index('python-version: "3.12"') < lines.index(VENV)
    head = " ".join(" ".join(line.lstrip("# ") for line in LINES[:LINES.index("name: gate")]).split())
    assert "has its venv (the package python3-venv, by apt-get as root)" in head
    assert "the test of the endpoint's whole install takes that Python, and is red where none fits" in head


def test_pytest_s_version_is_typed_nowhere_in_the_workflow():
    assert not re.search(r"pytest\s*[=<>~!]", TEXT)
    assert "'pytest'" not in TEXT
    assert not re.search(r"[0-9]+\.[0-9]+\.[0-9]+", TEXT)


def test_one_python_for_every_job():
    assert set(re.findall(r"python-version: \"([0-9.]+)\"", TEXT)) == {"3.12"}


def test_pyproject_names_pytest_at_one_exact_version_the_one_running():
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as handle:
        extra = tomllib.load(handle)["project"]["optional-dependencies"]
    assert list(extra) == ["test", "server", "postgresql"]
    line, *others = extra["test"]
    match = re.fullmatch(r"pytest==([0-9]+\.[0-9]+\.[0-9]+)", line)
    assert match, line
    assert match.group(1) == pytest.__version__
    assert others == ["httpx==0.29.0"]   # the test client's own (ADR-0003); the only other line
    assert importlib.metadata.version("httpx") == "0.29.0"   # the one installed (ADR-0003 B-12)


# --- ADR-0010 A-5: the rig's first part, in the Windows job after the gate ----------------------------------------

BUILD_WINDOWS = "run: PYTHON=python sh tools/build.sh --windows --fetch"
RIG = "run: python tests/windows_rig.py"


@pytest.mark.parametrize("name", SYSTEMS)
def test_the_windows_job_alone_builds_the_bundle_and_runs_the_rig_after_the_gate_as_it_is(name):
    lines = jobs()[name]
    if name != "windows":
        assert BUILD_WINDOWS not in lines and RIG not in lines and "windows_rig" not in " ".join(lines)
        return
    gate_run = lines.index(GATES[name])
    # ADR-0010 B-8: whether the gate's step was green or red; ADR-0028 B-1: once, in the first part's job
    always = "if: matrix.part == 1 && (success() || failure())"
    assert lines[gate_run + 1:] == [
        "- name: The Windows bundle built, its package fetched from python.org and held to its digest (ADR-0010 A-1)",
        always, BUILD_WINDOWS,
        "- name: The rig - the bundle unpacked and run by its own Python, two folders cut and judged; installed as "
        "the service, read, its child ended and started again, stopped, uninstalled and purged; the console's script "
        "for Windows run against a console on loopback (ADR-0010 A-5, C-6, F-4)",
        always, RIG]
    assert "continue-on-error" not in TEXT   # the job is red where any step is
    assert lines[gate_run - 1] == "- name: The gate, its tests a part of six"
    assert not [line for line in lines if line.startswith("shell:")] and block("defaults") == [
        "  run:", "    shell: bash"]


def test_the_rig_holds_its_answers_to_the_judge_s_words_on_the_texts_measured(monkeypatch, capsys, tmp_path):
    # the words of `agent judge` (ADR-0010 B-5), on the texts measured, as the rig reads them
    import windows_rig
    from raqib2 import cli
    from test_winlist import USERS_MODIFY, windows_seams
    lists = windows_seams(monkeypatch)
    answers = []
    for words in ([], ["--secret"]):
        code = cli.main(["agent", "judge", str(tmp_path)] + words)
        answers.append((code, capsys.readouterr().out))
    assert windows_rig.cut_judged(*answers) and not windows_rig.users_judged(*answers)
    lists[str(tmp_path)] = USERS_MODIFY
    users = (cli.main(["agent", "judge", str(tmp_path)]), capsys.readouterr().out)
    assert windows_rig.users_judged(users) and not windows_rig.cut_judged(users, users)
    assert not windows_rig.cut_judged((2, "x: could not have its owner and list read (5): refused\n"), answers[1])
    assert not windows_rig.users_judged((2, ""))
    assert windows_rig.CUT == ["/inheritance:r", "/grant:r", "*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F"]
    assert windows_rig.SET_OWNER == ["/setowner", "*S-1-5-32-544"]   # as the probe did
    assert windows_rig.USERS_MODIFY == ["/grant", "*S-1-5-32-545:(OI)(CI)M"]
    assert windows_rig.version_said(0, "raqib2 1.2.3\n", "1.2.3") and not windows_rig.version_said(1, "", "1.2.3")
    home = os.path.join("x", "home")
    assert windows_rig.status_said(2, "raqib2 agent status: not enrolled (no state file in %s)\n" % home, home)
    assert not windows_rig.status_said(0, "enrolled to x\n", home)
    served = ("raqib2 agent status: not enrolled (no state file in %s): the service runs and waits to be enrolled\n"
              "the service, as it wrote at a time, 0 s ago: the engine's watch is running (pid 7) since a time\n" % home)
    assert windows_rig.status_said(2, served, home, True) and not windows_rig.status_said(2, served, home)
    assert not windows_rig.status_said(2, served.splitlines()[0] + "\n", home, True)   # no word of the watch


def test_the_rig_s_fifth_part_reads_the_engine_s_windows_feed_and_what_it_put_back(tmp_path):
    # ADR-0014 on Windows (P4.2 to P4.2d): the program the bundle's Python runs, and the rig's reading of its steps
    import ast
    import subprocess
    import sys
    import windows_rig
    from raqib import winprotected
    ast.parse(windows_rig.PROTECTED_PROGRAM)
    ast.parse(windows_rig.CLEANUP_PROGRAM)
    assert windows_rig.ACE_HEX == winprotected.ACE_FOLDER.hex()
    assert windows_rig.FILE_SYSTEM == "{%s}" % winprotected.FILE_SYSTEM_GUID
    words = ["read", "read", "written", "removed or renamed away", "removed or renamed away", "read"]   # C-9 (P4.4)
    assert [act[3] for act in windows_rig.ACTS] == words * 2   # C-8 (F-6): every act in the folder inside too
    assert [act[2].split()[0] for act in windows_rig.ACTS] == ["place"] * 6 + ["inside"] * 6
    inherited = "0250140047000100010100000000000100000000"   # the watch's entry, as a file inside takes it
    assert windows_rig.watch_inherited([inherited]) and not windows_rig.watch_inherited([windows_rig.ACE_HEX])
    lists = {"owner": "S-1-5-32-544", "access": "02001c00", "had": False, "protected": False, "own": [], "above": []}
    before = {"step": "before", "policy": 0, "place": lists, "child": lists, "mine": True}
    renames = {"step": "renames", "met": [{"name": "a rename of the place itself", "exit": 1, "words": "denied"},
                                          {"name": "a rename of the folder above it", "exit": 0, "words": ""}]}
    put = {"step": "set", "places": [{"label": "rig-place", "state": "watched", "why": None}], "policy": 1,
           "place": dict(lists, had=True, own=[windows_rig.ACE_HEX]), "child": dict(lists, had=True,
                                                                                    above=[inherited]),
           "holes": [], "said": [], "file": None}
    acts = [{"step": "act", "name": name, "pid": 100 + i, "code": 0, "holes": [],
             "lines": [{"label": "rig-place", "done": "read, " + word.split("|")[-1], "kind": "file", "image": "python",
                        "pid": 100 + i, "time_from": "logged", "path": "\\a", "source": "os", "tool": "file",
                        "placed": False, "phases": ["pre", "post"], "kept": True}]} for i, (name, _c, _w, word) in
            enumerate(windows_rig.ACTS)]
    closed = {"step": "closed", "policy": 0, "place": lists, "child": lists, "holes": [], "said": [],
              "state": {"v": 4, "audit": None, "audits_left": [], "entries": []}}
    assert [u[0] for u in windows_rig.UNHELD] == ["a rename of the place itself",
                                                  "an open of the place that shares nothing"]
    ast.parse("import os, sys; p = sys.argv[1]; " + windows_rig.OPEN_ALONE)
    assert "0x80000000, 0, None, 3, 0x02000000" in windows_rig.OPEN_ALONE   # for reading, sharing nothing, a folder
    unheld = [{"step": "unheld", "when": when, "states": [["watched", None]], "holes": [],
               "lines": [{"label": "rig-place", "done": "removed or renamed away", "path": "", "kind": "folder",
                          "pid": 300}],
               "met": [{"name": windows_rig.UNHELD[0][0], "exit": 0, "words": "", "pid": 300, "back": True},
                       {"name": windows_rig.UNHELD[1][0], "exit": 0, "words": "", "pid": 301, "back": None}]}
              for when, _where in windows_rig.WHEN_UNHELD]
    # I-9 (P4.4b): a reading said and NOT held - an open for writing closed with nothing written, after the acts
    assert [r[2:] for r in windows_rig.READINGS] == [("place before", "written")]
    assert "write" not in windows_rig.READINGS[0][1] and "'ab'" in windows_rig.READINGS[0][1]
    reading = dict(acts[2], name=windows_rig.READINGS[0][0], pid=150, lines=[dict(acts[2]["lines"][0], pid=150,
                                                                                done="read, written")])
    out = "\n".join(json.dumps(s) for s in [before, renames, put] + acts + [reading] + unheld + [closed]) + (
        "\nnot a step\n")
    said = windows_rig.fifth_read(windows_rig.program_steps(out))
    assert len(said) == 6 + len(windows_rig.ACTS) + len(windows_rig.READINGS) + 6 and all(
        good for _w, _s, good in said), said
    told = said[5 + len(windows_rig.ACTS)]
    assert "NOT held (I-9)" in told[0] and told[1].endswith("; it says written") and told[2] is True
    for unwritten in (dict(reading, lines=[dict(reading["lines"][0], done="read")]), dict(reading, lines=[])):
        got = windows_rig.fifth_read([before, renames, put] + acts + [unwritten] + unheld + [closed])
        assert got[5 + len(windows_rig.ACTS)][1].endswith("it does NOT say written")
        assert got[5 + len(windows_rig.ACTS)][2] is True   # never held: a reading
    unread = windows_rig.fifth_read([before, renames, put] + acts + unheld + [closed])   # its step never said
    assert "NOT told" in unread[5 + len(windows_rig.ACTS)][1] and unread[5 + len(windows_rig.ACTS)][2] is True
    # F-2 (P4.2d): where the watch does not hold the place, a rename and an open that shares nothing NOT refused
    at = 5 + len(windows_rig.ACTS) + len(windows_rig.READINGS)
    assert [w.split(",")[0] for w, _s, _g in said[at:at + 6]] == [
        "a rename of the place itself", "an open of the place that shares nothing", "what the watch then says of the"
        " place"] * 2
    renamed_back = dict(unheld[0]["met"][0], back="PermissionError: in use")
    for k, broken in ((0, dict(unheld[0], met=[dict(unheld[0]["met"][0], exit=1, words="WinError 32"),
                                               unheld[0]["met"][1]])),
                      (0, dict(unheld[0], met=[renamed_back, unheld[0]["met"][1]])),
                      (1, dict(unheld[0], met=[unheld[0]["met"][0], dict(unheld[0]["met"][1], exit=1)])),
                      (2, dict(unheld[0], states=[["not protected", "x"]])), (2, dict(unheld[0], states=[])),
                      (2, dict(unheld[0], met=[]))):
        got = windows_rig.fifth_read([before, renames, put] + acts + [broken, unheld[1], closed])
        assert not got[at + k][2] and all(g for _w, _s, g in got[at + 3:at + 6]), (k, broken)
    marked_again = dict(unheld[1], states=[["not protected", "moved"], ["watched", None]])   # A-3: as the watch says
    assert windows_rig.fifth_read([before, renames, put] + acts + [unheld[0], marked_again, closed])[at + 5][2]
    looked_never = dict(unheld[1], met=[])   # the round's look never came while the children were asked
    assert not windows_rig.fifth_read([before, renames, put] + acts + [unheld[0], looked_never, closed])[at + 5][2]
    for broken in (dict(put, place=dict(lists, had=True, own=[])), dict(put, policy=0),
                   dict(put, place=dict(lists, had=True, own=[windows_rig.ACE_HEX], access="00"))):
        assert not windows_rig.fifth_read([before, renames, broken])[3][2], broken   # the entry; on; the access list
    assert not windows_rig.fifth_read([before, renames, dict(put, child=lists)])[4][2]   # nothing reached inside
    moved = dict(renames, met=[dict(renames["met"][0], exit=0), renames["met"][1]])
    assert not windows_rig.fifth_read([before, moved])[1][2]   # the place itself renamed while held: not as C-1 asks
    one = acts[3]["lines"][0]
    assert not windows_rig.act_told(dict(acts[2], lines=[dict(one, done="read", pid=102)]), "written")
    assert windows_rig.act_told(dict(acts[2], lines=[dict(one, done="read, written", pid=102)]), "written")
    assert not windows_rig.act_told(dict(acts[2], lines=[dict(one, done="appended", pid=102)]), "written")   # C-9
    assert not windows_rig.act_told(dict(acts[3], lines=[]), "removed or renamed away")
    for key, value in (("label", "x"), ("pid", 7), ("tool", "process"), ("phases", ["pre"]), ("time_from", "read"),
                       ("kept", False)):   # P4.3 (E-2): a line that holds the path of a place of names kept
        assert not windows_rig.act_told(dict(acts[3], lines=[dict(one, **{key: value})]), "removed or renamed away"), key
    for left in (dict(closed, policy=1), dict(closed, place=dict(lists, had=True)), dict(closed, holes=["x"]),
                 dict(closed, child=dict(lists, had=True)),   # F-3: whether the child has a list at all
                 dict(closed, place=dict(lists, protected=True)),   # P4.2c: what GitHub's Windows read of P4.2b
                 dict(closed, child=dict(lists, protected=True)),   # the child's mark too, by the same comparison
                 dict(closed, state={"v": 4, "audit": {"before": 0, "set": 1, "at": "x"}, "audits_left": [],
                                     "entries": []}),
                 dict(closed, state={"v": 3, "audit": None, "audits_left": [], "entries": []})):
        assert not windows_rig.fifth_read([before, renames, put] + acts + [left])[-1][2], left
    if os.name == "nt":   # there the program would change the machine: the rig alone runs it, as the administrator
        return
    # off Windows the program says its first step failed, and the rig reads that as not as expected
    done = subprocess.run([sys.executable, "-I", "-c", windows_rig.PROTECTED_PROGRAM, os.path.join(ROOT, "engine"),
                           str(tmp_path), str(tmp_path), json.dumps([list(a) for a in windows_rig.ACTS]), "1",
                           json.dumps([list(r) for r in windows_rig.RENAMES]),
                           json.dumps([list(u) for u in windows_rig.UNHELD])],
                          capture_output=True, text=True, timeout=60)
    steps = windows_rig.program_steps(done.stdout)
    assert done.returncode == 2 and [s["step"] for s in steps] == ["before"] and "error" in steps[0], done.stderr
    assert windows_rig.fifth_read(steps)[0][2] is False and len(windows_rig.fifth_read(steps)) == 1


def test_the_rig_prints_no_user_host_or_machine_part_of_a_sid():
    import windows_rig
    place = "C:\\Users\\user\\AppData\\Local\\Temp\\raqib2-rig-abc"
    text = ("processed file: %s\\cut ; O:BAG:S-1-5-21-%s-513D:P ; D:/Users/Public/x ; at ONE-MACHINE for "
            "Someone" % (place, "-".join(["1000000001", "1000000002", "1000000003"])))
    said = windows_rig.mask(text, (place,), {"COMPUTERNAME": "ONE-MACHINE", "USERNAME": "someone", "USERDOMAIN": "x"})
    assert said == ("processed file: <the rig's folder>\\cut ; O:BAG:S-1-5-21-<a machine>-513D:P ; "
                    "D:/Users/<a user>/x ; at <a name> for <a name>")


def test_the_rig_reads_the_bundle_s_files_against_its_own_list(tmp_path):
    import windows_rig
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "a.py").write_bytes(b"a\n")
    (tmp_path / "SHA256SUMS").write_text("%s  app/a.py\n" % hashlib.sha256(b"a\n").hexdigest())
    assert windows_rig.sums_held(str(tmp_path)) == []
    (tmp_path / "planted.pth").write_bytes(b"")
    (tmp_path / "app" / "a.py").write_bytes(b"b\n")
    assert windows_rig.sums_held(str(tmp_path)) == ["not listed: planted.pth", "differs: app/a.py"]


def test_the_rig_s_second_part_reads_the_service_the_processes_and_its_child_as_said(tmp_path):
    # ADR-0010 C-6: the service as `agent service status` says it, the processes as PowerShell gives them as JSON
    import windows_rig
    program, state = "C:\\Program Files\\Raqib2", "C:\\ProgramData\\Raqib2"
    got = {"state": 4, "type": 16, "start": 2, "account": "LocalSystem", "pid": 4242, "description":
           "raqib2-agent/1 - words", "command": '"%s\\python\\python.exe" "%s\\app" agent service run --home "%s"' % (
               program, program, state)}
    out = ("raqib2 agent service status: Raqib2Agent: running\nraqib2 agent service status: as made by the install: "
           "yes\n" + windows_rig.SERVICE_READ + json.dumps(got) + "\n")
    assert windows_rig.reading(out) == got and windows_rig.service_as_made(0, out, program, state)
    for key, value in (("state", 1), ("account", "NT AUTHORITY\\LocalService"), ("start", 3),
                       ("description", "another's"), ("command", "x")):
        assert not windows_rig.service_as_made(0, out.replace(json.dumps(got), json.dumps(dict(got, **{key: value}))),
                                               program, state)
    assert not windows_rig.service_as_made(2, out, program, state) and windows_rig.reading("no line") is None
    rows = windows_rig.processes(json.dumps([
        {"ProcessId": 4242, "ParentProcessId": 600, "ExecutablePath": program + "\\python\\python.exe",
         "CommandLine": "x"},
        {"ProcessId": 4300, "ParentProcessId": 4242, "ExecutablePath": program + "\\python\\python.exe",
         "CommandLine": '"%s\\python\\python.exe" -I "%s\\app" engine watch --host' % (program, program)},
        {"ProcessId": 9, "ParentProcessId": 4242, "ExecutablePath": "C:\\Windows\\System32\\conhost.exe",
         "CommandLine": None}, "not a row"]))
    assert [row["ProcessId"] for row in windows_rig.children(rows, 4242)] == [4300]
    assert [row["ProcessId"] for row in windows_rig.under(rows, program)] == [4242, 4300]
    assert windows_rig.under(rows, program + "2") == [] and windows_rig.processes("not json") is None
    # D-5: a reading that failed is never read as none
    assert windows_rig.processes("[]") is None and windows_rig.processes("") is None
    assert windows_rig.under(None, program) is None and windows_rig.children(None, 4242) is None
    assert windows_rig.kinds('{"kind": "watch"}\n{"kind": "heartbeat"}\n{"kind": "heartbeat"}\nnot json\n') == (
        "a line not read 1, heartbeat 2, watch 1")
    assert windows_rig.kinds("") == "no line"
    assert windows_rig.processes(json.dumps(rows[0])) == [rows[0]]


def test_the_rig_s_sixth_part_reads_a_place_from_what_the_endpoint_said_and_the_entry_from_the_folder(tmp_path):
    """ADR-0014 E-5 (P4.4): the sixth part's pure readings - the place said watched, then no more, from the console's
    store (what the endpoint said); the folder's own audit entries with the watch's one, and then as before."""
    import ast
    import subprocess
    import sys
    import windows_rig
    from raqib2.server import web
    ast.parse(windows_rig.LISTS_PROGRAM)
    label = windows_rig.SIXTH_LABEL
    assert web.place_key({"system": "windows", "label": label}) == "windows:" + label   # what the part names
    watched = {"places": {"places": [{"label": label, "state": "watched", "why": None, "cut": False}], "more": 0,
                          "other": 0, "at": "x"}}
    assert windows_rig.places_read(watched, label) == ("[%s] watched" % label, True)
    assert not windows_rig.places_read(watched, label, watched=False)[1]
    unprotected = {"places": {"places": [{"label": label, "state": "not protected", "why": "WinError 5", "cut": False}],
                              "more": 0, "other": 0, "at": "x"}}
    assert windows_rig.places_read(unprotected, label) == ("[%s] not protected (WinError 5)" % label, False)
    none = {"places": {"places": [], "more": 0, "other": 0, "at": "x"}}
    assert windows_rig.places_read(none, label, watched=False) == ("no place", True)
    assert windows_rig.places_read({"places": None}, label, watched=False) == ("it said nothing of its places", False)
    assert windows_rig.places_read({}, label) == ("it said nothing of its places", False)
    before = {"had": True, "protected": False, "own": ["0243"]}
    now = windows_rig.lists_of("noise\n" + json.dumps(dict(before, own=["0243", windows_rig.ACE_HEX])) + "\n")
    assert windows_rig.entry_read(before, now, True) and not windows_rig.entry_read(before, now, False)
    assert windows_rig.entry_read(before, dict(before), False) and not windows_rig.entry_read(before, dict(before),
                                                                                              True)
    assert not windows_rig.entry_read(before, dict(before, had=False), False)   # a list there or not, as before
    assert not windows_rig.entry_read(before, dict(before, protected=True), False)
    assert not windows_rig.entry_read(None, now, True) and windows_rig.lists_of("nothing") is None
    assert "own entries 0243" in windows_rig.entries_said(before)
    # I-8 (P4.4b): the endpoint's page itself, as the console renders it to its administrator signed in
    from raqib2.server import store
    s = store.make("sqlite:///" + (tmp_path / "store.db").as_posix())
    try:
        code, password = "a made-up one-time code of the rig's test", "a made-up password of the rig's test"
        made = store.new_tenant_id()
        s.tenant_add(made, windows_rig.ORGANISATION, web.now(), code=store.digest_of(code))
        salt = "0f" * web.SALT_BYTES
        tenant = s.first_run_take(store.digest_of(code), "rig-admin", web.kdf(), salt, web.password_digest(
            password, salt), web.now(), ("rig-admin", "first run"), tenant=made)["tenant"]
        name = "rig-endpoint.example"
        s.endpoint_heard(tenant, name, "0.19.0+r2.5", "none", [], web.now(), places={"places": [
            {"label": label, "state": "watched", "why": None, "cut": False}], "more": 0, "other": 0})
        text, why = windows_rig.endpoint_page(s, tenant, name, password)
        assert why is None and windows_rig.page_row(text, label) == [label, "Watched", ""], why   # R-4
        assert windows_rig.page_row(text, label, "places-unwatched") is None
        assert windows_rig.page_row(text, "another") is None and windows_rig.page_row(None, label) is None
        assert windows_rig.endpoint_page(s, tenant, name, "not it")[0] is None   # the sign-in refused: said
        assert windows_rig.endpoint_page(s, tenant, name, None) == (
            None, "no administrator's password: the page is not read")
    finally:
        s.close()
    if os.name == "nt":   # there the program reads the machine's lists: the rig alone runs it, as the administrator
        return
    done = subprocess.run([sys.executable, "-I", "-c", windows_rig.LISTS_PROGRAM, os.path.join(ROOT, "engine"),
                           str(tmp_path)], capture_output=True, text=True, timeout=60)
    assert done.returncode != 0 and windows_rig.lists_of(done.stdout) is None   # off Windows: no reading, said


def test_each_file_collected_as_root_alone_is_in_the_tree_and_holds_no_skip():
    """ADR-0014 I-1 (P4.4b): a test that can only run as root is in a file of the gate's list ROOT_ALONE - collected
    as root on Linux alone, run by the workflow as root in a step of its own - and holds no skip: where it cannot run
    it is not collected, and the gate says so."""
    import gate
    assert gate.ROOT_ALONE
    for path in gate.ROOT_ALONE:
        with open(os.path.join(ROOT, *path.split("/")), encoding="ascii") as handle:
            text = handle.read()
        for word in ("skip", "importorskip", "xfail"):
            assert word not in text.replace("holds no skip", ""), (path, word)
        assert "def test_" in text, path
        with open(os.path.join(ROOT, ".github", "workflows", "gate.yml"), encoding="ascii") as handle:
            assert "-rs %s" % path in handle.read(), path   # the workflow's step runs it, as root


def test_the_rig_s_seventh_part_reads_the_pipe_s_owner_the_state_and_a_notice_with_no_path():
    """ADR-0015 decision 9 (P4.5): the seventh part's readings, held here; the part runs on GitHub's Windows alone."""
    import windows_rig
    state = {"v": 1, "answer": "state", "service": "runs", "since": "2026-12-03T10:00:00.000Z", "looked": None}
    assert windows_rig.owner_read(json.dumps({"owner": "S-1-5-18", "state": state}) + "\n")[2] is True
    for wrong in ({"owner": "S-1-5-32-544", "state": state}, {"owner": "S-1-5-18", "state": {}},
                  {"fault": "OSError: CreateFileW answered 2"}):
        assert windows_rig.owner_read(json.dumps(wrong))[2] is False
    assert windows_rig.owner_read("")[2] is False
    out = ("raqib2 status: notice 4 at 2026-12-03T10:00:05.000Z: [medium] NEW-AGENT-UNKNOWN - An unknown agent tree "
           "appears on the host; the agent python.exe\nraqib2 status: 1 new; read up to 4\n")
    new, pathy = windows_rig.notices_read(out)
    assert len(new) == 1 and pathy == []
    _new, pathy = windows_rig.notices_read(out + "raqib2 status: notice 5 at t: [high] NEW-AGENT; C:\\Users\\user\n")
    assert len(pathy) == 1
    assert windows_rig.notices_read("raqib2 status: notice 6 at t: [high] NET-TOOL - Tool call\n") == ([], [])
    assert "taskkill" not in windows_rig.STAND_IN and "notice.ask_pipe" in windows_rig.OWNER_PROGRAM


def test_p45b_the_rig_s_seventh_part_reads_the_pipe_s_own_list_and_its_first_line_within_a_bound():
    """ADR-0015 A-8: the pipe's list judged as the system says it; the stand-in's first line read within a bound."""
    import io
    import windows_rig
    assert windows_rig.pipe_list_read("O:SYG:SYD:P(A;;FA;;;SY)(A;;0x12008b;;;AU)")[1] is True
    for wrong in ("O:BAG:SYD:P(A;;FA;;;SY)(A;;0x12008b;;;AU)", "O:SYG:SYD:(A;;FA;;;SY)(A;;0x12008b;;;AU)",
                  "O:SYG:SYD:P(A;;FA;;;SY)(A;;0x12019f;;;AU)", "O:SYG:SYD:P(A;;FA;;;SY)(A;;0x12008b;;;AU)(A;;FA;;;WD)",
                  None, "", "not a descriptor"):
        assert windows_rig.pipe_list_read(wrong)[1] is False, wrong
    assert windows_rig.list_of(json.dumps({"list": "O:SY"}) + "\n") == "O:SY" and windows_rig.list_of("") is None

    class Never:
        said = __import__("threading").Event()

        def readline(self):   # S-1: nothing is said until the bound has passed and the test lets it
            self.said.wait(600)
            return "late\n"
    assert windows_rig.first_line(io.StringIO("standing 7\n"), 120) == "standing 7"
    assert windows_rig.first_line(Never(), 0.2) == ""
    Never.said.set()


def test_p45c_the_seventh_part_waits_for_the_watch_the_service_now_runs_and_says_why_no_notice_came():
    """P4.5c (HANDOFF items 1 to 3): the readiness the part waits for, and its words of why no notice came, read from
    stand-ins of the engine's state, its owners' file, the service's file and its counts; nothing of a path, an
    account's identifier or a machine's name in what is said."""
    import windows_rig
    now = windows_rig.instant("2026-12-03T10:01:00.000Z")
    state = {"pid": 4242, "run": "2026-12-03T10:00:00.000Z-4242", "started": "2026-12-03T10:00:00.000Z",
             "heartbeat": "2026-12-03T10:00:55.000Z", "stale_after_seconds": 30, "finished": False,
             "host": {"applied": 3, "trees": [
                 {"pid": 77, "image": "python.exe", "class": "candidate", "history": True, "first_round": 1,
                  "candidate_round": 1, "benign": False, "exe": "C:\\Users\\user\\python.exe", "cwd": "C:\\x"},
                 {"pid": 9, "image": "agent.exe", "class": "candidate", "history": False}],
                 "findings": [{"rule_id": "NEW-AGENT-UNKNOWN"}, {"rule_id": "NEW-AGENT-UNKNOWN"}, {"rule_id": "X"}]}}
    service_said = {"pid": 4242, "engine": "running"}
    good, words = windows_rig.watch_ready(state, service_said, "p3-aaaaaaaaaaaa", "p3-aaaaaaaaaaaa", now)
    assert good and "rounds done 3" in words and "its heartbeat 5 s old" in words and " NO" not in words
    for change, what in (({"pid": 1}, "the service's own child NO"), ({"finished": True}, "not ended NO"),
                         ({"heartbeat": "2026-12-03T09:59:00.000Z"}, "its heartbeat fresh NO"),
                         ({"started": "2026-12-03T10:02:00.000Z"}, "started before now NO"),
                         ({"host": {"applied": 0}}, "a round done since its start NO")):
        got, said = windows_rig.watch_ready(dict(state, **change), service_said, "p3-a", "p3-a", now)
        assert not got and what in said, change
    assert not windows_rig.watch_ready(state, dict(service_said, engine="not running"), "p3-a", "p3-a", now)[0]
    assert not windows_rig.watch_ready(state, service_said, "p2-b", "p3-a", now)[0]
    assert windows_rig.watch_ready(None, service_said, "p3-a", "p3-a", now) == (False, "the engine's state was not read")
    owners = {"v": 1, "run": state["run"], "trees": {
        "77:python.exe:2026-12-03T09:59:59.000000Z": {"owner": "sid:S-1-5-21-1000000001-1000000002-1000000003-1001"},
        "9:agent.exe:-": {"none": "system"}}}
    counts = {"made": 2, "policy": 0, "nobody": 0, "before": 0, "since": "s", "at": "t"}
    words = windows_rig.why_no_notice(state, owners, 77, windows_rig.instant("2026-12-03T09:59:59.000Z"), counts)
    assert "rounds done 3" in words and "its trees: 2" in words and "NEW-AGENT-UNKNOWN 2, X 1" in words
    assert "began before the watch's start" in words and "as candidate, history True, first seen in round 1" in words
    assert "its owner, by the watch's own file: a person" in words and "made 2, policy 0, nobody 0, before 0" in words
    assert "S-1-5-21" not in words and "Users" not in words and "C:" not in words   # no identifier, no path
    words = windows_rig.why_no_notice(state, owners, 9, now, counts)
    assert "the system's" in words and "after the watch's start" in words
    words = windows_rig.why_no_notice(state, {}, 55, None, None)
    assert "no tree holds it" in words and "no entry" in words and "began not known" in words and "not said" in words
    assert windows_rig.why_no_notice(None, None, 1, None, counts).startswith("the engine's state was not read")
    assert windows_rig.instant("not a time") is None and windows_rig.json_file("no such file here") is None


def test_p46_c5_the_rig_reads_the_run_value_as_the_system_holds_it_whole_and_quoted_and_gone_after_the_uninstall(
        tmp_path):
    """ADR-0015 C-5: the rig's pure parts - the value's command as the install writes it, held whole and quoted, its
    type a text; a reading that failed never read as none. Where the parts read it is held by what they do (P4.6b,
    D-11: test_p46b_...)."""
    import ntpath
    import windows_rig
    from raqib2 import wininstall
    program = "C:\\Program Files\\Raqib2"
    assert (windows_rig.RUN_KEY, windows_rig.RUN_NAME) == (wininstall.RUN_KEY, wininstall.RUN_NAME)
    assert windows_rig.run_command(program, ntpath.join) == wininstall.status_command(program)[0] == (
        '"C:\\Program Files\\Raqib2\\python\\pythonw.exe" "C:\\Program Files\\Raqib2\\app" status --keep')
    here = str(tmp_path / "Raqib2")
    want = windows_rig.run_command(here)
    there = lambda path: True   # noqa: E731
    assert windows_rig.run_value_as_written((want, 1), here, there)
    assert windows_rig.run_value_as_written((want.replace(here, here.upper()), 1), here, there)   # case set aside
    for got in ((want, 2), (want + " ", 1), (want.replace('"', ""), 1), None, "NOT read (PermissionError)", (want,),
                ("%SystemRoot%\\x.exe status --keep", 1)):
        assert not windows_rig.run_value_as_written(got, here, there), got
    assert not windows_rig.run_value_as_written((want, 1), here, lambda path: False)   # its interpreter not there

    class Key:
        def __init__(self, raised=None, got=None):
            self.raised, self.got = raised, got

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class Reg:
        HKEY_LOCAL_MACHINE, KEY_QUERY_VALUE, KEY_WOW64_64KEY = 1, 1, 256

        def __init__(self, raised=None, got=None):
            self.raised, self.got, self.asked = raised, got, []

        def OpenKey(self, root, key, reserved, access):
            self.asked.append((root, key, access))
            return Key()

        def QueryValueEx(self, handle, name):
            if self.raised:
                raise self.raised
            return list(self.got)
    reg = Reg(got=(want, 1))
    assert windows_rig.run_value(winreg=reg) == (want, 1) and reg.asked == [(1, windows_rig.RUN_KEY, 257)]
    assert windows_rig.run_value(winreg=Reg(raised=FileNotFoundError(2, "gone"))) is None
    assert windows_rig.run_value(winreg=Reg(raised=PermissionError(5, "no"))) == "NOT read (PermissionError)"
    assert windows_rig.run_value_words(None) == "not there"


class _Time:
    """The rig's clock for a test: a wait moves it, and no real moment passes."""

    def __init__(self):
        self.t = 0.0

    def monotonic(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds


def _second_part_run(monkeypatch, install_code):
    """The rig's second part run with stand-ins for the system: what it ran and what it read of the value, in order."""
    import windows_rig
    events, values = [], {"now": None}
    program = os.path.join(os.environ.get("ProgramFiles", ""), "Raqib2")

    def run(args, cwd, timeout=120):
        words = " ".join(str(a) for a in args)
        if " agent install " in words + " ":
            events.append("install")
            if install_code == 0:
                values["now"] = (windows_rig.run_command(program), 1)
            return install_code, "", ""
        if " agent uninstall" in words:
            events.append("uninstall --purge" if "--purge" in words else "uninstall")
            values["now"] = None
            return 0, "", ""
        if words.endswith(" status --keep --help"):
            events.append("help: " + " ".join(str(a) for a in args[2:]))
            return 0, "", ""
        return 1, "", ""

    def read():
        events.append("read")
        return values["now"]
    monkeypatch.setattr(windows_rig, "time", _Time())
    monkeypatch.setattr(windows_rig, "run_value", read)
    said = []
    windows_rig.second_part("top", lambda step, words, good: said.append((step, words, good)), run)
    return events, said


def test_p46b_d10_d11_the_rig_reads_the_value_after_the_install_runs_its_command_for_its_help_and_reads_it_gone(
        monkeypatch):
    """ADR-0015 C-5, D-10, D-11: held by what the second part does - after the install the value is read and its own
    command run once with --help; after the uninstall, and at the part's end, read again and gone."""
    events, said = _second_part_run(monkeypatch, 0)
    assert events.index("install") < events.index("read") < events.index("help: status --keep --help")
    after = events.index("uninstall")
    assert events[after + 1] == "read" and events[-2:] == ["uninstall --purge", "read"]
    steps = {step: (words, good) for step, words, good in said}
    (helped,) = [k for k in steps if k.startswith("the start at sign-in's own command, run once")]
    assert steps[helped][1] is True and steps[helped][0].startswith("exit 0")
    gone = [k for k in steps if k.startswith("the start at sign-in, Raqib2Status, ")]
    assert len(gone) == 2 and all(steps[k] == ("not there", True) for k in gone)


def test_p46b_d11_on_every_way_out_of_the_second_part_the_value_is_read_after_its_last_uninstall(monkeypatch):
    events, said = _second_part_run(monkeypatch, 2)   # the install failed
    assert events == ["install", "uninstall --purge", "read"]
    assert said[-1][0] == "the start at sign-in, Raqib2Status, at the part's end: not there" and said[-1][2] is True


def test_p46b_d10_the_value_s_command_is_run_as_its_words_name_or_not_at_all():
    import windows_rig
    data = '"C:\\Program Files\\Raqib2\\python\\pythonw.exe" "C:\\Program Files\\Raqib2\\app" status --keep'
    assert windows_rig.run_argv(data) == ["C:\\Program Files\\Raqib2\\python\\pythonw.exe",
                                          "C:\\Program Files\\Raqib2\\app", "status", "--keep"]
    for other in (data + " x", data.replace('"', ""), None, "", '"a" "b" status'):
        assert windows_rig.run_argv(other) is None, other
    ran = []
    good, words = windows_rig.value_command_ran(lambda a, c, t: ran.append((a, t)) or (0, "", ""), (data, 1), "top")
    assert good and ran == [(windows_rig.run_argv(data) + ["--help"], windows_rig.HELP_BOUND)]
    good, words = windows_rig.value_command_ran(lambda a, c, t: pytest.fail("not run"), None, "top")
    assert not good and words == "not run: the value is not of its form (not there)"
    assert not windows_rig.value_command_ran(lambda a, c, t: (1, "", "a fault"), (data, 1), "top")[0]
