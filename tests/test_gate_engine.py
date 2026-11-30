"""ADR-0006 decision 3 and A-4: check (e) is a function of a reader of the tree's engine, with three answers -
THE TREE'S ENGINE, NOT THE TREE'S ENGINE, NOT KNOWN - and one line of what it does not check."""

import os

import pytest

import gate
from raqib2 import engine

WORDS = gate.Words(engine.REPOSITORY, engine.COMMIT, engine.VERSION)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ELSEWHERE = "a distribution raqib 0.17.0 in /site"


def nothing():
    return []


class Distribution:
    version = "0.17.0"

    def locate_file(self, path):
        return "/site"


def test_the_tree_s_version_and_nothing_beside_it_is_the_tree_s_engine(standin):
    result = gate.check_engine(standin(), WORDS)
    assert result.ok and result.detail == ("THE TREE'S ENGINE: version %s at engine/raqib/, and no other installed "
                                           "beside it" % engine.VERSION)


def test_a_version_not_the_words_is_not_the_tree_s_engine(standin):
    result = gate.check_engine(standin(version="0.19.0"), WORDS)
    assert not result.ok and result.detail.startswith("NOT THE TREE'S ENGINE: ")
    assert "'0.19.0'" in result.detail and "'%s'" % engine.VERSION in result.detail


def test_another_engine_installed_beside_it_is_not_the_tree_s_engine_and_both_are_said(standin):
    result = gate.check_engine(standin(others=[ELSEWHERE]), WORDS)
    assert not result.ok and result.detail == "NOT THE TREE'S ENGINE: another engine is installed beside it: " + ELSEWHERE
    both = gate.check_engine(standin(version="0.1.0", others=[ELSEWHERE]), WORDS)
    assert "'0.1.0'" in both.detail and ELSEWHERE in both.detail


@pytest.mark.parametrize("kwargs, words", [({"version": None}, "the tree holds no engine"),
                                           ({"others": None}, "what this Python has installed cannot be read")])
def test_what_cannot_be_read_is_not_known(standin, kwargs, words):
    result = gate.check_engine(standin(**kwargs), WORDS)
    assert not result.ok and result.detail.startswith("NOT KNOWN: ") and words in result.detail


@pytest.mark.parametrize("kwargs", [{}, {"version": "0.1.0"}, {"version": None}, {"others": None},
                                    {"others": [ELSEWHERE]}])
def test_every_answer_carries_the_line_of_what_it_does_not_check(standin, kwargs):
    assert gate.check_engine(standin(**kwargs), WORDS).unseen == gate.ENGINE_NOT_CHECKED


def test_the_real_reader_reads_the_version_as_text_and_runs_nothing(tmp_path):
    (tmp_path / "engine" / "raqib").mkdir(parents=True)
    (tmp_path / "engine" / "raqib" / "__init__.py").write_text('__version__ = "9.9.9"\nraise SystemExit("ran")\n')
    reader = gate.TreeEngine(str(tmp_path), sites=[], distributions=nothing)
    assert reader.version() == "9.9.9" and reader.others() == []


@pytest.mark.parametrize("text, words", [(None, "the tree holds no engine at engine/raqib/ (FileNotFoundError)"),
                                         ("x = (\n", "engine/raqib/__init__.py cannot be read as Python"),
                                         ("VERSION = '1'\n", "the tree's engine says no version of itself")])
def test_the_real_reader_says_not_known_of_an_engine_it_cannot_read(tmp_path, text, words):
    if text is not None:
        (tmp_path / "engine" / "raqib").mkdir(parents=True)
        (tmp_path / "engine" / "raqib" / "__init__.py").write_text(text)
    result = gate.check_engine(gate.TreeEngine(str(tmp_path), sites=[], distributions=nothing), WORDS)
    assert result.detail == "NOT KNOWN: " + words


def test_the_real_reader_names_an_engine_in_a_folder_this_python_installs_into_and_a_distribution(tmp_path):
    (tmp_path / "raqib").mkdir()
    reader = gate.TreeEngine(ROOT, sites=[str(tmp_path)], distributions=lambda: [Distribution()])
    assert reader.others() == [ELSEWHERE, "a module raqib in %s" % tmp_path]
    assert gate.site_folders() and all(os.path.isabs(folder) for folder in gate.site_folders())


def test_this_tree_and_this_python_are_the_tree_s_engine_and_no_other():
    result = gate._engine(ROOT, None, None)
    assert result.ok, result.detail
    assert gate.read_words(ROOT) == (engine.REPOSITORY, engine.COMMIT, engine.VERSION)
