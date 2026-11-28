"""E2 of P0.1 and E4 of its fixes: check (e) is a function of a reader of the installed engine, with three answers
and one line of what it does not check (ADR-0001, decision 2; Amendment A, A-5 and A-6)."""

import json
import os

import pytest

import gate
from raqib2 import engine

PIN = gate.Pin(engine.REPOSITORY, engine.COMMIT, engine.VERSION)
OTHER_COMMIT = "0" * 40


def _record(commit):
    return json.dumps({"url": engine.REPOSITORY, "vcs_info": {"vcs": "git", "commit_id": commit}})


def test_both_equal_the_pin_is_the_pinned_engine(standin):
    result = gate.check_engine(standin(), PIN)
    assert result.ok
    assert result.detail.startswith("THE PINNED ENGINE: ")
    assert engine.VERSION in result.detail and engine.COMMIT in result.detail


def test_another_version_is_not_the_pinned_engine_with_both_values(standin):
    result = gate.check_engine(standin(version="0.16.0"), PIN)
    assert not result.ok
    assert result.detail.startswith("NOT THE PINNED ENGINE: ")
    assert "the version differs" in result.detail and "commit" not in result.detail
    assert "'0.16.0'" in result.detail and "'%s'" % engine.VERSION in result.detail


def test_another_commit_is_not_the_pinned_engine_with_both_values(standin):
    result = gate.check_engine(standin(record=_record(OTHER_COMMIT)), PIN)
    assert not result.ok
    assert result.detail.startswith("NOT THE PINNED ENGINE: ")
    assert "the commit differs" in result.detail and "version differs" not in result.detail
    assert OTHER_COMMIT in result.detail and engine.COMMIT in result.detail


@pytest.mark.parametrize("commit", [engine.COMMIT.upper(), engine.COMMIT[:7]])
def test_an_upper_case_or_a_seven_digit_commit_is_not_the_pinned_engine(standin, commit):
    result = gate.check_engine(standin(record=_record(commit)), PIN)
    assert not result.ok
    assert result.detail.startswith("NOT THE PINNED ENGINE: the commit differs: installed '%s'" % commit)


def test_both_differing_says_both(standin):
    result = gate.check_engine(standin(version="0.18.0", record=_record(OTHER_COMMIT)), PIN)
    assert result.detail.startswith("NOT THE PINNED ENGINE: ")
    assert "the version differs" in result.detail and "the commit differs" in result.detail


def test_no_engine_installed_is_not_known(standin):
    result = gate.check_engine(standin(version=None), PIN)
    assert not result.ok
    assert result.detail.startswith("NOT KNOWN: no engine is installed")


@pytest.mark.parametrize("record, words", [
    (None, "holds no direct_url.json"),
    (json.dumps({"url": "file:///src/raqib", "dir_info": {"editable": True}}), "no vcs_info.commit_id"),
    (json.dumps({"url": engine.REPOSITORY, "vcs_info": {"vcs": "git"}}), "no vcs_info.commit_id"),
    ("{not json", "is not JSON"),
    ("[]", "no vcs_info.commit_id"),
])
def test_an_engine_with_no_record_of_its_commit_is_not_known(standin, record, words):
    result = gate.check_engine(standin(record=record), PIN)
    assert not result.ok
    assert result.detail.startswith("NOT KNOWN: the installed engine (version '%s') carries no record of its "
                                    "commit: " % engine.VERSION)
    assert words in result.detail


# --- A-6: one engine, not two ------------------------------------------------------------------------------------
def test_an_engine_imported_from_outside_the_distribution_read_is_not_known(standin):
    elsewhere = os.path.join(os.sep, "elsewhere", "raqib", "__init__.py")
    result = gate.check_engine(standin(location=elsewhere), PIN)
    assert not result.ok
    assert result.detail.startswith("NOT KNOWN: the engine imported is not the one installed: it was imported "
                                    "from %s, which is not a file of the distribution" % elsewhere)


def test_an_engine_whose_module_has_no_file_is_not_known(standin):
    result = gate.check_engine(standin(location=None), PIN)
    assert result.detail.startswith("NOT KNOWN: the engine imported cannot be matched to the one installed: ")


def test_a_distribution_that_lists_no_files_is_not_known(standin):
    result = gate.check_engine(standin(files=None), PIN)
    assert result.detail.startswith("NOT KNOWN: the engine imported cannot be matched to the one installed: ")
    assert "lists no files" in result.detail


def test_the_real_reader_says_not_known_for_a_module_that_is_not_of_the_engine_s_distribution():
    result = gate.check_engine(gate.InstalledEngine(module="json"), PIN)
    assert result.detail.startswith("NOT KNOWN: the engine imported is not the one installed: it was imported "
                                    "from "), result.detail


# --- A-5: a record that cannot be decoded ------------------------------------------------------------------------
class _Undecodable:
    files = []

    def read_text(self, name):
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")


class _UndecodableEngine(gate.InstalledEngine):
    def _distribution(self):
        return _Undecodable()


def test_a_record_that_cannot_be_decoded_is_not_known():
    result = gate.check_engine(_UndecodableEngine(), PIN)
    assert result.detail.startswith("NOT KNOWN: the installed engine (version ")
    assert "cannot be read or decoded (UnicodeDecodeError)" in result.detail


# --- every answer, and the real reader ---------------------------------------------------------------------------
@pytest.mark.parametrize("kwargs", [{}, {"version": "0.1.0"}, {"version": None}, {"record": None},
                                    {"location": "elsewhere.py"}])
def test_every_answer_carries_the_line_of_what_it_does_not_check(standin, kwargs):
    result = gate.check_engine(standin(**kwargs), PIN)
    assert result.unseen == gate.ENGINE_NOT_CHECKED
    assert result.unseen.startswith("not seen: the engine's files against its commit - ")
    assert "the record is pip's word, written at install, and a later hand in the folder is not seen by it" \
        in result.unseen


def test_the_real_reader_says_not_known_when_no_engine_can_be_imported():
    result = gate.check_engine(gate.InstalledEngine(module="raqib_no_such_engine_here"), PIN)
    assert result.detail.startswith("NOT KNOWN: no engine is installed")


def test_the_real_reader_says_not_known_for_an_engine_that_says_no_version():
    result = gate.check_engine(gate.InstalledEngine(module="os"), PIN)
    assert result.detail == "NOT KNOWN: the installed engine says no version of itself"


def test_the_real_reader_says_not_known_when_no_distribution_records_the_engine():
    result = gate.check_engine(gate.InstalledEngine(distribution="raqib-no-such-distribution-here"), PIN)
    assert result.detail.startswith("NOT KNOWN: the installed engine (version ")
    assert "carries no record of its commit" in result.detail


def test_the_real_installed_engine_is_the_pinned_engine():
    result = gate.check_engine(gate.InstalledEngine(), PIN)
    assert result.detail.startswith("THE PINNED ENGINE: "), result.detail
    assert result.ok
