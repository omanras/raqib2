"""Checks (a) to (g) of decision 4 and Amendment A, each green on a made-up tree and red on each kind of offence.

The gate reads this file too, so every offending string is built from parts at run time: none is written whole.
"""

import os

import pytest

import gate
import needs
from conftest import CLEAN, git, track_link


def dotted(*parts):
    return ".".join(parts)


SCHEME = "https" + "://"
AT = "@"
BAD_HOST = dotted("intranet", "corp")
BAD_USER = "some" + "one"
BAD_IPV4 = dotted("10", "1", "2", "3")
VERSION_OF_FOUR = dotted("1", "2", "3", "4")
BAD_IPV6 = ":".join(["fd00", "", "1"])
BAD_MAPPED = ":".join(["", "", "ffff", BAD_IPV4])
BAD_SID = "-".join(["S", "1", "5", "21", "123456789", "234567890", "345678901", "1001"])
BAD_SID_12 = "-".join(["S", "1", "12", "1", "1234567890", "1234567891", "1234567892", "1234567893"])
HOME, USERS = "/" + "home" + "/", "/" + "Users" + "/"
PEM = "-" * 5 + "BEGIN %sPRIVATE KEY%s" + "-" * 5
SSH2 = "-" * 4 + " BEGIN SSH2 %sPRIVATE KEY " + "-" * 4
PUTTY = "PuTTY-User-Key-File-" + "3" + ": ssh-ed25519"


def tree_with(make_tree, path, text):
    files = dict(CLEAN)
    files[path] = text
    return make_tree(files)


def files_of(root):
    entries, result = gate.list_tracked(root)
    assert result.ok, result
    return [path for _mode, path in entries]


# --- (a) HANDOFF.md is at most 30 lines; lines counted one way ---------------------------------------------------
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


def test_lines_are_counted_and_numbered_one_way(make_tree):
    root = tree_with(make_tree, "HANDOFF.md", "one\rtwo\r" + "an address " + BAD_IPV4 + "\r")
    files = files_of(root)
    assert gate.check_handoff(root, files).detail == "1 lines"
    assert any(offence.startswith("HANDOFF.md:1: ") for offence in gate.check_names(root, files).offences)
    root = tree_with(make_tree, "HANDOFF.md", "one\r\ntwo\r\nlast with no newline")
    assert gate.check_handoff(root, files_of(root)).detail == "3 lines"


# --- (b) every tracked file outside docs/ is ASCII, its path included -------------------------------------------
def test_b_green_with_non_ascii_only_under_docs(make_tree):
    files = dict(CLEAN)
    files["docs/caf\u00e9.md"] = "a note\n"
    root = make_tree(files)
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


def test_b_red_on_a_path_that_is_not_ascii(make_tree):
    root = tree_with(make_tree, "pkg/caf\u00e9.txt", "ascii\n")
    result = gate.check_ascii(root, files_of(root))
    assert result.offences == ("pkg/caf\u00e9.txt: its path is not ASCII",)


# --- (c) no real address, host or user's name --------------------------------------------------------------------
GREEN_LINES = [
    "192.0.2.10 198.51.100.7 203.0.113.255",
    "loopback 127.0.0.1 and 127.1.2.3, unspecified 0.0.0.0",
    "255.255.255.255 255.0.0.0 255.255.0.0 255.255.255.0 and 169.254.169.254",
    "2001:db8::1 and [2001:db8:0:1::5] and ::1 and :: and key:2001:db8::7: and ::ffff:192.0.2.1",
    "slices x[1::2] x[a::2] x[::2] x[1::] x[::-1] and std::vector and a::b",
    "at 12:34:56 the time; a MAC 00:1a:2b:3c:4d:5e",
    "version 1.2.3 and 1.2.3.4.5 and 0.17.0",
    "https://github.com/omanras/raqib and git+https://github.com/omanras/raqib@0123abc",
    "http://localhost:8080/x http://localhost http://localhost:{port}/x",
    "https://console.example/x https://a.invalid https://b.test http://c.localhost",
    "https://example.com https://www.example.org/x https://example.net. <https://github.com>",
    "http://192.0.2.1:8080/ and http://[2001:db8::2]/",
    "file:///etc/hosts and https://{host}/api and https://<host>/ and https://$HOST/ and https://${HOST}/",
    "https://%HOST%/x and https://*/x and https://{tenant}.example.com/x and https://*.example.org/",
    "alice@example.com and bob@host.example and git@github.com",
    "/home/user/x /home/alice /Users/bob/x /home/ /Users/ /Users/Shared/x /home/linuxbrew/.linuxbrew",
    "C:\\Users\\user\\x and C:\\\\Users\\\\alice and D:/Users/bob",
    "C:\\Users\\USER and C:\\Users\\Public and c:\\users\\default and C:\\Users\\PUBLIC\\Desktop",
    "/home/<name>/x /home/$USER/x /home/{user}/x /home/*/x C:\\Users\\%USERNAME%\\x",
    gate.MADE_UP_SID,
    "S-1-5-18 and S-1-5-32-544 are not a user's",
]

RED_LINES = [
    ("an address " + BAD_IPV4, "an IPv4 address outside"),
    ("version " + VERSION_OF_FOUR, "an IPv4 address outside"),
    ("zeros " + dotted("010", "001", "002", "003"), "an IPv4 address outside"),
    ("a mask not of whole bytes " + dotted("255", "255", "255", "128"), "an IPv4 address outside"),
    ("link-local " + dotted("169", "254", "1", "1"), "an IPv4 address outside"),
    ("v6 " + BAD_IPV6, "an IPv6 address outside"),
    ("mapped " + BAD_MAPPED, "an IPv6 address outside"),
    ("in brackets [" + BAD_IPV6 + "]:8080", "an IPv6 address outside"),
    ("after a key's colon key:" + BAD_IPV6, "an IPv6 address outside"),
    ("followed by a colon " + BAD_IPV6 + ":", "an IPv6 address outside"),
    ("glued to a word addr" + BAD_IPV6, "an IPv6 address outside"),
    ("eight groups " + ":".join(["a", "b", "c", "d", "e", "f", "1", "2"]), "an IPv6 address outside"),
    (SCHEME + BAD_HOST + "/x", "the host of a URL is not a name the gate allows: '%s'" % BAD_HOST),
    (SCHEME + "server/x", "the host of a URL is not a name the gate allows: 'server'"),
    (SCHEME + dotted("example", "com", "corp"), "the host of a URL is not a name"),
    (SCHEME + dotted("api", "github", "com"), "the host of a URL is not a name"),
    (SCHEME + "user" + AT + "github.com/x", "a URL carries a user before its host"),
    (BAD_USER + AT + BAD_HOST, "the domain of a mail address is not a name the gate allows"),
    (HOME + BAD_USER + "/x", "the name after /home/ is not a placeholder: '%s'" % BAD_USER),
    (HOME + "users", "is not a placeholder: 'users'"),
    (HOME + "User", "is not a placeholder: 'User'"),
    (USERS + BAD_USER, "the name after /Users/ is not a placeholder"),
    ("C:" + "\\" + "Users" + "\\" + BAD_USER, "is not a placeholder: '%s'" % BAD_USER),
    ("C:" + "\\\\" + "Users" + "\\\\" + BAD_USER, "is not a placeholder: '%s'" % BAD_USER),
    ("c:" + "/" + "users" + "/" + BAD_USER.upper(), "is not a placeholder: '%s'" % BAD_USER.upper()),
    (BAD_SID, "a security identifier of a user that is not the made-up one"),
    (BAD_SID_12, "a security identifier of a user that is not the made-up one"),
]

# A-2: a URL's host. Red: a variable before a real domain, a real domain before a variable port, a host before a
# brace or an angle bracket, an at-sign behind a variable.
URL_RED = [
    SCHEME + "{sub}." + BAD_HOST + "/x",
    SCHEME + "$SUB." + BAD_HOST + "/x",
    SCHEME + "*." + BAD_HOST,
    SCHEME + BAD_HOST + ":{port}/x",
    SCHEME + BAD_HOST + ":$PORT",
    SCHEME + BAD_HOST + "{path}",
    SCHEME + BAD_HOST + "<path>",
    SCHEME + dotted("intranet", "{tld}"),
]
URL_AT_RED = [
    SCHEME + "{user}" + AT + "github.com/x",
    SCHEME + "<token>" + AT + "console.example/x",
    SCHEME + "$TOKEN" + AT + "github.com",
    SCHEME + "{user}:{password}" + AT + "{host}/x",
]


@pytest.mark.parametrize("line", GREEN_LINES)
def test_c_green_on_names_the_gate_allows(line):
    assert gate.name_offences(line) == []


@pytest.mark.parametrize("line, words", RED_LINES)
def test_c_red_on_each_kind_of_offence(line, words):
    found = gate.name_offences(line)
    assert found and any(words in reason for reason in found), found


@pytest.mark.parametrize("line", URL_RED)
def test_c_red_on_a_real_host_beside_a_variable(line):
    found = gate.name_offences(line)
    assert [reason for reason in found if reason.startswith("the host of a URL is not a name")], found


@pytest.mark.parametrize("line", URL_AT_RED)
def test_c_red_on_an_at_sign_whatever_stands_before_it(line):
    assert "a URL carries a user before its host" in gate.name_offences(line)


def test_c_a_url_is_not_read_by_the_folder_rule():
    assert gate.name_offences(SCHEME + "console.example/scim/v2" + USERS + BAD_USER) == []
    assert gate.name_offences(SCHEME + "{host}" + HOME + BAD_USER + "/x") == []
    assert gate.name_offences("<" + SCHEME + "github.com" + USERS + BAD_USER + ">") == []


def test_c_a_variable_before_a_real_looking_domain_is_red_and_its_path_is_not_read_as_a_folder():
    found = gate.name_offences(SCHEME + "{tenant}." + BAD_HOST + USERS + BAD_USER)
    assert found == ["the host of a URL is not a name the gate allows: '%s'" % ("variable." + BAD_HOST)]


def test_c_a_path_beside_a_url_on_the_same_line_is_still_read():
    found = gate.name_offences(SCHEME + "github.com/x and " + HOME + BAD_USER + "/x")
    assert found == ["the name after /home/ is not a placeholder: '%s'" % BAD_USER]


def test_c_green_on_a_made_up_tree(make_tree):
    root = tree_with(make_tree, "pkg/more.txt", "\n".join(GREEN_LINES) + "\n")
    result = gate.check_names(root, files_of(root))
    assert result.ok, result.offences


@pytest.mark.parametrize("path", ["pkg/notes.txt", "docs/notes.md", "HANDOFF.md"])
@pytest.mark.parametrize("line, words", RED_LINES)
def test_c_red_on_a_made_up_tree_docs_included(make_tree, path, line, words):
    root = tree_with(make_tree, path, "a first line\n" + line + "\n")
    result = gate.check_names(root, files_of(root))
    assert not result.ok
    assert any(offence.startswith(path + ":2: ") and words in offence for offence in result.offences)


def test_c_reads_each_tracked_path_as_a_line_of_text(make_tree):
    path = "pkg/at-" + BAD_IPV4 + ".txt"
    root = tree_with(make_tree, path, "nothing here\n")
    result = gate.check_names(root, files_of(root))
    assert result.offences == ("%s: in its path: an IPv4 address outside the documentation ranges: '%s'"
                               % (path, BAD_IPV4),)


@pytest.mark.parametrize("path, data, why", [
    ("docs/log.txt", ("a log of " + BAD_HOST + "\n").encode("utf-16"), "it holds a zero byte"),
    ("pkg/data.bin", b"\xff\xfe\xfd not text\n", "it is not UTF-8"),
])
def test_c_red_on_a_file_that_is_not_text(make_tree, path, data, why):
    root = tree_with(make_tree, path, data)
    result = gate.check_names(root, files_of(root))
    assert result.offences == ("%s: not read as text (%s): its names were not seen" % (path, why),)


def test_c_the_list_of_files_that_must_not_be_text_is_there_and_empty():
    assert gate.NOT_TEXT_FILES == {}


def test_c_a_file_on_the_list_of_files_that_must_not_be_text_is_not_an_offence(make_tree, monkeypatch):
    monkeypatch.setitem(gate.NOT_TEXT_FILES, "pkg/logo.png", "an image of a made-up tree's own")
    root = tree_with(make_tree, "pkg/logo.png", b"\x89PNG\r\n\x1a\n\x00\x00")
    assert gate.check_names(root, files_of(root)).ok


# --- (d) no tracked file is, or holds, a private key -------------------------------------------------------------
def test_d_green_on_public_keys_certificates_and_an_elided_form(make_tree):
    text = "\n".join([
        "-" * 5 + "BEGIN PUBLIC KEY" + "-" * 5,
        "-" * 5 + "BEGIN CERTIFICATE" + "-" * 5,
        "-" * 5 + "BEGIN PGP PUBLIC KEY BLOCK" + "-" * 5,
        "-" * 4 + " BEGIN SSH2 PUBLIC KEY " + "-" * 4,
        "-" * 5 + "BEGIN ... PRIVATE KEY" + "-" * 5,
        "PuTTY-User-Key-File-<n>: is how the first line of such a file starts",
    ]) + "\n"
    root = tree_with(make_tree, "pkg/public.pem", text)
    assert gate.check_keys(root, files_of(root)).ok


KEY_LINES = [
    PEM % ("", ""), PEM % ("RSA ", ""), PEM % ("EC ", ""), PEM % ("OPENSSH ", ""), PEM % ("ENCRYPTED ", ""),
    PEM % ("DSA ", ""), PEM % ("PGP ", " BLOCK"), SSH2 % "", SSH2 % "ENCRYPTED ", PUTTY,
]


@pytest.mark.parametrize("key", KEY_LINES)
@pytest.mark.parametrize("path, before", [("pkg/id.txt", ""), ("pkg/conf.py", "x = 1\n"), ("docs/k.md", "a\n")])
def test_d_red_on_a_file_that_is_or_holds_a_private_key(make_tree, key, path, before):
    root = tree_with(make_tree, path, before + key + "\nAAAA\n")
    result = gate.check_keys(root, files_of(root))
    assert not result.ok
    assert result.offences == ("%s:%d: a private key begins here" % (path, before.count("\n") + 1),)


@pytest.mark.parametrize("suffix", [".key", ".p12", ".pfx", ".ppk", ".jks", ".keystore", ".KEY"])
def test_d_red_on_a_file_named_as_a_key_store(make_tree, suffix):
    root = tree_with(make_tree, "pkg/server" + suffix, "not a key, but named as a store of one\n")
    result = gate.check_keys(root, files_of(root))
    assert result.offences == ("pkg/server%s: named as a key store (%s)" % (suffix, suffix.lower()),)


# --- (f) the tests pass ------------------------------------------------------------------------------------------
def test_f_green_with_the_count_said(tmp_path):
    result = gate.check_tests(str(tmp_path), runner=lambda root: (0, "....\n4 passed in 0.02s\n"), pytest_found=True)
    assert result.ok and result.detail == "4 passed in 0.02s"
    assert result.skips == gate.SKIPPED_NONE and result.skips.endswith(" (ADR-0028 A-1): none")   # said


SLOW = ("..F\n=== FAILURES ===\n=== slowest 2 durations ===\n"
        "9.00s call tests/test_planted.py::test_its_own_print\n"
        "=== warnings summary ===\n8.00s call tests/test_planted.py::test_past_the_part\n"
        "============================= slowest 20 durations =============================\n"
        "123.45s call     tests/test_a.py::test_long[made-up-one a space]\n"
        "1.02s setup    tests/test_b.py::test_b\n"
        "\n(4 durations < 0.005s hidden.  Use -vv to show these durations.)\n"
        "=== short test summary info ===\n7.00s call     tests/test_planted.py::test_after\n")


def test_f_the_slowest_tests_are_read_from_pytest_s_own_part_of_them_green_or_not_and_judge_nothing(
        tmp_path, monkeypatch):
    """ADR-0028 G-1: the last such part, to the next head; the databases' address in a test's name is masked."""
    monkeypatch.setenv(gate.DATABASES, "made-up-one")
    said = (gate.SLOWEST_SAID + "123.45s call tests/test_a.py::test_long[%s a space]; 1.02s setup "
            "tests/test_b.py::test_b" % gate.DATABASES_WORD)
    result = f_of(tmp_path, SLOW + "4 passed in 200.00s (0:03:20)\n")
    assert result.ok and result.slowest == said and result.detail == "4 passed in 200.00s (0:03:20)"
    assert result.skips == gate.SKIPPED_NONE and result.offences == ()
    result = f_of(tmp_path, SLOW + "1 failed, 3 passed in 200.00s\n", code=1)
    assert not result.ok and result.slowest == said
    assert result.detail.startswith("not every test passed - 1 failed; ")


def test_f_green_with_warnings_beside_passed(tmp_path):
    result = gate.check_tests(str(tmp_path), runner=lambda root: (0, "4 passed, 2 warnings in 0.1s\n"),
                              pytest_found=True)
    assert result.ok


@pytest.mark.parametrize("code, summary, said", [
    (1, "1 failed, 3 passed in 0.1s", "1 failed"),
    (1, "3 passed, 1 error in 0.1s", "1 error"),
    (1, "3 passed, 2 errors in 0.1s", "2 errors"),
    (0, "3 passed, 1 skipped in 0.1s", "1 skipped"),
    (0, "3 passed, 1 xfailed in 0.1s", "1 xfailed"),
    (0, "3 passed, 1 xpassed in 0.1s", "1 xpassed"),
    (0, "3 passed, 2 deselected in 0.1s", "2 deselected"),
    (0, "4 skipped in 0.1s", "4 skipped"),
])
def test_f_red_on_each_outcome_beside_passed_said_with_its_count(tmp_path, code, summary, said):
    result = gate.check_tests(str(tmp_path), runner=lambda root: (code, "..s\n" + summary + "\n"), pytest_found=True)
    assert not result.ok
    assert result.detail.startswith("not every test passed - %s; a test that did not run is not a test that "
                                    "passed" % said), result.detail


# ADR-0028 A-1: a skip taken for what this machine lacks, by a fixed reason and the gate's own look
ZONES, OWNERS = needs.NO_ZONES, needs.NO_OWNERS
SKIPPED_BOTH = ("..s\n=== short test summary info ===\nSKIPPED [2] tests/test_a.py:12: %s\n"
                "SKIPPED [1] tests\\test_b.py:7: %s\nSKIPPED [1] tests/test_c.py: %s\n"
                % (ZONES, OWNERS, ZONES))


def holding(monkeypatch, zones, owners):
    """The gate's two looks answering as on a machine that holds zones, or owners, or not."""
    monkeypatch.setattr(gate, "SKIPS", ((ZONES, lambda: zones), (OWNERS, lambda: owners)))


def f_of(tmp_path, output, code=0):
    return gate.check_tests(str(tmp_path), runner=lambda root: (code, output), pytest_found=True)


def test_f_takes_a_skip_by_a_fixed_reason_where_the_gate_finds_the_thing_lacking_and_says_the_count_by_reason(
        tmp_path, monkeypatch):
    holding(monkeypatch, False, False)
    result = f_of(tmp_path, SKIPPED_BOTH + "9 passed, 4 skipped, 1 warning in 0.1s\n")
    assert result.ok and result.offences == () and result.detail == "9 passed, 4 skipped, 1 warning in 0.1s"
    assert result.skips == (
        "not seen: 4 of this repository's own tests, skipped for what this machine lacks, as the gate's own "
        "look finds it (ADR-0028 A-1): 3 - %s; 1 - %s" % (ZONES, OWNERS))


@pytest.mark.parametrize("zones, owners, refused", [(True, False, 2), (False, True, 1), (True, True, 3)])
def test_f_red_where_the_gate_s_own_look_finds_what_the_reason_says_is_lacking(tmp_path, monkeypatch, zones,
                                                                               owners, refused):
    holding(monkeypatch, zones, owners)
    result = f_of(tmp_path, SKIPPED_BOTH + "9 passed, 4 skipped in 0.1s\n")
    assert not result.ok and result.detail.startswith("not every test passed - 4 skipped; a test that did not ")
    assert len(result.offences) == refused and all(
        line.startswith("SKIPPED [") and line.endswith(
            " - the gate's own look finds that this machine holds it (ADR-0028 A-1)")
        for line in result.offences)


@pytest.mark.parametrize("reason", ["not today", ZONES + " and more", "more: " + ZONES, ZONES[:-1],
                                    "unconditional skip",
                                    "could not import 'fcntl': No module named 'fcntl'"])
def test_f_red_on_a_skip_by_any_other_reason_named_beside_one_that_is_taken(tmp_path, monkeypatch, reason):
    holding(monkeypatch, False, False)
    line = "SKIPPED [1] tests/test_d.py:3: %s" % reason
    result = f_of(tmp_path, SKIPPED_BOTH + line + "\n9 passed, 5 skipped in 0.1s\n")
    assert not result.ok and result.detail.startswith("not every test passed - 5 skipped; ")
    assert result.offences == (line + " - not one of the gate's fixed reasons (ADR-0028 A-1)",)


@pytest.mark.parametrize("last, count", [("9 passed, 5 skipped", 5), ("9 passed, 3 skipped", 3),
                                         ("9 passed", 0)])
def test_f_red_where_the_skips_named_do_not_come_to_the_count(tmp_path, monkeypatch, last, count):
    holding(monkeypatch, False, False)
    result = f_of(tmp_path, SKIPPED_BOTH + last + " in 0.1s\n")
    assert not result.ok and "not every test passed - " in result.detail
    assert result.offences == ("%d skipped, and 4 named with a reason (ADR-0028 A-1)" % count,)


def test_f_red_where_every_test_was_skipped_and_where_one_failed_beside_skips_that_are_taken(tmp_path,
                                                                                             monkeypatch):
    holding(monkeypatch, False, False)
    result = f_of(tmp_path, SKIPPED_BOTH + "4 skipped in 0.1s\n")
    assert not result.ok and result.detail.startswith("not every test passed - 4 skipped; ")
    failed = "FAILED tests/test_e.py::test_e - assert 0"
    result = f_of(tmp_path, SKIPPED_BOTH + failed + "\n1 failed, 9 passed, 4 skipped in 0.1s\n", code=1)
    assert not result.ok and result.detail.startswith("not every test passed - 1 failed; ")
    assert result.offences == (failed,) and result.skips.startswith("not seen: 4 of ")


def test_f_the_gate_s_reasons_are_the_ones_the_tests_give_word_for_word_and_no_other():
    assert [reason for reason, _look in gate.SKIPS] == [needs.NO_ZONES, needs.NO_OWNERS]
    assert [mark.kwargs["reason"] for mark in (needs.zones, needs.owners)] == [needs.NO_ZONES, needs.NO_OWNERS]
    assert [look for _reason, look in gate.SKIPS] == [gate.holds_zones, gate.holds_owners]


def test_f_the_gate_s_own_look_at_the_machine(tmp_path, monkeypatch):
    """Zones held where this Python finds any, or where a folder it was built to look in holds one, whatever the
    environment tells it; on the machine of this run the gate's looks and the tests' marks agree."""
    assert gate.holds_zones() is needs.ZONES and gate.holds_owners() is hasattr(os, "geteuid")
    monkeypatch.setattr(gate.zoneinfo, "available_timezones", set)   # as with PYTHONTZPATH set to nothing
    empty, held = tmp_path / "empty", tmp_path / "zones"
    empty.mkdir(), (held / "Etc").mkdir(parents=True)
    (held / "Etc" / "UTC").write_bytes(b"TZif")
    assert gate.holds_zones(str(empty)) is False and gate.holds_zones("") is False
    assert gate.holds_zones(os.pathsep.join([str(empty), str(held)])) is True
    monkeypatch.setattr(gate.zoneinfo, "available_timezones", lambda: {"UTC"})
    assert gate.holds_zones("") is True


@pytest.mark.parametrize("code, output, words", [
    (1, "F.\nFAILED tests/test_x.py::test_y - assert 0\n1 failed, 1 passed in 0.1s\n", "not every test passed"),
    (5, "\nno tests ran in 0.01s\n", "no test ran"),
    (0, "", "the count of tests passed cannot be read"),
    (2, "interrupted\n", "the tests do not pass (pytest exit 2)"),
])
def test_f_red_when_the_tests_do_not_pass(tmp_path, code, output, words):
    result = gate.check_tests(str(tmp_path), runner=lambda root: (code, output), pytest_found=True)
    assert not result.ok and words in result.detail


def test_f_red_with_its_words_when_pytest_is_not_installed(tmp_path):
    result = gate.check_tests(str(tmp_path), runner=lambda root: (0, "1 passed"), pytest_found=False)
    assert not result.ok
    assert result.detail == "pytest is not installed for this Python: the tests cannot run here"


def test_f_runs_pytest_for_real_without_pytest_addopts_and_writes_no_bytecode(make_tree, monkeypatch):
    root = make_tree({"tests/test_one.py": "def test_one():\n    assert True\n"}, track=False)
    monkeypatch.setenv("PYTEST_ADDOPTS", "-k nothing_is_named_so")
    monkeypatch.setenv("PYTEST_PLUGINS", "no_such_plugin_here")
    result = gate.check_tests(root)
    assert result.ok and result.detail.startswith("1 passed"), result
    assert not os.path.exists(os.path.join(root, "tests", "__pycache__"))


def test_f_runs_pytest_for_real_and_says_a_failure(make_tree):
    root = make_tree({"tests/test_one.py": "def test_one():\n    assert False\n"}, track=False)
    result = gate.check_tests(root)
    assert not result.ok and "1 failed" in result.detail
    assert any("test_one" in offence for offence in result.offences)


def test_f_reads_the_count_from_standard_output_alone(make_tree):
    says_passed_on_stderr = "import sys\n\ndef pytest_unconfigure():\n    sys.stderr.write('9 passed\\n')\n"
    root = make_tree({"tests/test_one.py": "def test_one():\n    assert False\n",
                      "conftest.py": says_passed_on_stderr}, track=False)
    result = gate.check_tests(root)
    assert not result.ok and "1 failed" in result.detail


# --- (g) the tree read is the tracked tree -----------------------------------------------------------------------
def test_g_green_lists_the_tracked_files_and_only_those(make_tree):
    root = make_tree(CLEAN)
    with open(os.path.join(root, "untracked.txt"), "w") as handle:
        handle.write("not added\n")
    entries, result = gate.list_tracked(root)
    assert result.ok and sorted(path for _mode, path in entries) == sorted(CLEAN)
    assert result.detail == "%d files listed by git ls-files" % len(CLEAN)


def test_g_red_with_git_s_own_words_when_the_root_is_not_a_git_checkout(make_tree):
    root = make_tree(CLEAN, track=False)
    entries, result = gate.list_tracked(root)
    assert entries is None and not result.ok
    prefix = "the root given is not a git checkout git will read: git says: "
    assert result.detail.startswith(prefix) and result.detail != prefix + "nothing", result.detail


def test_g_red_when_the_root_is_inside_a_checkout_but_not_its_top(make_tree):
    root = make_tree(CLEAN)
    entries, result = gate.list_tracked(os.path.join(root, "pkg"))
    assert entries is None and "is not its top" in result.detail


def test_g_red_when_the_checkout_tracks_nothing(make_tree):
    root = make_tree({})
    entries, result = gate.list_tracked(root)
    assert entries is None and result.detail == "git ls-files lists no file"


def test_g_red_when_git_cannot_be_run(make_tree):
    root = make_tree(CLEAN)
    entries, result = gate.list_tracked(root, git=os.path.join(root, "no-such-git-program"))
    assert entries is None and result.detail.startswith("git cannot be run here")


def test_g_red_on_a_tracked_symbolic_link_as_git_records_it(make_tree):
    root = make_tree(CLEAN)
    track_link(root, "pkg/link", "mod.py")
    entries, result = gate.list_tracked(root)
    assert ("120000", "pkg/link") in entries
    assert not result.ok and result.detail == "%d files listed by git ls-files, 1 of them symbolic links" % (
        len(CLEAN) + 1)
    assert result.offences == ("pkg/link: a symbolic link, refused: the gate does not follow it, and a link is not "
                               "the same thing on every system",)
    files = [path for _mode, path in entries]
    for check in (gate.check_ascii, gate.check_names, gate.check_keys):
        assert check(root, files, frozenset(["pkg/link"])).ok


def test_g_judges_the_modes_git_says_of_each_path():
    output = b"100644 " + b"a" * 40 + b" 0\tpkg/a.py\x00120000 " + b"b" * 40 + b" 0\tpkg/link\x00"
    entries = gate.parse_ls_files(output)
    assert entries == [("100644", "pkg/a.py"), ("120000", "pkg/link")]
    _entries, result = gate.judge_tracked(entries)
    assert not result.ok and result.offences[0].startswith("pkg/link: a symbolic link, refused")
    _entries, result = gate.judge_tracked(entries[:1])
    assert result.ok


def test_g_the_tracked_tree_is_read_not_the_folder(make_tree):
    root = make_tree(CLEAN)
    with open(os.path.join(root, "untracked.txt"), "w") as handle:
        handle.write("an address " + BAD_IPV4 + "\n")
    assert gate.check_names(root, files_of(root)).ok
    git("-C", root, "add", "untracked.txt")
    assert not gate.check_names(root, files_of(root)).ok


def test_b1_a_host_that_is_wholly_one_variable_passes_whatever_port_stands_after_it(tmp_path):
    """ADR-0001 B-1: a template of ours with a host variable and a port (a variable or written) names nothing; a
    variable under a real-looking domain is still refused."""
    scheme = "https" + ":" + "//"
    green = [scheme + "{host}:{port}/enrol", scheme + "{host}:8443/enrol", scheme + "$HOST:$PORT/x",
             scheme + "<server>:<port>/x"]
    for line in green:
        assert gate.name_offences(line) == [], line
    bad = scheme + "{tenant}." + ".".join(["intranet", "corp"]) + ":{port}/x"
    assert any("not a name the gate allows" in said for said in gate.name_offences(bad)), bad


def test_c_knows_the_short_named_list_of_schemes_whose_first_part_is_no_host():
    # ADR-0008 A-8: an authenticator's address is read whole; a host in any other scheme is still held to the rule
    assert gate.NOT_HOSTS == ("otpauth",)
    assert gate.name_offences("otpauth" + "://totp/Raqib%202%3Aop%40provider?secret=ABCDEFGHIJKLMNOP") == []
    assert gate.name_offences("https" + "://totp/Raqib") != []
