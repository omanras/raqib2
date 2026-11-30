"""Raqib 2, ADR-0006 decision 4 and Amendment B-5 (changes of the repository the engine was brought into, not of its
base): the record of rounds is kept within a bound (--record-most, from 64 KiB): past it the record is turned over
once - the full file becomes the one older file, rounds.jsonl.1, replacing the one before - so that at most twice the
bound lies on the disk; each turning is said in a note (and so in an event) with what was dropped, its first and its
last round; the reader of the record at the start holds across a turning and across a fault. No live host is read.

The tests turn records of a few kB: the floor of the bound (host.RECORD_LEAST, the one named place) is set below
them here; one test holds the real floor."""
import io
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from raqib import cli, discover, eventlog, host, notify  # noqa: E402
from raqib.rules import engine as rules_engine, fixturegen  # noqa: E402

sys.path.insert(0, str(ROOT / "tests" / "fixtures" / "host"))
import make as host_fixtures  # noqa: E402

CATALOG = discover.load_catalog(discover.CATALOG)
RULES = rules_engine.load_catalog(ROOT / "raqib" / "rules" / "catalog")
TURNED = "the record of rounds was turned over"
REAL_LEAST = host.RECORD_LEAST


@pytest.fixture(autouse=True)
def small_floor(monkeypatch):
    monkeypatch.setattr(host, "RECORD_LEAST", 1)


def watch_of(home, most=None):
    def reader():
        return host_fixtures.inventory("linux", CATALOG)   # the discover fixtures' inventory: lines with seqs
    clock = host.FixtureClock()
    notifier = notify.Notifier(host.HOST, enabled=False, reason="fixture", host=True)
    w = host.HostWatch(reader, CATALOG, RULES, notifier, every=10, out=io.StringIO(), err=io.StringIO(), clock=clock,
                       wall=lambda: fixturegen.WALL0 + clock.t, home=str(home), platform="test", run="fixture-run",
                       sysmon=lambda: (False, "fixture: no Sysmon"), record_most=most)
    return w, clock


def rounds(w, clock, n):
    for _ in range(n):
        w.tick(wait=30)
        clock.t += 10


def records(path):
    if not os.path.exists(path):
        return []
    return [json.loads(x) for x in Path(path).read_text(encoding="ascii").splitlines()]


def bound(tmp_path):
    """Twice the largest round line of a watch like the tests' (so each file holds two lines or more)."""
    w, clock = watch_of(tmp_path / "measure", most=10 ** 9)
    rounds(w, clock, 4)
    w.finish()
    return 2 * max(len(x) + 1 for x in Path(w.rounds_path).read_bytes().split(b"\n") if x)


def kinds(w):
    return [h["kind"] for h in w.holes]


def turned(tmp_path, n=7):
    most = bound(tmp_path)
    w, clock = watch_of(tmp_path / "home", most=most)
    rounds(w, clock, n)
    w.finish()
    assert w.record_turned and w.seq > 0
    return w, most


def test_the_default_bound_is_32_mib_and_a_bound_below_64_kib_or_not_a_whole_number_is_refused(tmp_path,
                                                                                               monkeypatch):
    monkeypatch.setattr(host, "RECORD_LEAST", REAL_LEAST)
    assert host.RECORD_MOST == 32 * 1024 * 1024 and REAL_LEAST == 64 * 1024 and host.OLDER_SUFFIX == ".1"
    assert watch_of(tmp_path / "a")[0].record_most == host.RECORD_MOST
    assert watch_of(tmp_path / "b", most=REAL_LEAST)[0].record_most == REAL_LEAST
    for most in (REAL_LEAST - 1, 1, 0, -1, 1.5, True, "65536"):
        with pytest.raises(host.HostError, match="--record-most"):
            watch_of(tmp_path / "c", most=most)


def test_past_its_bound_the_record_is_turned_over_once_and_at_most_twice_the_bound_lies_on_the_disk(tmp_path):
    most = bound(tmp_path)
    w, clock = watch_of(tmp_path / "home", most=most)
    for _ in range(12):
        rounds(w, clock, 1)
        older = w.rounds_path + host.OLDER_SUFFIX
        sizes = [os.path.getsize(p) for p in (w.rounds_path, older) if os.path.exists(p)]
        assert all(size <= most for size in sizes) and sum(sizes) <= 2 * most
    w.finish()
    assert w.record_turned >= 3 and "rounds-unturned" not in kinds(w)   # a turning made is not a hole
    kept = records(w.rounds_path + host.OLDER_SUFFIX) + records(w.rounds_path)
    numbers = [r["round"] for r in kept]
    assert numbers == list(range(numbers[0], 13)) and numbers[0] > 1   # what lies on the disk runs whole to the last
    assert w.seq > 0 and kept[-1]["last_seq"] == w.seq


def test_each_turning_is_said_in_a_note_an_event_the_state_and_the_report_with_what_was_dropped(tmp_path):
    most = bound(tmp_path)
    w, clock = watch_of(tmp_path / "home", most=most)
    rounds(w, clock, 12)
    w.finish()
    notes = [n for n in w.notes if n.startswith(TURNED)]
    assert len(notes) == w.record_turned >= 3
    assert notes[0].endswith("dropped: nothing, there was no older file")
    first_kept = (records(w.rounds_path + host.OLDER_SUFFIX) + records(w.rounds_path))[0]["round"]
    assert "to run fixture-run round %d (seq " % (first_kept - 1) in notes[-1].partition("dropped: ")[2]
    assert "from run fixture-run round 1 (seq " in notes[1].partition("dropped: ")[2]
    assert all("past its bound of %d" % most in n and w.rounds_path + host.OLDER_SUFFIX in n for n in notes)
    state = json.loads(Path(w.state_path).read_text(encoding="ascii"))
    assert state["record"]["turned"] == w.record_turned and state["record"]["most_bytes"] == most
    assert state["record"]["older"] == w.rounds_path + host.OLDER_SUFFIX and state["record"]["turns"]
    assert state["record"]["bytes"] == os.path.getsize(w.rounds_path)
    events = [json.loads(x) for x in Path(w.dir, eventlog.NAME).read_text(encoding="ascii").splitlines()]
    assert len([e for e in events if e.get("kind") == "note" and TURNED in json.dumps(e)]) == w.record_turned
    assert "record turned over %d time(s) in this run" % w.record_turned in repr(w.summary())


def test_the_reader_at_the_start_holds_across_a_clean_turning(tmp_path):
    w, most = turned(tmp_path)
    again, _clock = watch_of(tmp_path / "home", most=most)
    assert again.first_seq == w.seq and not [k for k in kinds(again) if k.startswith("rounds-")]
    assert not [n for n in again.notes if n.startswith(TURNED)]   # nothing to say: the record holds its lines


@pytest.mark.parametrize("record", [None, b"", b"{not a round record"])
def test_a_record_absent_empty_or_torn_beside_an_older_file_continues_from_the_older(tmp_path, record):
    w, most = turned(tmp_path)
    os.replace(w.rounds_path, w.rounds_path + host.OLDER_SUFFIX)   # a turning made, no line written after it
    if record is not None:
        Path(w.rounds_path).write_bytes(record)
    again, _clock = watch_of(tmp_path / "home", most=most)
    assert again.first_seq == w.seq
    said = [n for n in again.notes if n.startswith(TURNED)]
    if record:   # torn: a hole of the record, and the seqs continue after the older file's last round
        corrupt = [h for h in again.holes if h["kind"] == "rounds-corrupt"]
        assert len(corrupt) == 1 and "seqs continue after the last round of %s, seq %d" % (
            w.rounds_path + host.OLDER_SUFFIX, w.seq) in corrupt[0]["detail"] and not said
    else:        # absent or empty: what the older file holds is said once, a turning whose saying a crash lost
        assert len(said) == 1 and "before this start" in said[0] and "seq %d)" % w.seq in said[0]
        assert not [k for k in kinds(again) if k.startswith("rounds-")]
    again.finish()


@pytest.mark.parametrize("older", ["a folder", "no round record", "a pipe"])
def test_an_older_file_that_gives_no_round_while_the_record_gives_no_line_is_a_hole_and_seqs_start_at_1(
        tmp_path, older):
    home = tmp_path / "home"
    path = home / ".raqib" / "host" / ("rounds.jsonl" + host.OLDER_SUFFIX)
    path.parent.mkdir(parents=True)
    if older == "a folder":
        path.mkdir()
    elif older == "a pipe" and hasattr(os, "mkfifo"):
        os.mkfifo(str(path))   # opened without waiting, then refused: the start does not hang
    else:
        path.write_bytes(b"not a round record\n")
    w, _clock = watch_of(home, most=10 ** 6)
    assert w.first_seq == 0
    unread = [h for h in w.holes if h["kind"] == "rounds-older-unread"]
    assert len(unread) == 1 and "seqs start at 1" in unread[0]["detail"]


def test_a_record_that_is_not_a_regular_file_is_not_read_and_is_a_hole(tmp_path):
    home = tmp_path / "home"
    (home / ".raqib" / "host" / "rounds.jsonl").mkdir(parents=True)
    w, _clock = watch_of(home, most=10 ** 6)
    assert w.first_seq == 0 and "rounds-not-a-file" in kinds(w)


def test_a_turning_that_cannot_be_made_is_a_hole_said_once_tried_again_after_as_much_growth_and_sized(
        tmp_path, monkeypatch):
    most = bound(tmp_path)
    w, clock = watch_of(tmp_path / "home", most=most)
    real, tried = os.replace, []

    def refused(a, b):
        if a == w.rounds_path:
            tried.append(os.path.getsize(a))
            raise PermissionError(13, "refused")
        return real(a, b)
    monkeypatch.setattr(host.os, "replace", refused)
    rounds(w, clock, 14)
    w.finish()
    assert len([h for h in w.holes if h["kind"] == "rounds-unturned"]) == 1 and w.record_turned == 0
    assert len(tried) >= 2 and all(b >= a + most for a, b in zip(tried, tried[1:]))
    state = json.loads(Path(w.state_path).read_text(encoding="ascii"))
    assert state["record"]["bytes"] == os.path.getsize(w.rounds_path) > most


def test_the_owed_newline_is_counted_against_the_bound(tmp_path):
    w, most = turned(tmp_path)
    with open(w.rounds_path, "ab") as handle:
        handle.write(b"{torn")
    again, clock = watch_of(tmp_path / "home", most=most)
    assert again.newline_owed
    asked, real = [], again._turn
    again._turn = lambda adding: asked.append((adding, again.newline_owed)) or real(adding)
    before = os.path.getsize(again.rounds_path)
    rounds(again, clock, 1)
    grown = os.path.getsize(again.rounds_path) if not again.record_turned else None
    assert asked[0][1] is True
    if grown is not None:
        assert asked[0][0] == grown - before   # the line and the newline owed before it
    again.finish()


def test_the_watch_takes_the_bound_as_a_flag(capsys):
    try:
        cli.main(["watch", "--help"])
    except SystemExit:
        pass
    assert "--record-most BYTES" in capsys.readouterr().out
