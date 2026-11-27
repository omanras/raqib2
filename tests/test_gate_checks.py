"""E3: checks (a) to (g) of decision 4, each green on a made-up tree and red on each kind of offence.

The gate reads this file too, so every offending string is built from parts at run time: none is written whole.
"""

import os
import subprocess

import pytest

import gate
from conftest import CLEAN


def dotted(*parts):
    return ".".join(parts)


SCHEME = "https" + "://"
BAD_HOST = dotted("intranet", "corp")
BAD_USER = "some" + "one"
BAD_IPV4 = dotted("10", "1", "2", "3")
VERSION_OF_FOUR = dotted("1", "2", "3", "4")
BAD_IPV6 = ":".join(["fd00", "", "1"])
BAD_MAPPED = ":".join(["", "", "ffff", BAD_IPV4])
BAD_SID = "-".join(["S", "1", "5", "21", "123456789", "234567890", "345678901", "1001"])
KEY = "-" * 5 + "BEGIN %sPRIVATE KEY" + "-" * 5


def tree_with(make_tree, path, text):
    files = dict(CLEAN)
    files[path] = text
    return make_tree(files)


def files_of(root):
    files, result = gate.list_tracked(root)
    assert result.ok, result
    return files


# --- (a) HANDOFF.md is at most 30 lines --------------------------------------------------------------------------
def test_a_green_at_thirty_lines(make_tree):
    root = tree_with(make_tree, "HANDOFF.md", "line\n" * 30)
    result = gate.check_handoff(root, files_of(root))
    assert result.ok and result.detail == "30 lines"


def test_a_red_at_thirty_one_lines(make_tree):
    root = tree_with(make_tree, "HANDOFF.md", "line\n" * 31)
    result = gate.check_handoff(root, files_of(root))
    assert not result.ok
    assert result.offences[0].startswith("HANDOFF.md:31: ")


def test_a_red_when_handoff_is_not_tracked(make_tree):
    files = dict(CLEAN)
    del files["HANDOFF.md"]
    root = make_tree(files)
    result = gate.check_handoff(root, files_of(root))
    assert not result.ok and "not in the tracked tree" in result.detail


# --- (b) every tracked file outside docs/ is ASCII ---------------------------------------------------------------
def test_b_green_with_non_ascii_only_under_docs(make_tree):
    root = make_tree(CLEAN)
    assert gate.check_ascii(root, files_of(root)).ok


@pytest.mark.parametrize("path", ["pkg/mod.py", "tools/docs/x.md", "README.md"])
def test_b_red_on_non_ascii_outside_docs(make_tree, path):
    root = tree_with(make_tree, path, "ascii line\nnot ascii: caf\u00e9\n")
    result = gate.check_ascii(root, files_of(root))
    assert not result.ok
    assert result.offences == ("%s:2: not ASCII (byte 0xc3 at column 15)" % path,)


def test_b_red_on_a_binary_file(make_tree):
    root = tree_with(make_tree, "pkg/blob.bin", b"\x00\x01\xff\n")
    result = gate.check_ascii(root, files_of(root))
    assert not result.ok and result.offences[0].startswith("pkg/blob.bin:1: ")


# --- (c) no real address, host or user's name --------------------------------------------------------------------
GREEN_LINES = [
    "192.0.2.10 198.51.100.7 203.0.113.255",
    "loopback 127.0.0.1 and 127.1.2.3, unspecified 0.0.0.0",
    "2001:db8::1 and [2001:db8:0:1::5] and ::1 and ::",
    "::ffff:192.0.2.1",
    "at 12:34:56 the time",
    "version 1.2.3 and 1.2.3.4.5 and 0.17.0",
    "https://github.com/omanras/raqib and git+https://github.com/omanras/raqib@0123abc",
    "http://localhost:8080/x http://localhost",
    "https://console.example/x https://a.invalid https://b.test http://c.localhost",
    "https://example.com https://www.example.org/x https://example.net.",
    "http://192.0.2.1:8080/ and http://[2001:db8::2]/",
    "file:///etc/hosts and https://{host}/api and https://<host>/ and https://$HOST/",
    "alice@example.com and bob@host.example and git@github.com",
    "/home/user/x /home/alice /Users/bob/x /home/ /Users/",
    "C:\\Users\\user\\x and C:\\\\Users\\\\alice and D:/Users/bob",
    "/home/<name>/x /home/$USER/x /home/{user}/x /home/*/x C:\\Users\\%USERNAME%\\x",
    gate.MADE_UP_SID,
    "S-1-5-18 and S-1-5-32-544 are not a user's",
]

RED_LINES = [
    ("an address " + BAD_IPV4, "an IPv4 address outside"),
    ("version " + VERSION_OF_FOUR, "an IPv4 address outside"),
    ("zeros " + dotted("010", "001", "002", "003"), "an IPv4 address outside"),
    ("v6 " + BAD_IPV6, "an IPv6 address outside"),
    ("mapped " + BAD_MAPPED, "an IPv6 address outside"),
    ("in brackets [" + BAD_IPV6 + "]:8080", "an IPv6 address outside"),
    (SCHEME + BAD_HOST + "/x", "the host of a URL is not a name the gate allows: '%s'" % BAD_HOST),
    (SCHEME + "server/x", "the host of a URL is not a name the gate allows: 'server'"),
    (SCHEME + dotted("example", "com", "corp"), "the host of a URL is not a name"),
    (SCHEME + dotted("api", "github", "com"), "the host of a URL is not a name"),
    (SCHEME + "user" + "@" + "github.com/x", "a URL carries a user before its host"),
    (BAD_USER + "@" + BAD_HOST, "the domain of a mail address is not a name the gate allows"),
    ("/" + "home" + "/" + BAD_USER + "/x", "the name after /home/ is not a placeholder: '%s'" % BAD_USER),
    ("/" + "home" + "/" + "users", "is not a placeholder: 'users'"),
    ("/" + "Users" + "/" + BAD_USER, "the name after /Users/ is not a placeholder"),
    ("C:" + "\\" + "Users" + "\\" + BAD_USER, "is not a placeholder: '%s'" % BAD_USER),
    ("C:" + "\\\\" + "Users" + "\\\\" + BAD_USER, "is not a placeholder: '%s'" % BAD_USER),
    ("c:" + "/" + "users" + "/" + BAD_USER, "is not a placeholder: '%s'" % BAD_USER),
    (BAD_SID, "a security identifier of a user that is not the made-up one"),
]


@pytest.mark.parametrize("line", GREEN_LINES)
def test_c_green_on_names_the_gate_allows(line):
    assert gate.name_offences(line) == []


@pytest.mark.parametrize("line, words", RED_LINES)
def test_c_red_on_each_kind_of_offence(line, words):
    found = gate.name_offences(line)
    assert found and any(words in reason for reason in found), found


def test_c_green_on_a_made_up_tree(make_tree):
    root = tree_with(make_tree, "pkg/more.txt", "\n".join(GREEN_LINES) + "\n")
    result = gate.check_names(root, files_of(root))
    assert result.ok, result.offences
    assert result.unseen == gate.NOT_SEEN_BY_C


@pytest.mark.parametrize("path", ["pkg/notes.txt", "docs/notes.md", "HANDOFF.md"])
@pytest.mark.parametrize("line, words", RED_LINES)
def test_c_red_on_a_made_up_tree_docs_included(make_tree, path, line, words):
    root = tree_with(make_tree, path, "a first line\n" + line + "\n")
    result = gate.check_names(root, files_of(root))
    assert not result.ok
    assert any(offence.startswith(path + ":2: ") and words in offence for offence in result.offences)


def test_c_a_name_in_plain_prose_is_not_seen_and_the_gate_says_so():
    assert gate.name_offences("the host " + BAD_HOST + " in plain prose") == []
    assert "plain prose" in gate.NOT_SEEN_BY_C and "check (c)" in gate.NOT_SEEN_BY_C


# --- (d) no tracked file is, or holds, a private key -------------------------------------------------------------
def test_d_green_on_public_keys_and_certificates(make_tree):
    text = "-" * 5 + "BEGIN PUBLIC KEY" + "-" * 5 + "\n" + "-" * 5 + "BEGIN CERTIFICATE" + "-" * 5 + "\n"
    root = tree_with(make_tree, "pkg/public.pem", text)
    assert gate.check_keys(root, files_of(root)).ok


@pytest.mark.parametrize("kind", ["", "RSA ", "EC ", "OPENSSH ", "ENCRYPTED ", "DSA "])
@pytest.mark.parametrize("path, before", [("pkg/id.pem", ""), ("pkg/conf.py", "x = 1\n"), ("docs/k.md", "a\n")])
def test_d_red_on_a_file_that_is_or_holds_a_private_key(make_tree, kind, path, before):
    root = tree_with(make_tree, path, before + KEY % kind + "\nAAAA\n")
    result = gate.check_keys(root, files_of(root))
    assert not result.ok
    assert result.offences == ("%s:%d: a private key begins here" % (path, before.count("\n") + 1),)


# --- (f) the tests pass ------------------------------------------------------------------------------------------
def test_f_green_with_the_count_said(tmp_path):
    result = gate.check_tests(str(tmp_path), runner=lambda root: (0, "....\n4 passed in 0.02s\n"), pytest_found=True)
    assert result.ok and result.detail == "4 passed in 0.02s"


@pytest.mark.parametrize("code, output, words", [
    (1, "F.\nFAILED tests/test_x.py::test_y - assert 0\n1 failed, 1 passed in 0.1s\n", "the tests do not pass"),
    (5, "\nno tests ran in 0.01s\n", "no test ran"),
    (0, "", "the count of tests passed cannot be read"),
    (2, "ERROR tests/test_x.py\n1 error in 0.1s\n", "the tests do not pass (pytest exit 2)"),
])
def test_f_red_when_the_tests_do_not_pass(tmp_path, code, output, words):
    result = gate.check_tests(str(tmp_path), runner=lambda root: (code, output), pytest_found=True)
    assert not result.ok and words in result.detail


def test_f_red_with_its_words_when_pytest_is_not_installed(tmp_path):
    result = gate.check_tests(str(tmp_path), runner=lambda root: (0, "1 passed"), pytest_found=False)
    assert not result.ok
    assert result.detail == "pytest is not installed for this Python: the tests cannot run here"


def test_f_runs_pytest_for_real_on_a_made_up_tree(make_tree):
    root = make_tree({"tests/test_one.py": "def test_one():\n    assert True\n"}, track=False)
    result = gate.check_tests(root)
    assert result.ok and result.detail.startswith("1 passed"), result


def test_f_runs_pytest_for_real_and_says_a_failure(make_tree):
    root = make_tree({"tests/test_one.py": "def test_one():\n    assert False\n"}, track=False)
    result = gate.check_tests(root)
    assert not result.ok and "1 failed" in result.detail
    assert any("test_one" in offence for offence in result.offences)


# --- (g) the tree read is the tracked tree -----------------------------------------------------------------------
def test_g_green_lists_the_tracked_files_and_only_those(make_tree):
    root = make_tree(CLEAN)
    with open(os.path.join(root, "untracked.txt"), "w") as handle:
        handle.write("not added\n")
    files, result = gate.list_tracked(root)
    assert result.ok and sorted(files) == sorted(CLEAN)
    assert result.detail == "%d files listed by git ls-files" % len(CLEAN)


def test_g_red_when_the_root_is_not_a_git_checkout(make_tree):
    root = make_tree(CLEAN, track=False)
    files, result = gate.list_tracked(root)
    assert files is None and not result.ok
    assert result.detail == "the root given is not a git checkout"


def test_g_red_when_the_root_is_inside_a_checkout_but_not_its_top(make_tree):
    root = make_tree(CLEAN)
    files, result = gate.list_tracked(os.path.join(root, "pkg"))
    assert files is None and "is not its top" in result.detail


def test_g_red_when_the_checkout_tracks_nothing(make_tree):
    root = make_tree({})
    files, result = gate.list_tracked(root)
    assert files is None and result.detail == "git ls-files lists no file"


def test_g_red_when_git_cannot_be_run(make_tree):
    root = make_tree(CLEAN)
    files, result = gate.list_tracked(root, git=os.path.join(root, "no-such-git-program"))
    assert files is None and result.detail.startswith("git cannot be run here")


def test_g_the_tracked_tree_is_read_not_the_folder(make_tree):
    root = make_tree(CLEAN)
    with open(os.path.join(root, "untracked.txt"), "w") as handle:
        handle.write("an address " + BAD_IPV4 + "\n")
    assert gate.check_names(root, files_of(root)).ok
    subprocess.run(["git", "-C", root, "add", "untracked.txt"], check=True, capture_output=True)
    assert not gate.check_names(root, files_of(root)).ok
