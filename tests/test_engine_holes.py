"""ADR-0005 Amendment B-1: what the endpoint cannot see is the engine's own word. The engine's files here are
written by the engine's own writer - its host watch (raqib.host.HostWatch), fed rounds of the tests' own and
writing under the agent's engine home - and read by the service as the service reads them on an endpoint,
importing nothing of the engine. The console's Fleet says how many are named and the Endpoint's page each one.
Nothing here touches the system outside the test's own folder."""

import io
import json
import os

import markupsafe
from raqib import discover, host, notify
from raqib.rules import engine as rules_engine
from raqib.rules import fixturegen

import server_fixtures as fx
from test_ingest import SERVER, console_of, make_token, wire
from test_service import Wire, enrolled_home
from raqib2 import agent, service
from raqib2.server import web

ROUND_HOLE = "/proc: 3 process(es) whose status could not be read"
ROUND_NOTE = "round 2: the RHYTHM streak of tree 4242:node:1 ended (10 rounds without a cycle)"
FLAG = "a name the flag gives: the shared folder of alpha.example"
CATALOG = []


def engine_wrote(home, rounds=2, holes=(ROUND_HOLE,), finish=True):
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
                           platform="fixture", run="fixture-run", sysmon=lambda: (False, "fixture: no Sysmon"))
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
    assert ROUND_NOTE in state["host"]["notes"] and service.one_line(ROUND_NOTE) not in lines   # a round's note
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
    assert wire_.beats()[-1]["blind"] == lines + [FLAG]
    s.child.returncode = 0
    s.look()   # the child ended: the service's own word first, and the engine's holes no more
    s.send(force=True)
    blind = wire_.beats()[-1]["blind"]
    assert blind[0].startswith(service.NOT_RUNNING) and blind[1:] == [FLAG]


def test_the_list_is_bounded_as_the_beat_bounds_it_and_the_count_left_out_is_said(tmp_path):
    wire_ = Wire()
    home = enrolled_home(tmp_path)
    engine_wrote(home, rounds=80)   # a hole of the watch each round: more than a beat carries
    s = service.Supervisor(home, transport=wire_, out=io.StringIO(), blind=(FLAG,))
    adopt(s)
    s.send(force=True)
    lines, more, _kept = service.engine_holes(home, os.getpid())
    blind = wire_.beats()[-1]["blind"]
    total = len(lines) + more + 1
    assert total > agent.LIST_MOST and len(blind) == agent.LIST_MOST
    assert blind[:-1] == (lines + [FLAG])[:agent.LIST_MOST - 1]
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
        for line in (lines + [FLAG])[:agent.LIST_MOST - 1] + [agent.LEFT_OUT % (total - agent.LIST_MOST + 1)]:
            assert "<li>%s</li>" % markupsafe.escape(line) in page, line
        assert web.blind_named([]) == "nothing named" and web.blind_named(["one"]) == "1 named"
    finally:
        s.close()
