"""Raqib 2, ADR-0014 decisions 2, 5, 6 and 7 (task P4.1): the protected places under raqib watch --host. The watch
reads the places from its home, hands them to a helper of its own (here a stand-in that answers from a script),
places each reach in a tree it holds by its own record of processes, writes the lines of source os, tool file, and
the catalog judges them: PROTECTED-PATH on the tree, PROTECTED-PATH-UNPLACED in the watch's record. No live host is
read and no helper is started here."""
import io
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from raqib import discover, host, procevents, protected  # noqa: E402
from raqib.rules import engine  # noqa: E402
from hostthreads import raqib_threads_end  # noqa: E402,F401  (every HostWatch ended, no thread leaked)
from test_watch import FakeRunner, make_notifier  # noqa: E402

sys.path.insert(0, str(ROOT / "tests" / "fixtures" / "host"))
import make as host_fixtures  # noqa: E402

CATALOG = discover.load_catalog(discover.CATALOG)
RULES = engine.load_catalog(ROOT / "raqib" / "rules" / "catalog")
WALL0 = 1793700000.0
TREE = (87, "environment-manager", None)   # the linux fixture's candidate; pid 95 (claude) is its process act


@pytest.fixture(autouse=True)
def _home(tmp_path, monkeypatch):
    path = tmp_path / "home"
    path.mkdir()
    monkeypatch.setenv("HOME", str(path))
    return path


class Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


class Stand:
    """The helper's stand-in client: one answer of the script per ask; its start and stop recorded."""

    def __init__(self, line, script, made):
        self.line, self.script, self.stopped, self.refused, self.ended_why = line, script, [], None, None
        made.append(self)

    def start(self):
        return None

    def ask(self, timeout):
        step = self.script.pop(0) if self.script else answer()
        if step[1] == procevents.REFUSED:
            self.refused = "fanotify_init was refused (EPERM)"
        return step

    def stop(self, within=None):
        self.stopped.append(within)
        return []


def reach(pid, path="/srv/contracts/offer.pdf", done=("opened", "read"), label="contracts", kind="file", t=1005.0):
    return {"at": protected.stamp(WALL0 + t - 1000.0), "boot": 5000.0, "pid": pid, "label": label, "path": path,
            "kind": kind, "done": list(done)}


def answer(reaches=(), places=(("contracts", "watched", None),), counts=None):
    return ({"v": 1, "ask": 1, "reaches": list(reaches), "places": [{"label": l, "state": s, "why": y}
                                                                  for l, s, y in places], "more": False,
             "counts": counts or {"since": "helper 1", "lost": {"count": 0}, "beyond": {}, "unread": {}, "own": 0,
                                  "outside": 0, "closed": 0, "marks_left": 0, "folders": 1, "events": {}}}, None)


def inventory(given=(), sampled=()):
    inv = host_fixtures.inventory("linux", CATALOG)
    inv["processes"] = [{"pid": 87, "image": "environment-manager", "started": None},
                        {"pid": 95, "image": "claude", "started": None}] + [
        {"pid": p, "image": "vim", "started": None} for p in sampled]
    if given:
        inv[host.READER_GIVEN] = list(given)
    return inv


def given(pid, ppid, exe="/usr/bin/cat"):
    return {"pid": pid, "ppid": ppid, "programs": [{"exe": exe, "name": exe.rsplit("/", 1)[-1]}], "dropped": 0,
            "ticks": None, "began": protected.stamp(WALL0 + 3.0), "ended": None, "code": None, "line": 1,
            "text": "{}"}


def make(tmp_path, rounds, scripts, places=(("contracts", "/srv/contracts"),), protected_on=True):
    """A Linux HostWatch fed these inventories, its protected places' helper a stand-in per start (scripts)."""
    feed = iter(rounds)
    clock = Clock()
    notifier = make_notifier(FakeRunner())
    notifier.host = True
    made = []
    factory = (lambda line: Stand(line, scripts.pop(0) if scripts else [], made)) if protected_on else None
    w = host.HostWatch(lambda: next(feed), CATALOG, RULES, notifier, every=10, out=io.StringIO(), err=io.StringIO(),
                       clock=clock, wall=lambda: WALL0 + clock.t - 1000.0, home=str(tmp_path / "home"),
                       platform="linux", sysmon=lambda: (False, "test: no Sysmon"), protected=factory)
    if places is not None:
        Path(w.dir, protected.PLACES_NAME).write_text(json.dumps(
            {"v": 1, "places": [{"label": l, "path": p} for l, p in places]}), encoding="utf-8")
    return w, clock, made


def run(w, clock, n):
    for _ in range(n):
        w.tick(wait=30)
        clock.t += w.every


def records(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="ascii").splitlines()]


def test_e3_a_reach_by_a_process_of_an_agents_tree_is_its_line_and_protected_path_judges_it(tmp_path):
    w, clock, made = make(tmp_path, [inventory(), inventory()], [[answer(), answer([reach(95)])]])
    run(w, clock, 2)
    feed = w.protected_state["feeds"][TREE]
    lines = records(feed.path)
    assert Path(feed.path).name.endswith("-87-nostart-paths.jsonl") and len(lines) == 2
    pre = lines[0]
    assert (pre["source"], pre["tool"], pre["session_id"], pre["phase"]) == ("os", "file", "paths-87", "pre")
    assert pre["input_meta"]["label"] == "contracts" and pre["input_meta"]["placed"] is True
    assert pre["input_meta"]["pid"] == 95 and pre["input_meta"]["image"] == "claude" and pre["input_meta"]["depth"] >= 1
    (f,) = [f for f in w.source_findings if f["rule_id"] == "PROTECTED-PATH"]
    assert f["severity"] == "high" and f["tree_key"] == list(TREE) and f["source"] == "os"
    assert '"contracts"' in f["summary"] and "/srv/" not in f["summary"]   # the label, never the path
    assert any(k["event"] == "PROTECTED-PATH" for k in w.knocks)   # high: knocked
    text, code = w.finish()
    assert code == 1 and host.PROTECTED_SECTION in text and '"contracts": watched' in text
    assert "reaches placed in an agent's tree (lines of its own): 1" in text and made[0].stopped == [None]
    state = json.loads(Path(w.state_path).read_text(encoding="ascii"))
    assert state["host"]["protected"]["placed"] == 1 and "/srv/" not in json.dumps(state["host"]["protected"])
    round_two = records(w.rounds_path)[-1]
    assert round_two["protected"]["places"][0]["label"] == "contracts" and "/srv/" not in json.dumps(round_two)


def test_e3_a_child_the_process_events_heard_begin_under_the_tree_is_placed_by_their_record(tmp_path):
    w, clock, _ = make(tmp_path, [inventory(), inventory(given=[given(300, 95), given(301, 300, "/usr/bin/sed")])],
                       [[answer(), answer([reach(301, done=("written",))])]])
    run(w, clock, 2)
    lines = records(w.protected_state["feeds"][TREE].path)
    assert lines[0]["input_meta"]["pid"] == 301 and lines[0]["input_meta"]["image"] == "sed"
    assert lines[0]["input_meta"]["depth"] == 3
    w.finish()


def test_e3_a_reach_the_record_does_not_hold_waits_a_round_then_is_a_line_not_placed_and_its_own_rule(tmp_path):
    w, clock, _ = make(tmp_path, [inventory(), inventory(), inventory()],
                       [[answer([reach(7777)]), answer(), answer()]])
    run(w, clock, 1)
    assert w.protected_state["pending"] and not [f for f in w.findings if f["rule_id"].startswith("PROTECTED")]
    run(w, clock, 1)
    (f,) = [f for f in w.findings if f["rule_id"] == "PROTECTED-PATH-UNPLACED"]
    assert f["severity"] == "medium" and f["label"] == "contracts" and f["pid"] == 7777 and f["round"] == 2
    assert "/srv/" not in f["summary"] and not w.protected_state["pending"]
    line = [l for l in records(w.rounds_path)[1]["lines"] if l.get("tool") == "file"][0]
    assert line["input_meta"]["placed"] is False and line["input_meta"]["unplaced"] == protected.UNKNOWN_WORDS
    assert line["session_id"] == host.SESSION and line["seq"] in f["cited_seq"]
    assert any(k["event"] == "PROTECTED-PATH-UNPLACED" for k in w.knocks)
    assert not [f for f in w.source_findings if f["rule_id"].startswith("PROTECTED")]
    text, code = w.finish()
    assert code == 1 and "not placed (lines of the record): 1" in text


def test_e3_a_reach_that_the_next_rounds_record_places_is_the_trees_and_nobodys_agent_is_not_kept(tmp_path):
    w, clock, _ = make(tmp_path, [inventory(sampled=[555]), inventory(given=[given(400, 87)], sampled=[555])],
                       [[answer([reach(400), reach(555)]), answer()]])
    run(w, clock, 2)
    st = w.protected_state
    assert st["placed"] == 1 and st["nobody"] == 1 and st["unplaced"] == 0
    assert [l["input_meta"]["pid"] for l in records(st["feeds"][TREE].path)] == [400, 400]
    assert not [l for r in records(w.rounds_path) for l in r["lines"] if l.get("tool") == "file"]   # not kept
    w.finish()


def test_e7_a_place_not_protected_is_a_hole_by_its_label_at_once_and_a_note_when_it_is_watched_again(tmp_path):
    w, clock, _ = make(tmp_path, [inventory()] * 3, [[
        answer(places=[("contracts", "not protected", "not there (ENOENT)")]),
        answer(places=[("contracts", "not protected", "not there (ENOENT)")]),
        answer()]])
    run(w, clock, 3)
    holes = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert holes == ['round 1: the protected place "contracts" is NOT protected: not there (ENOENT)']
    assert 'round 3: the protected place "contracts" is watched again (from this round; before it, it was not)' in (
        w.protected_state["said"]) and not [x for x in w.notes if "protected place" in x]   # no note: the feed's own
    text, code = w.finish()
    assert code == 3   # a place that could not be watched is a hole of the result (CLAUDE.md rule 4)


def test_e5_events_lost_and_reaches_past_the_bound_are_holes_said_by_the_labels(tmp_path):
    counts = {"since": "helper 1", "lost": {"count": 2}, "beyond": {"contracts": 5},
              "unread": {"an information record shorter than its header": 1}}
    w, clock, _ = make(tmp_path, [inventory()] * 2, [[answer(), answer(counts=counts)]])
    run(w, clock, 2)
    holes = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert any("the kernel's queue overflowed 2 time(s)" in h and '"contracts"' in h for h in holes)
    assert any('5 reach(es) of the protected place "contracts" passed the helper\'s bound' in h for h in holes)
    assert any("1 message(s) of the kernel" in h for h in holes)
    w.finish()


def test_e1_a_places_file_not_of_its_form_is_a_hole_and_nothing_of_it_is_used(tmp_path):
    w, clock, made = make(tmp_path, [inventory()], [], places=None)
    Path(w.dir, protected.PLACES_NAME).write_text('{"v": 1, "places": [{"label": "x", "path": "rel"}]}',
                                                  encoding="utf-8")
    run(w, clock, 1)
    assert made == []   # no helper: nothing of the file is used
    (hole,) = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert "is not used (place 1: a path is a whole path of Linux (it begins with /))" in hole
    w.finish()


def test_e1_e5_a_refused_helper_makes_every_place_not_protected_said_and_the_stop_stops_the_helper(tmp_path):
    w, clock, made = make(tmp_path, [inventory()] * 2, [[(None, procevents.REFUSED)]],
                          places=(("contracts", "/srv/contracts"), ("keys", "/srv/keys")))
    run(w, clock, 2)
    holes = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert sorted(holes) == sorted('round 1: the protected place "%s" is NOT protected: refused: fanotify_init was'
                                   ' refused (EPERM)' % label for label in ("contracts", "keys"))
    w.finish()
    assert made[0].stopped


def test_e3_reaches_waiting_at_the_end_are_said_and_a_watch_with_no_helper_says_nothing_of_places(tmp_path):
    w, clock, _ = make(tmp_path, [inventory()], [[answer([reach(8888)])]])
    run(w, clock, 1)
    text, _ = w.finish()
    assert any("at the end, 1 reach(es) of the protected place(s) \"contracts\" waited" in h["detail"] for h in w.holes)
    assert "waiting for the process events' word at the end, not judged: 1" in text
    w2, clock2, made = make(tmp_path / "other", [inventory()], [], protected_on=False) if (
        tmp_path / "other" / "home").mkdir(parents=True) is None else None
    run(w2, clock2, 1)
    text, _ = w2.finish()
    assert host.PROTECTED_SECTION not in text and "protected" not in json.loads(
        Path(w2.state_path).read_text(encoding="ascii"))["host"]


def test_start_gives_the_watch_its_helper_on_linux_and_the_refusal_elsewhere():
    assert host.OffProtected().start() == host.PROTECTED_OFF % sys.platform
    assert host.protected_client("places []\n").line == b"places []\n"
