"""ADR-0005 Amendment B-1: what the endpoint cannot see is the engine's own word. The engine's files here are
written by the engine's own writer - its host watch (raqib.host.HostWatch), fed rounds of the tests' own and
writing under the agent's engine home - and read by the service as the service reads them on an endpoint,
importing nothing of the engine. The console's Fleet says how many are named and the Endpoint's page each one.
Nothing here touches the system outside the test's own folder."""

import io
import json
import os

import markupsafe
import pytest
from raqib import discover, host, notify
from raqib.rules import engine as rules_engine
from raqib.rules import fixturegen

import engine_notes
import server_fixtures as fx
from test_ingest import SERVER, console_of, make_token, wire
from test_service import Wire, enrolled_home
from raqib2 import agent, service
from raqib2.server import api, web

ROUND_HOLE = "/proc: 3 process(es) whose status could not be read"
ROUND_NOTE = "round 2: the RHYTHM streak of tree 4242:node:1 ended (10 rounds without a cycle)"
FLAG = "a name the flag gives: the shared folder of alpha.example"
CATALOG = []


def engine_wrote(home, rounds=2, holes=(ROUND_HOLE,), finish=True, platform="fixture", record_most=None):
    """The engine's own host watch over rounds of the tests' own, its files under the agent's engine home; a note
    a round made, in the engine's own form, added before its state is written last."""
    if not CATALOG:
        CATALOG.append((discover.load_catalog(discover.CATALOG), rules_engine.load_catalog(
            os.path.join(os.path.dirname(fixturegen.__file__), "catalog"))))
    catalog, rules = CATALOG[0]

    def reader():
        return discover.run({}, catalog, holes=list(holes), live=True, run={"raqib": "discover-run"},
                            processes=True)
    clock = host.FixtureClock()
    notifier = notify.Notifier(host.HOST, enabled=False, reason="fixture", host=True)
    watch = host.HostWatch(reader, catalog, rules, notifier, every=10, out=io.StringIO(), err=io.StringIO(),
                           clock=clock, wall=lambda: fixturegen.WALL0 + clock.t, home=service.engine_home(home),
                           platform=platform, run="fixture-run", sysmon=lambda: (False, "fixture: no Sysmon"),
                           record_most=record_most)
    for _ in range(rounds):
        watch.tick(wait=30)
        clock.t += 10
    watch.notes.append(ROUND_NOTE)
    if finish:
        watch.finish()
    else:
        watch._write_state(clock.t)   # the engine's own writer of its state
    watch.test_clock = clock
    return watch


class Child:
    """The engine's watch as the supervisor sees it: alive, of the pid that wrote the engine's state (this one)."""
    pid = os.getpid()
    returncode = None

    def poll(self):
        return self.returncode

    def terminate(self):
        self.returncode = 0
    kill = terminate

    def wait(self):
        return 0


def adopt(s):
    """The supervisor given that child as if it had started it now."""
    s.child, s.started, s.started_wall = Child(), s.mono(), s.now()


def last(wire_, s):
    """The last beat sent; where none was, what the service said instead (ADR-0010 B-8: the next reading tells)."""
    beats = wire_.beats()
    assert beats, "no beat was sent; the service said: %s" % s.out.getvalue()[-3000:]
    return beats[-1]


def files(home):
    with open(service.engine_state(home), encoding="ascii") as handle:
        state = json.load(handle)
    with open(os.path.join(service.engine_home(home), *service.INVENTORY_PARTS), encoding="ascii") as handle:
        inventory = json.load(handle)
    return state, inventory


def test_the_service_reads_the_engine_s_own_holes_from_the_files_its_own_writer_wrote(tmp_path):
    home = str(tmp_path / "agent")
    engine_wrote(home)
    state, inventory = files(home)
    lines, more, kept = service.engine_holes(home, os.getpid())
    round_ = [service.one_line(h) for h in inventory["holes"]]
    assert len(inventory["holes"]) == state["host"]["last_round"]["holes"]   # the ones its round line counts
    assert ROUND_HOLE in round_ and lines[:len(round_)] == round_ and kept[:2] == ("fixture-run", 2)
    blind = [service.one_line("%s: %s" % (b["kind"], b["detail"])) for b in state["host"]["blind"]]
    assert blind and lines[len(round_):len(round_) + len(blind)] == blind
    assert service.one_line(host.RHYTHM_HOLES_NOTE) in lines   # said as "hole:" at its start
    assert ROUND_NOTE in state["host"]["notes"] and service.one_line(ROUND_NOTE) not in lines   # never a hole
    holes = [service.one_line("%s: %s" % (h["kind"], h["detail"])) for h in state["holes"]]
    assert holes and lines[-len(holes):] == holes[::-1]   # the watch's own, newest first
    assert more == 0 and all(line.isascii() and 0 < len(line) <= agent.NAME for line in lines)
    assert any(line.endswith("...") for line in lines)   # a hole longer than the beat carries, cut and marked


def test_every_beat_sends_the_engine_s_holes_and_the_flag_s_names_added_never_in_their_place(tmp_path):
    wire_ = Wire()
    home = enrolled_home(tmp_path)
    engine_wrote(home)
    s = service.Supervisor(home, transport=wire_, out=io.StringIO(), blind=(FLAG,))
    adopt(s)
    s.send(force=True)
    lines, _more, _kept = service.engine_holes(home, os.getpid())
    assert last(wire_, s)["blind"] == [FLAG] + lines   # C-6: the flag's names before the engine's
    s.child.returncode = 0
    s.look()   # the child ended: the service's own word first, and the engine's holes no more
    s.send(force=True)
    blind = last(wire_, s)["blind"]
    assert blind[0].startswith(service.NOT_RUNNING) and blind[1:] == [FLAG]


def test_the_list_is_bounded_as_the_beat_bounds_it_and_the_count_left_out_is_said(tmp_path):
    wire_ = Wire()
    home = enrolled_home(tmp_path)
    engine_wrote(home, rounds=80)   # a hole of the watch each round: more than a beat carries
    s = service.Supervisor(home, transport=wire_, out=io.StringIO(), blind=(FLAG,))
    adopt(s)
    s.send(force=True)
    lines, more, _kept = service.engine_holes(home, os.getpid())
    blind = last(wire_, s)["blind"]
    total = len(lines) + more + 1
    assert total > agent.LIST_MOST and len(blind) == agent.LIST_MOST
    assert blind[:-1] == ([FLAG] + lines)[:agent.LIST_MOST - 1]
    assert blind[-1] == agent.LEFT_OUT % (total - agent.LIST_MOST + 1)
    assert web.blind_named(blind) == "%d named (%d left out of the beat)" % (total, total - agent.LIST_MOST + 1)


def test_holes_that_cannot_be_read_are_said_as_one(tmp_path):
    home = str(tmp_path / "agent")
    assert service.engine_holes(home, os.getpid())[0] == [
        "%s: the engine's state is not there" % service.HOLES_UNREAD]
    engine_wrote(home)
    assert service.engine_holes(home, os.getpid() + 1)[0] == [
        "%s: the engine's state is another process's (pid %d)" % (service.HOLES_UNREAD, os.getpid())]
    inventory = os.path.join(service.engine_home(home), *service.INVENTORY_PARTS)
    os.remove(inventory)
    lines = service.engine_holes(home, os.getpid())[0]
    assert lines[0] == "the holes of the engine's round 2 cannot be read: its inventory is not there"
    assert service.one_line(host.RHYTHM_HOLES_NOTE) in lines and len(lines) > 1   # the rest is read all the same
    with open(service.engine_state(home), encoding="ascii") as handle:
        state = json.load(handle)
    state["holes"] = "not a list"
    with open(service.engine_state(home), "w", encoding="ascii") as handle:
        json.dump(state, handle)
    assert service.engine_holes(home, os.getpid())[0] == [
        "%s: the engine's state is not of the shape read here (holes, host)" % service.HOLES_UNREAD]
    with open(service.engine_state(home), "w", encoding="ascii") as handle:
        handle.write("{")
    assert service.engine_holes(home, os.getpid())[0] == [
        "%s: the engine's state cannot be read (JSONDecodeError)" % service.HOLES_UNREAD]


def test_a_round_s_holes_are_read_again_only_when_the_engine_names_another_round(tmp_path):
    home = str(tmp_path / "agent")
    watch = engine_wrote(home, finish=False)
    lines, _more, kept = service.engine_holes(home, os.getpid())
    assert kept[:2] == ("fixture-run", 2)
    path = os.path.join(service.engine_home(home), *service.INVENTORY_PARTS)
    with open(path, encoding="ascii") as handle:
        inventory = json.load(handle)
    inventory["holes"] = ["a hole the round did not name"]
    with open(path, "w", encoding="ascii") as handle:
        json.dump(inventory, handle)
    assert service.engine_holes(home, os.getpid(), kept)[0] == lines   # the same round: not read again
    watch.tick(wait=30)   # the engine's next round, its own inventory and state written again
    again, _more, kept = service.engine_holes(home, os.getpid(), kept)
    assert kept[:2] == ("fixture-run", 3) and ROUND_HOLE in again and "a hole the round did not name" not in again
    watch.finish()


def test_the_fleet_says_how_many_are_named_and_the_endpoint_s_page_each_one(tmp_path):
    s, _tenant, application, c = console_of(fx.sqlite_url(tmp_path))
    try:
        _got, token = make_token(c)
        home = str(tmp_path / "agent")
        name = "alpha-laptop.example"
        agent.Agent(home, transport=wire(application)).enrol(SERVER, token, name=name,
                                                               events=str(tmp_path / "none.jsonl"))
        engine_wrote(home, rounds=80)
        supervisor = service.Supervisor(home, transport=wire(application), out=io.StringIO(), blind=(FLAG,))
        adopt(supervisor)
        supervisor.send(force=True)
        lines, more, _kept = service.engine_holes(home, os.getpid())
        total = len(lines) + more + 1
        fleet = c.get("/fleet").text
        assert "%d named (%d left out of the beat)" % (total, total - agent.LIST_MOST + 1) in fleet
        page = c.get("/endpoint", params={"name": name}).text
        for line in ([FLAG] + lines)[:agent.LIST_MOST - 1] + [agent.LEFT_OUT % (total - agent.LIST_MOST + 1)]:
            assert "<li>%s</li>" % markupsafe.escape(line) in page, line
        assert web.blind_named([]) == "nothing named" and web.blind_named(["one"]) == "1 named"
    finally:
        s.close()


def write_state(home, change):
    with open(service.engine_state(home), encoding="ascii") as handle:
        state = json.load(handle)
    change(state)
    with open(service.engine_state(home), "w", encoding="ascii") as handle:
        json.dump(state, handle)


@pytest.mark.parametrize("change, part", [
    (lambda s: s["host"].update(last_round="a round"), "host.last_round"),
    (lambda s: s["host"].update(last_round={"round": "2"}), "host.last_round"),
    (lambda s: s["host"].update(blind={"bytes": 1}), "host.blind"),
    (lambda s: s["host"].update(notes=None), "host.notes"),
], ids=["last-round", "round-not-a-number", "blind", "notes"])
def test_a_part_of_the_state_not_of_the_shape_read_is_said_where_rounds_were_run(tmp_path, change, part):
    home = str(tmp_path / "agent")
    engine_wrote(home)
    write_state(home, change)
    lines = service.engine_holes(home, os.getpid())[0]
    assert lines[0] == "%s: the engine's state is not of the shape read here (%s)" % (service.HOLES_UNREAD, part)
    assert len(lines) > 1   # what is of the shape is read all the same


def test_a_state_past_its_bound_is_said_as_that_and_every_entry_not_made_a_line_is_counted(tmp_path, monkeypatch):
    home = str(tmp_path / "agent")
    engine_wrote(home)
    lines, more, _kept = service.engine_holes(home, os.getpid())
    write_state(home, lambda s: (s["holes"].extend([{"kind": "odd"}, 7, "\x01\x02"]),
                                 s["host"]["notes"].extend(["a note of a kind not held"] * 3)))
    again, more_again, _kept = service.engine_holes(home, os.getpid())
    assert more_again == more + 3 and "a note of a kind not held" in again   # an unknown kind is said, not hidden
    monkeypatch.setattr(service, "NOTES_READ", 1)
    assert service.engine_holes(home, os.getpid())[1] >= more + 3 + 3   # the notes past the bound, counted
    monkeypatch.setattr(service, "STATE_MOST", 100)
    assert service.engine_holes(home, os.getpid())[0] == [
        "%s: the engine's state is past its bound of 100 bytes" % service.HOLES_UNREAD]
    assert service.heartbeat(service.engine_state(home), 0)[2] == "the engine's state is past its bound of 100 bytes"


def test_an_inventory_of_an_earlier_round_is_not_taken(tmp_path):
    home = str(tmp_path / "agent")
    engine_wrote(home)
    write_state(home, lambda s: s["host"]["last_round"].update(round=3))
    lines = service.engine_holes(home, os.getpid())[0]
    assert lines[0] == service.ROUND_UNREAD % (3, "its inventory is of round 2, before the round the state names")
    assert ROUND_HOLE not in lines


def test_the_table_of_the_engine_s_notes_holds_every_kind_its_own_text_can_make_on_every_system():
    """C-2: the engine's own text at the pin, read whole - every platform's branch, Windows too."""
    sites = engine_notes.note_sites()
    assert len(sites) >= 30 and any("Sysmon" in t for _w, texts in sites for t in texts)   # Windows' notes read
    kinds = [words for words, _hole in service.NOTE_KINDS]
    assert len(set(kinds)) == len(kinds)
    said = [t for _w, texts in sites for t in texts]
    for words in kinds:   # the table names nothing the engine does not say
        assert any(words in t for t in said), words
    for where, texts in sites:   # every note the engine can make is of a kind the table holds
        assert any(words in t for t in texts for words in kinds), (where, texts[:3])
    for where, texts in sites:   # the notes the engine calls never a hole are not sent as one
        path, line = where.rsplit(":", 1)
        source = engine_notes.source_of(host if path.endswith("host.py") else engine_notes.watch).splitlines()
        near = " ".join(source[max(0, int(line) - 4):int(line) + 1])
        if "never a hole" in near or path.endswith("watch.py"):
            held = [hole for words, hole in service.NOTE_KINDS if any(words in t for t in texts)]
            assert held and not any(held), (where, held)
    assert "never a hole" in engine_notes.source_of(host)   # the engine's own word, read here
    lost = "%d %s to the terminal %s lost since %s: %s: %s" % (3, "writes", "were", "2026-11-28T10:00:00Z", "stdout",
                                                              "a full pipe")
    assert not service.note_is_hole(lost) and service.note_is_hole(host.BETWEEN_HOLE % host.BETWEEN_LINUX)
    assert service.note_is_hole("a note of a kind the table does not hold")


def test_the_engine_s_writer_run_as_linux_names_its_start_holes_and_they_reach_the_beat(tmp_path):
    wire_ = Wire()
    home = enrolled_home(tmp_path)
    engine_wrote(home, rounds=0, finish=False, platform="linux")
    with open(service.engine_state(home), encoding="ascii") as handle:
        notes = json.load(handle)["host"]["notes"]
    start = [host.BETWEEN_HOLE % host.BETWEEN_LINUX, host.LINUX_HOLE, host.RHYTHM_HOLES_NOTE]
    assert all(note in notes for note in start)
    s = service.Supervisor(home, transport=wire_, out=io.StringIO())
    adopt(s)
    s.send(force=True)
    blind = last(wire_, s)["blind"]
    for note in start:
        assert service.one_line(note) in blind, note


def test_holes_that_cease_to_be_readable_or_are_read_again_force_a_beat(tmp_path):
    wire_ = Wire()
    home = enrolled_home(tmp_path)
    engine_wrote(home)
    t = [1000.0]
    s = service.Supervisor(home, transport=wire_, out=io.StringIO(), mono=lambda: t[0])
    adopt(s)
    s.send(force=True)
    beats = len(wire_.beats())
    with open(service.engine_state(home), "rb") as handle:
        good = handle.read()

    def step():
        t[0] += agent.POLL + 1
        s.send()
        return wire_.beats()[beats:]
    assert step() == []   # nothing changed: no beat before its time
    with open(service.engine_state(home), "w", encoding="ascii") as handle:
        handle.write("{")
    unread = step()
    assert len(unread) == 1, s.out.getvalue()[-3000:]
    assert len(unread) == 1 and unread[0]["blind"][-1].startswith(service.HOLES_UNREAD)
    with open(service.engine_state(home), "wb") as handle:
        handle.write(good)
    again = step()
    assert len(again) == 2 and not any(b.startswith(service.HOLES_UNREAD) for b in again[-1]["blind"])
    os.remove(os.path.join(service.engine_home(home), *service.INVENTORY_PARTS))
    write_state(home, lambda state: state["host"]["last_round"].update(round=3))
    round_unread = step()
    assert len(round_unread) == 3 and round_unread[-1]["blind"][0].startswith("the holes of the engine's round 3")


def test_the_console_reads_a_count_left_out_only_from_a_list_at_its_bound():
    assert web.BLIND_MOST == api.LIST_MOST == agent.LIST_MOST
    said = agent.LEFT_OUT % 5
    assert web.blind_named(["a flag's name", said]) == "2 named"   # a --blind of that form, nothing cut
    full = ["line %d" % n for n in range(agent.LIST_MOST - 1)] + [said]
    assert web.blind_named(full) == "%d named (5 left out of the beat)" % (agent.LIST_MOST - 1 + 5)


def test_a_turning_of_the_engine_s_record_is_a_note_of_its_own_kind_not_a_hole_and_the_state_is_read_across_it(
        tmp_path, monkeypatch):
    """ADR-0006 decision 4: the engine of engine/, with a small bound, turns its record over; the service reads its
    state across the turning, and the turning is not sent as a hole (NOTE_KINDS knows its words)."""
    home = str(tmp_path / "agent")
    monkeypatch.setattr(host, "RECORD_LEAST", 1)   # the engine's floor of 64 KiB, the one named place, set below
    watch = engine_wrote(home, rounds=8, record_most=1)
    turned = [n for n in watch.notes if n.startswith("the record of rounds was turned over")]
    assert len(turned) == watch.record_turned >= 7
    assert all(not service.note_is_hole(n) for n in turned)
    lines = service.engine_holes(home, os.getpid())[0]
    assert ROUND_HOLE in lines and not [line for line in lines if "turned over" in line]
    assert os.path.exists(watch.rounds_path + ".1")
    assert service.RECORD_FLAG == ("--record-most", str(32 * 1024 * 1024))
