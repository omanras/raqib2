"""Raqib 2, ADR-0014 decisions 2, 5, 6 and 7 (task P4.1): the protected places under raqib watch --host. The watch
reads the places from its home, hands them to a helper of its own (here a stand-in that answers from a script),
places each reach in a tree it holds by its own record of processes, writes the lines of source os, tool file, and
the catalog judges them: PROTECTED-PATH on the tree, PROTECTED-PATH-UNPLACED in the watch's record. No live host is
read and no helper is started here."""
import io
import json
import os
import stat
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
STARTED = "boot+100"   # P4.2b (C-10, G-2): a member with no start known is not believed: the trees are given starts
TREE = (87, "environment-manager", STARTED)   # the linux fixture's candidate; pid 95 (claude) is its process act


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


def reach(pid, path="/srv/contracts/offer.pdf", done=("opened", "read"), label="contracts", kind="file", t=1005.0,
          program=protected.PROGRAM_OUTSIDE):
    return {"at": protected.stamp(WALL0 + t - 1000.0), "boot": 5000.0, "pid": pid, "label": label, "path": path,
            "kind": kind, "done": list(done), "program": program}   # P4.3b (G-3): the helper reads where it lies


def answer(reaches=(), places=(("contracts", "watched", None),), counts=None):
    return ({"v": 1, "ask": 1, "reaches": list(reaches), "places": [{"label": l, "state": s, "why": y}
                                                                  for l, s, y in places], "more": False,
             "counts": counts or {"since": "helper 1", "lost": {"count": 0}, "beyond": {}, "unread": {}, "own": 0,
                                  "outside": 0, "closed": 0, "marks_left": 0, "folders": 1, "events": {}}}, None)


def inventory(given=(), sampled=(), started=STARTED):
    inv = host_fixtures.inventory("linux", CATALOG)
    for c in inv["candidates"]:
        c["started"] = started
        for a in c.get("acts") or ():
            a["started"] = started
    inv["processes"] = [{"pid": 87, "image": "environment-manager", "started": started},
                        {"pid": 95, "image": "claude", "started": started}] + [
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
    assert "-87-" in Path(feed.path).name and Path(feed.path).name.endswith("-paths.jsonl") and len(lines) == 2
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


def test_a1_off_linux_the_watch_loads_no_helper_module_and_says_a_places_file_once(tmp_path, monkeypatch):
    assert host.protected_client("places []\n").line == b"places []\n"
    assert host.PROTECTED_PLACES_NAME == protected.PLACES_NAME
    monkeypatch.delitem(sys.modules, "raqib.protected")
    feed = iter([inventory(), inventory()])
    clock = Clock()
    w = host.HostWatch(lambda: next(feed), CATALOG, RULES, make_notifier(FakeRunner()), every=10, out=io.StringIO(),
                       err=io.StringIO(), clock=clock, wall=lambda: WALL0 + clock.t - 1000.0,
                       home=str(tmp_path / "home"), platform="win32", sysmon=lambda: (False, "test: no Sysmon"),
                       protected=host.PROTECTED_OFF_LINUX)
    Path(w.dir, host.PROTECTED_PLACES_NAME).write_text('{"v": 1, "places": []}', encoding="utf-8")
    run(w, clock, 2)
    w.finish()
    assert "raqib.protected" not in sys.modules and w.protected is None
    (hole,) = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert hole.endswith("is not read: %s" % (host.PROTECTED_OFF % "win32")) and hole.startswith("round 1: ")


def test_a11_holes_that_repeat_for_one_label_are_folded_and_counted(tmp_path):
    gone = ("contracts", "not protected", protected.LOST % "removed")
    w, clock, _ = make(tmp_path, [inventory()] * 6, [[answer(), answer(places=[gone]), answer(),
                                                      answer(places=[gone]), answer(), answer(places=[gone])]])
    run(w, clock, 6)
    holes = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert len(holes) == 1 and holes[0].startswith('round 2: the protected place "contracts" is NOT protected')
    assert w.protected_state["folds"] == {("contracts", "state " + protected.LOST % "removed"): 2}
    text, _ = w.finish()
    assert 'holes folded: "contracts" (state its marks were lost' in text and "): 2 more" in text


def test_a2_a4_records_let_go_answers_with_reaches_not_of_their_shape_and_a_file_gone_are_holes(tmp_path, monkeypatch):
    monkeypatch.setattr(host, "PROTECTED_PROCS_MAX", 1)
    bad = answer()
    bad[0]["reaches"] = [{"label": "contracts", "pid": "x"}]
    w, clock, _ = make(tmp_path, [inventory(), inventory(given=[given(300, 95), given(301, 300)])],
                       [[answer(), bad]])
    run(w, clock, 2)
    holes = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert any("1 record(s) of the process events let go at their bound of 1 pids" in h for h in holes)
    assert any('1 reach(es) of the protected place "contracts" in the helper\'s answer were not of their shape' in h
               for h in holes)
    Path(w.dir, protected.PLACES_NAME).unlink()
    w.reader = lambda: inventory()
    run(w, clock, 1)
    holes = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert 'round 3: the protected place "contracts" is NOT protected: the places file is gone after it named it' in holes
    w.finish()


def test_a4_the_watch_asks_once_more_before_it_stops_its_helper(tmp_path):
    w, clock, made = make(tmp_path, [inventory()], [[answer(), answer([reach(95, t=1015.0), reach(9999, t=1015.0)])]])
    run(w, clock, 1)
    assert not w.protected_state["feeds"]
    w.finish()
    assert len(made[0].script) == 0 and made[0].stopped   # the last asking came before the stop
    lines = records(w.protected_state["feeds"][TREE].path)
    assert [l["input_meta"]["pid"] for l in lines] == [95, 95]   # placed by the last round's record, judged at the end
    assert [f for f in w.source_findings if f["rule_id"] == "PROTECTED-PATH"]
    assert any("at the end, 1 reach(es)" in h["detail"] and "read at the last asking" in h["detail"] for h in w.holes)


def test_c10_g3_an_answer_not_of_its_line_is_a_hole_by_the_label_and_no_place_is_watched_until_a_good_one(tmp_path):
    bad = ({"v": 1, "ask": 1, "reaches": {}, "places": [], "more": False, "counts": {}}, None)
    w, clock, _ = make(tmp_path, [inventory()] * 3, [[answer(), bad, answer()]])
    run(w, clock, 3)
    holes = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert holes == ['round 2: the protected place "contracts" is NOT protected: %s' % protected.EPISODE_NOT_A_LINE]
    assert 'round 3: the protected place "contracts" is watched again (from this round; before it, it was not)' in (
        w.protected_state["said"])
    w.finish()


def test_c10_g4_reaches_waiting_for_a_place_no_longer_named_are_counted_and_said(tmp_path):
    w, clock, made = make(tmp_path, [inventory()] * 2, [[answer([reach(7777)])], [answer(places=[
        ("keys", "watched", None)])]])
    run(w, clock, 1)
    assert w.protected_state["pending"]
    Path(w.dir, protected.PLACES_NAME).write_text(json.dumps({"v": 1, "places": [{"label": "keys",
                                                                                  "path": "/srv/keys"}]}),
                                                  encoding="utf-8")
    run(w, clock, 1)
    holes = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert any('1 reach(es) waiting for the process events\' word, of the protected place(s) "contracts" no longer'
               ' named this round: not judged' in h for h in holes)
    assert not w.protected_state["pending"] and w.protected_state["unnamed"] == 1
    text, _ = w.finish()
    assert "waiting for the process events' word for a place no longer named, not judged: 1" in text


# --- P4.3 (ADR-0014 E-2): the names inside a place, kept on the machine ------------------------------------------

SECRET_NAME = "/srv/contracts/2026/offer-of-host.example.pdf"


def kept_lines(w):
    path = Path(w.dir, host.PROTECTED_KEPT_NAME)
    return [json.loads(x) for x in path.read_text(encoding="ascii").splitlines()] if path.exists() else []


def everything_but_the_record(w, tmp_path):
    """Every file under the watch's home and the temporary folder but the record of the reaches kept (and its older
    one): what the watch writes, sends or shows."""
    out = []
    for p in sorted(Path(tmp_path).rglob("*")):
        if p.is_file() and not p.name.startswith(host.PROTECTED_KEPT_NAME):
            out.append(p.read_bytes().decode("utf-8", "replace"))
    return "\n".join(out)


@pytest.mark.parametrize("said", [None, False])
def test_p43_e2_names_not_to_leave_lines_hold_no_path_both_rules_fire_and_the_record_keeps_it_whole(tmp_path, said):
    w, clock, made = make(tmp_path, [inventory(), inventory(), inventory()],
                          [[answer(), answer([reach(95, SECRET_NAME), reach(5100, SECRET_NAME, ("removed",))]),
                            answer()]], places=None)
    place = {"label": "contracts", "path": "/srv/contracts"}
    if said is not None:
        place["names_leave"] = said
    Path(w.dir, protected.PLACES_NAME).write_text(json.dumps({"v": 1, "places": [place]}), encoding="utf-8")
    run(w, clock, 3)
    lines = records(w.protected_state["feeds"][TREE].path)
    assert len(lines) == 2 and all("path" not in l["input_meta"] for l in lines)
    assert lines[0]["input_meta"]["names"] == protected.NAMES_KEPT and lines[0]["input_meta"]["label"] == "contracts"
    (f,) = [f for f in w.source_findings if f["rule_id"] == "PROTECTED-PATH"]
    (u,) = [f for f in w.findings if f["rule_id"] == "PROTECTED-PATH-UNPLACED"]
    assert u["pid"] == 5100 and f["severity"] == "high"
    text, code = w.finish()
    assert code == 1 and "kept whole in" in text and "never sent): 2; not kept: 0" in text
    kept = kept_lines(w)
    assert [(k["placed"], k["seq"], k["reach"]["path"], k["reach"]["pid"]) for k in kept] == [
        (True, 1, SECRET_NAME, 95), (False, kept[1]["seq"], SECRET_NAME, 5100)]
    assert kept[0]["session_id"] == "paths-87" and kept[1]["session_id"] == host.SESSION and "leave" not in kept[0][
        "reach"]
    unplaced = [l for r in records(w.rounds_path) for l in r["lines"] if l.get("tool") == "file"]
    assert unplaced and unplaced[0]["seq"] == kept[1]["seq"] and "path" not in unplaced[0]["input_meta"]
    if hasattr(os, "geteuid"):
        assert stat.S_IMODE(os.stat(Path(w.dir, host.PROTECTED_KEPT_NAME)).st_mode) == 0o600
    elsewhere = everything_but_the_record(w, tmp_path)
    for part in (SECRET_NAME, "offer-of-host", "2026/offer"):
        assert part not in elsewhere   # no line, inventory, state, round record, event or report holds it
    state = json.loads(Path(w.state_path).read_text(encoding="ascii"))["host"]["protected"]
    assert state["kept"] == {"record": host.PROTECTED_KEPT_NAME, "written": 2, "unwritten": 0, "turned": 0}


def test_p43_e2_where_the_names_may_leave_the_line_holds_the_path_as_before_and_nothing_is_kept_apart(tmp_path):
    w, clock, made = make(tmp_path, [inventory(), inventory()], [[answer(), answer([reach(95, SECRET_NAME)])]],
                          places=None)
    Path(w.dir, protected.PLACES_NAME).write_text(json.dumps({"v": 1, "places": [
        {"label": "contracts", "path": "/srv/contracts", "names_leave": True}]}), encoding="utf-8")
    run(w, clock, 2)
    (pre, post) = records(w.protected_state["feeds"][TREE].path)
    assert pre["input_meta"]["path"] == SECRET_NAME and "names" not in pre["input_meta"]
    assert [f["rule_id"] for f in w.source_findings] == ["PROTECTED-PATH"] and kept_lines(w) == []
    assert not Path(w.dir, host.PROTECTED_KEPT_NAME).exists()
    w.finish()


def test_p43_e2_the_record_is_turned_over_at_its_bound_and_one_open_to_others_is_not_written_but_said(
        tmp_path, monkeypatch):
    monkeypatch.setattr(host, "PROTECTED_KEPT_MOST", 600)
    w, clock, _ = make(tmp_path, [inventory()] * 5, [[answer(), answer([reach(95, SECRET_NAME)]),
                                                      answer([reach(95, SECRET_NAME, ("written",))]),
                                                      answer([reach(95, SECRET_NAME, ("removed",))]), answer()]])
    run(w, clock, 3)
    record = Path(w.dir, host.PROTECTED_KEPT_NAME)
    older = Path(str(record) + host.OLDER_SUFFIX)
    assert older.exists() and len(kept_lines(w)) == 1 and w.protected_state["kept_turned"] == 1
    assert any("was turned over at" in x for x in w.protected_state["said"])
    if hasattr(os, "geteuid"):   # open to others: not written to, a hole by the label, the line still written
        os.chmod(record, 0o644)
        monkeypatch.setattr(host, "PROTECTED_KEPT_MOST", 1 << 20)   # not turned over this time
        run(w, clock, 1)
        assert len(kept_lines(w)) == 1 and w.protected_state["kept_unwritten"] == 1
        assert any("could not be kept in the watch's own record" in h["detail"] and '"contracts"' in h["detail"]
                   and "mode 0644" in h["detail"] for h in w.holes)
        assert len(records(w.protected_state["feeds"][TREE].path)) == 6
    w.finish()


def test_p43b_g7_g8_a_place_of_the_watch_s_home_is_not_protected_and_a_cut_record_line_is_ended(tmp_path):
    w, clock, made = make(tmp_path, [inventory()] * 3, [[answer(), answer([reach(95, SECRET_NAME)]), answer()]],
                          places=None)
    Path(w.dir, protected.PLACES_NAME).write_text(json.dumps({"v": 1, "places": [
        {"label": "contracts", "path": "/srv/contracts"}, {"label": "home", "path": str(tmp_path)}]}),
        encoding="utf-8")
    record = Path(w.dir, host.PROTECTED_KEPT_NAME)
    record.write_bytes(b'{"a line a failed write cut short')   # G-8: ended before the next is written
    if hasattr(os, "geteuid"):
        os.chmod(record, 0o600)
    run(w, clock, 3)
    assert json.loads(made[0].line[len("places "):]) == [{"label": "contracts", "path": "/srv/contracts"}]
    assert w.protected_state["places"]["home"]["why"] == protected.WATCH_HOME
    assert any('"home" is NOT protected: ' + protected.WATCH_HOME in h["detail"] for h in w.holes)
    lines = record.read_bytes().split(b"\n")
    assert lines[0] == b'{"a line a failed write cut short' and json.loads(lines[1])["reach"]["path"] == SECRET_NAME
    w.finish()


# --- Raqib 2, P4.4b (ADR-0014 I-10): the four small things of P4.3b's fixes ------------------------------------------

def test_i10_g3_a_place_that_names_the_watch_s_home_by_another_of_its_names_is_not_protected(tmp_path):
    """The watch's own home compared by what each resolves to: a place reached through a link to the home is the
    home's (on Windows, a short name made long by the system's own realpath, the same function)."""
    other = tmp_path / "another-name"
    os.symlink(str(tmp_path), str(other))
    w, clock, made = make(tmp_path, [inventory()] * 2, [[answer(), answer()]], places=None)
    Path(w.dir, protected.PLACES_NAME).write_text(json.dumps({"v": 1, "places": [
        {"label": "contracts", "path": "/srv/contracts"}, {"label": "home", "path": str(other / "home" / "x")}]}),
        encoding="utf-8")
    run(w, clock, 2)
    assert json.loads(made[0].line[len("places "):]) == [{"label": "contracts", "path": "/srv/contracts"}]
    assert w.protected_state["places"]["home"]["why"] == protected.WATCH_HOME
    assert protected.at_home_resolved(str(other / "home"), str(tmp_path / "home"))
    assert not protected.at_home_resolved("/srv/contracts", str(tmp_path / "home"))
    assert not protected.at_home_resolved("/srv/x", "/home", resolve=lambda p: (_ for _ in ()).throw(OSError(5, "x")))
    w.finish()


SECRET_ERROR = "/srv/contracts/2026/offer-of-host.example"   # a name inside the place, as an error's own text holds it


def test_i10_g1_no_name_from_inside_a_place_leaves_by_anything_the_host_s_watch_writes_for_the_linux_feed(tmp_path):
    """G-1 for the Linux feed at the host watch's level, as test_winprotected holds it for Windows': one watch whose
    helper could not be made, with an error whose text holds a name from inside the place; one whose reaches name it
    (names kept; one by a program whose place could not be known); then everything each watch writes - its lines,
    holes, state, record of rounds, events and report, which the agent's beat reads its places from - holds none of
    it; the watch's own record of the reaches kept on the machine holds it whole."""
    def failing(line):
        raise OSError(5, "Input/output error", SECRET_ERROR)
    watches = []
    for name, factory in (("failed", failing), ("reached", lambda line: Stand(line, [
            answer(), answer([reach(95, SECRET_ERROR + "/inside-name.txt"),
                              reach(5100, SECRET_ERROR + "/inside-name.txt", ("removed",),
                                    program=protected.PROGRAM_UNKNOWN)]), answer()], []))):
        feed = iter([inventory()] * 4)
        clock = Clock()
        notifier = make_notifier(FakeRunner())
        notifier.host = True
        w = host.HostWatch(lambda feed=feed: next(feed), CATALOG, RULES, notifier, every=10, out=io.StringIO(),
                           err=io.StringIO(), clock=clock, wall=lambda clock=clock: WALL0 + clock.t - 1000.0,
                           home=str(tmp_path / name), platform="linux", sysmon=lambda: (False, "test: no Sysmon"),
                           protected=factory)
        Path(w.dir, protected.PLACES_NAME).write_text(json.dumps({"v": 1, "places": [
            {"label": "contracts", "path": "/srv/contracts"}]}), encoding="utf-8")
        run(w, clock, 4)
        w.finish()
        watches.append(w)
    assert any("OSError: EIO" in h["detail"] for h in watches[0].holes)   # said by its kind alone
    written = everything_but_the_record(watches[0], tmp_path)
    for part in (SECRET_ERROR, "offer-of-host", "inside-name"):
        assert part not in written, part
    assert "inside-name" in Path(watches[1].dir, host.PROTECTED_KEPT_NAME).read_text(encoding="ascii")


# --- P13.4 (ADR-0027): a refusal through the watch as it is -----------------------------------------------------------

AGENT_TREE = (95, "claude", STARTED)   # P13.5 (A-1): in the same fixture, a tree known by its program's own name


def refused_reach(pid, tree=AGENT_TREE, **kw):
    return dict(reach(pid, done=(protected.OPENING_REFUSED,), **kw),
                refused={"tree": list(tree), "image": "claude", "depth": 0})


class Handed(Stand):
    """The stand-in client, handed the watch's record too."""
    ready, proc = True, None

    def hand(self, line):
        self.__dict__.setdefault("handed", []).append(line)
        return True


def test_p134_the_watch_s_own_record_reaches_the_helper_and_a_refusal_is_a_line_of_the_agent_s_tree(tmp_path):
    ended = protected.STOPPED_ANSWERING
    answers = [answer(), answer([refused_reach(95)]), answer()]
    for i, (got, _) in enumerate(answers):
        got["places"][0]["refusing"] = ended if i == 2 else True
        got["counts"]["refusing"] = {"late": 2 if i else 0, "late_held": 0, "overflow": 0,
                                     "ended": ended if i == 2 else None}
    w, clock, made = make(tmp_path, [inventory()] * 3, [answers])
    make_client = w.protected.make
    w.protected.make = lambda line: Handed(line, make_client(line).script, made)
    st = w.protected_state
    record = lambda: (st["members"], st["procs"], st["sampled"], w.trees)   # noqa: E731
    w.protected.refusing(["contracts"], record, own=[4242])   # the switch, in a test
    run(w, clock, 3)
    held, past = protected.read_held(made[-1].handed[-1])
    assert held[95] == (100, {"tree": [95, "claude", STARTED], "image": "claude", "depth": 0}) and past == 0
    # P13.5 (A-1): the tree above it is one that the address it talks to alone names, as a person's browser's may be
    assert protected.tree_class(w.trees[TREE]) == protected.TREE_ENDPOINT and 87 not in held
    assert set(protected.read_beside(made[-1].handed[-1])[0]) == {os.getpid(), 4242}   # A-9: the product's own
    pre, post = records(st["feeds"][AGENT_TREE].path)
    assert pre["input_meta"]["done"] == "opening refused" and pre["input_meta"]["pid"] == 95
    assert pre["input_meta"]["refused_tree"] == "claude (pid 95)" and post["ok"] is False
    assert any("opening(s) refused" in x and "claude (pid 95)" in x for x in st["said"])
    holes = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE]
    assert len(holes) == 2 and "let go for want of time" in holes[0] and ended in holes[1]
    text, _ = w.finish()
    assert '"contracts": watched' in text and "/srv/" not in json.dumps([st["said"], holes])
    assert "a listener of its that refuses an agent's opening" in text and "it refuses nothing" not in text
    # P13.5 (A-5): what the refusing counted is in the watch's state and its report, whole
    kept = json.loads(json.dumps(w.protected_word()))["counts"]["refusing"]
    assert (kept["late"], kept["ended"]) == (2, 1) and "the refusing, since the watch began" in text


# --- P13.5 (ADR-0027 Amendment A): the same through the watch as it is ------------------------------------------------

def switched_on(tmp_path, rounds, answers):
    w, clock, made = make(tmp_path, rounds, [answers])
    make_client = w.protected.make
    w.protected.make = lambda line: Handed(line, make_client(line).script, made)
    st = w.protected_state
    w.protected.refusing(["contracts"], lambda: (st["members"], st["procs"], st["sampled"], w.trees))
    return w, clock, made, st


def refusing_answer(now=True, reaches=(), **counts):
    got, why = answer(reaches)
    got["places"][0]["refusing"] = now
    got["counts"]["refusing"] = dict({"ended": None}, **counts)
    return got, why


def test_p135_a1_of_a_person_s_desktop_nobody_is_held_neither_browser_editor_nor_the_shell_in_its_terminal(tmp_path):
    """The engine's own fixture of a desktop, by the watch's own record: the browser and one editor are marked benign,
    the other editor is a tree the inventory alone makes, and the shell in its terminal is that tree's."""
    inv = host_fixtures.inventory("benign/linux-desktop", CATALOG)
    for n, c in enumerate(inv["candidates"]):
        c["started"] = "boot+%d" % (100 + n)
        for a in c.get("acts") or ():
            a["started"] = "boot+%d" % (200 + a["pid"])
    inv["processes"] = [{"pid": a["pid"], "image": a.get("image"), "started": a["started"]}
                        for c in inv["candidates"] for a in [c] + list(c.get("acts") or ())]
    w, clock, made, st = switched_on(tmp_path, [inv] * 3, [refusing_answer()] * 3)
    run(w, clock, 3)
    seen = {key[1]: protected.tree_class(entry) for key, entry in w.trees.items()}
    assert seen == {"firefox": protected.TREE_BENIGN, "code": protected.TREE_BENIGN,
                    "jetbrains-toolbox": protected.TREE_INVENTORY}
    shell = next(pid for pid, rows in st["members"].items() if any(row[3] == "bash" for row in rows))
    # what the watch's placing calls an agent's - as its lines still say - is more than what may be refused
    assert protected.place(shell, None, None, None, st["members"], {}, st["sampled"])[0] == protected.AGENT
    assert protected.read_held(made[-1].handed[-1]) == ({}, 0)
    assert set(protected.read_beside(made[-1].handed[-1])[1]) == {key[0] for key in w.trees if key[1] in (
        "firefox", "code")}   # and what is below those is let go whoever began them
    w.finish()


def test_p135_a5_each_change_of_a_place_is_a_line_of_the_watch_and_the_last_is_what_is_true(tmp_path):
    why = protected.MARK_REFUSED % ("the asking mark", "ENOSPC")
    turns = [True, why, True, why, protected.STOPPED_ANSWERING]
    w, clock, _, st = switched_on(tmp_path, [inventory()] * 5, [
        refusing_answer(now, ended=now if now == protected.STOPPED_ANSWERING else None, late=5 * i, untold_end=i // 4)
        for i, now in enumerate(turns)])
    said = []
    for _ in turns:
        run(w, clock, 1)
        said.append([x for x in st["said"] if '"contracts"' in x and "refused" in x][-1])
    assert ["round %d:" % (i + 1) in x for i, x in enumerate(said)] == [True] * 5   # a line of its own, each time
    assert ["is refused to agents" in x for x in said] == [True, False, True, False, False]
    holes = [h["detail"] for h in w.holes if h["kind"] == host.PROTECTED_HOLE and "NOT refused" in h["detail"]]
    assert len(holes) == 2 and "ENOSPC" in holes[0] and protected.STOPPED_ANSWERING in holes[1]   # a kind each
    assert "told to nobody, by its last word: 1" in holes[1]
    word = w.protected_word()["counts"]["refusing"]
    assert (word["late"], word["ended"], word["untold_end"]) == (20, 1, 1)   # each hole after the first is folded
    w.finish()


def test_p135_a8_a_refusal_is_a_line_of_the_tree_it_was_refused_by_whatever_the_record_says_of_it_now(tmp_path):
    w, clock, _, st = switched_on(tmp_path, [inventory(sampled=(555,))] * 4, [
        refusing_answer(), refusing_answer(reaches=[refused_reach(555), refused_reach(4999),
                                                   refused_reach(556, tree=(77, "codex", "boot+7"))]),
        refusing_answer(), refusing_answer()])
    run(w, clock, 4)
    lines = [x for x in records(st["feeds"][AGENT_TREE].path) if x["phase"] == "pre"]
    # one the sample shows outside every tree now, one no record holds: both of the tree they were refused by
    assert [x["input_meta"]["pid"] for x in lines] == [555, 4999] and st["nobody"] == 0
    assert all(x["input_meta"]["refused_tree"] == "claude (pid 95)" for x in lines)
    # of a tree the watch holds no more: a line all the same, of the record, with the tree it was refused by
    kept = [x for x in records(w.rounds_path) if isinstance(x, dict) for x in x.get("lines") or ()
            if x.get("phase") == "pre" and (x.get("input_meta") or {}).get("refused_tree") == "codex (pid 77)"]
    assert [x["input_meta"]["pid"] for x in kept] == [556]
    assert kept[0]["input_meta"]["unplaced"] == protected.REFUSED_TREE_GONE
    w.finish()
