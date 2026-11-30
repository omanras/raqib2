"""Raqib 2, ADR-0006 decision 4 (a change of the repository the engine was brought into, not of its base): the
record of rounds is kept within a bound (--record-most): past it the record is turned over once - the full file
becomes the one older file, rounds.jsonl.1, replacing the one before - so that at most twice the bound lies on the
disk; each turning is said in a note (and so in an event) with what was dropped, its first and its last round; the
reader of the record at the start holds across a turning. Tested with a small bound; no live host is read."""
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


def test_the_default_bound_is_32_mib_and_a_bound_not_a_whole_number_of_bytes_is_refused(tmp_path):
    assert host.RECORD_MOST == 32 * 1024 * 1024 and host.OLDER_SUFFIX == ".1"
    assert watch_of(tmp_path / "a")[0].record_most == host.RECORD_MOST
    for most in (0, -1, 1.5, True, "1"):
        with pytest.raises(host.HostError, match="--record-most"):
            watch_of(tmp_path / "b", most=most)


def test_past_its_bound_the_record_is_turned_over_once_and_at_most_twice_the_bound_lies_on_the_disk(tmp_path):
    most = bound(tmp_path)
    w, clock = watch_of(tmp_path / "home", most=most)
    for _ in range(12):
        rounds(w, clock, 1)
        older = w.rounds_path + host.OLDER_SUFFIX
        sizes = [os.path.getsize(p) for p in (w.rounds_path, older) if os.path.exists(p)]
        assert all(size <= most for size in sizes) and sum(sizes) <= 2 * most
    w.finish()
    assert w.record_turned >= 3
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
    events = [json.loads(x) for x in Path(w.dir, eventlog.NAME).read_text(encoding="ascii").splitlines()]
    said = [e for e in events if e.get("kind") == "note" and TURNED in json.dumps(e)]
    assert len(said) == w.record_turned
    assert "record turned over %d time(s) in this run" % w.record_turned in repr(w.summary())


def test_the_reader_at_the_start_holds_across_a_turning_and_across_a_turning_cut_short(tmp_path):
    most = bound(tmp_path)
    w, clock = watch_of(tmp_path / "home", most=most)
    rounds(w, clock, 7)
    w.finish()
    assert w.record_turned and w.seq > 0
    again, _clock = watch_of(tmp_path / "home", most=most)
    assert again.first_seq == w.seq   # seqs continue after the last round on the disk
    again.finish()
    os.replace(w.rounds_path, w.rounds_path + host.OLDER_SUFFIX)   # a turning made and no line written after it
    third, _clock = watch_of(tmp_path / "home", most=most)
    assert third.first_seq == w.seq and not [h for h in third.holes if h["kind"].startswith("rounds-")]
    third.finish()


def test_a_turning_that_cannot_be_made_is_a_hole_said_once(tmp_path, monkeypatch):
    most = bound(tmp_path)
    w, clock = watch_of(tmp_path / "home", most=most)
    real = os.replace

    def refused(a, b):
        if a == w.rounds_path:
            raise PermissionError(13, "refused")
        return real(a, b)
    monkeypatch.setattr(host.os, "replace", refused)
    rounds(w, clock, 8)
    w.finish()
    unturned = [h for h in w.holes if h["kind"] == "rounds-unturned"]
    assert len(unturned) == 1 and "grows past its bound of %d bytes" % most in unturned[0]["detail"]
    assert w.record_turned == 0


def test_the_watch_takes_the_bound_as_a_flag(capsys):
    try:
        cli.main(["watch", "--help"])
    except SystemExit:
        pass
    assert "--record-most BYTES" in capsys.readouterr().out
