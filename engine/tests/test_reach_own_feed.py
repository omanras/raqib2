"""Raqib 2, ADR-0015 Amendment C (P4.6), the engine's part. C-1: the rules of a protected place's reach judge the
watch's own feed of reaches alone; a line of a tree's own feed (a file a person's own program may write) that holds
what those rules match is counted and said in a note of its own, never a finding of a reach - both sides held here.
C-2: how many times an asking of a stop that stays was found again is in the watch's state. C-4: the tray takes a
menu of its owner's own - lines said (grayed), a separator, its own items and actions - made safe to show."""
import io
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from raqib import host, tray  # noqa: E402
from hostthreads import raqib_threads_end  # noqa: E402,F401  (every HostWatch ended, no thread leaked)
from test_protected_watch import RULES, TREE, _home, answer, inventory, make, reach, records, run  # noqa: E402,F401


def test_c1_the_reaches_rules_are_those_of_the_watch_s_feed_of_reaches_alone():
    ids = {r.id for r in RULES}
    assert set(host.PROTECTED_RULES) <= ids
    assert not set(host.PROTECTED_RULES) & {r.id for r in host.source_rules(RULES)}   # a tree's own feed
    assert not set(host.PROTECTED_RULES) & {r.id for r in host.source_rules(RULES, host_lines=True)}
    assert set(host.PROTECTED_RULES) <= {r.id for r in host.source_rules(RULES, reaches=True)}   # the watch's own
    assert {r.id for r in host.source_rules(RULES)} == {r.id for r in host.source_rules(RULES, reaches=True)} - set(
        host.PROTECTED_RULES)   # every other rule judges a tree's own feed as before


def test_c1_a_line_of_a_tree_s_own_feed_that_the_rule_would_match_is_counted_and_said_never_a_finding(tmp_path):
    w, clock, _made = make(tmp_path, [inventory(), inventory()], [[answer(), answer([reach(95)])]])
    run(w, clock, 2)
    paths = w.protected_state["feeds"][TREE]
    line = records(paths.path)[0]   # the watch's own line of a reach: judged by the rule (the one side)
    assert [f["rule_id"] for f in w.source_findings if f["rule_id"] in host.PROTECTED_RULES] == ["PROTECTED-PATH"]
    assert w.reach_lines_held() == 0 and not [n for n in w.notes if "ADR-0015 C-1" in n]
    # the other side: the same line, and one not placed, written in a file of the tree's own (as a person's program
    # may write its own hooks trace) - no finding of a reach, a count and a note that holds nothing of the line
    own = tmp_path / "own-trace.jsonl"
    forged = [dict(line, session_id="hooks-1", seq=1), dict(line, session_id="hooks-1", seq=2,
                                                            input_meta=dict(line["input_meta"], placed=False)),
              dict(line, session_id="hooks-1", seq=3, tool="Bash")]   # the third matches no rule of a reach
    own.write_text("".join(json.dumps(x) + "\n" for x in forged), encoding="ascii")
    src = w.sources[TREE]
    feed = host.Feed(str(own), w.src_rules, 0)
    src.feeds.append(feed)
    before = len(w.source_findings)
    feed.poll()
    w._judge_feed(clock(), TREE, src, feed, False)
    assert not [f for f in w.source_findings[before:] if f["rule_id"] in host.PROTECTED_RULES]
    assert w.reach_lines_held() == 2
    (note,) = [n for n in w.notes if "ADR-0015 C-1" in n]
    assert "2 line(s) of the tree's own feed hold what the rules of a protected place's reach match" in note
    for held in ("contracts", "claude", "/srv/", str(own), "offer"):
        assert held not in note, held   # nothing of the line, nor of the file
    with open(str(own), "a", encoding="ascii") as handle:   # it grows: the one note, its count the latest
        handle.write(json.dumps(dict(line, session_id="hooks-1", seq=4)) + "\n")
    feed.poll()
    w._judge_feed(clock(), TREE, src, feed, False)
    assert [n for n in w.notes if "ADR-0015 C-1" in n] == [note.replace("2 line(s)", "3 line(s)")]
    assert not [f for f in w.source_findings[before:] if f["rule_id"] in host.PROTECTED_RULES]
    text, _code = w.finish()
    assert "NOT judged by them (they judge the watch's own feed of reaches alone): 3" in text
    state = json.loads(Path(w.state_path).read_text(encoding="ascii"))
    assert state["host"]["protected"]["own_feed"] == 3


def test_c2_the_count_of_an_asking_s_repeats_is_in_the_watch_s_state(tmp_path, monkeypatch):
    from test_asked_stop import asking
    from test_host import make_host
    w, clock = make_host(tmp_path, ["linux"] * 50, every=1)
    path = os.path.join(host.host_dir(str(tmp_path / "home")), host.STOP_ASKED_NAME)
    asked = host.StopAsked(path, pid=4242)
    monkeypatch.setattr(asked, "_removed", lambda: "PermissionError")   # a home the watch may no longer write
    running = host.Running(w, None, w.notifier, None, True, {}, io.StringIO(), io.StringIO(), no_page=True,
                           asked=asked)
    w.port, w.url = {"warning": None}, None
    asking(path, 99)
    looked = []

    def sleep(s):
        clock.t += s
        looked.append(clock.t)
        if len(looked) == 5:
            state = json.loads(Path(w.state_path).read_text(encoding="ascii"))
            looked.append(state["host"]["stop_asked_again"])
            raise KeyboardInterrupt
    monkeypatch.setattr(host, "_sleep", sleep)
    assert host.loop(running) is None
    assert looked[-1] == 4 and asked.counted() == 4   # five looks: said at the first, found again at four, the state
    text, _code = host.conclude(running, None)
    state = json.loads(Path(w.state_path).read_text(encoding="ascii"))
    assert state["host"]["stop_asked_again"] == 4   # the final state holds it, as its last note says it
    assert "was found again 4 time(s) after it was said" in running.out.getvalue()


def test_c4_a_menu_of_the_owner_s_own_is_made_safe_and_its_items_are_its_own():
    entries = tray.given_entries([(0, "the service runs; R&D\tnotes"), None, (7, "End"), (True, "x"), "said",
                                  (0, "y" * 300)] + [(0, "more")] * 40)
    assert entries[:5] == [(0, "the service runs; R&&D notes"), (None, ""), (7, "End"), (0, "x"), (0, "said")]
    assert len(entries) == tray.GIVEN_MOST and len(entries[5][1]) == tray.GIVEN_TEXT_MOST
    assert tray.menu_action(7, {7: "quit"}) == "quit" and tray.menu_action(7) is None
    assert tray.menu_action(tray.ID_QUIT) == "quit"   # the engine's own menu, as before

    class Api:
        def __init__(self):
            self.appended = []

        def CreatePopupMenu(self):
            return 5

        def AppendMenuW(self, menu, flags, item, label):
            self.appended.append((flags, item, label))

        def POINT(self):
            return type("P", (), {"x": 0, "y": 0})()

        def GetCursorPos(self, _p):
            return True

        def SetForegroundWindow(self, _h):
            return True

        def TrackPopupMenu(self, *_a):
            return 7

        def PostThreadMessageW(self, *_a):
            return True

        def DestroyMenu(self, _m):
            return True

        def DefWindowProcW(self, *_a):
            return 0

    api = Api()
    api.ctypes = type("C", (), {"byref": staticmethod(lambda x: x)})
    chosen = []
    t = tray.Tray(chosen.append, platform="win32", api=api, menu=lambda: [(0, "a line"), None, (7, "End")],
                  actions={7: "quit"}, left="menu")
    t._wndproc(1, tray.WM_TRAY, 0, tray.WM_LBUTTONUP)   # a left click opens its menu too
    assert chosen == ["quit"] and api.appended == [(tray.MF_STRING | tray.MF_GRAYED, 0, "a line"),
                                                   (tray.MF_SEPARATOR, 0, None), (tray.MF_STRING, 7, "End")]
    t2 = tray.Tray(chosen.append, platform="win32", api=Api())
    t2._wndproc(1, tray.WM_TRAY, 0, tray.WM_LBUTTONUP)
    assert chosen == ["quit", "show"]   # the engine's own tray: as before


def test_d11_the_feeds_the_watch_s_own_roads_make_carry_no_rule_of_a_reach_and_a_hooks_line_is_counted(tmp_path):
    """ADR-0015 D-11 (F-13): the feeds made by the watch's own roads - an attached hooks trace (a person's own file)
    and the host's record of a tree - never carry the reaches' rules; a line a person writes into the hooks trace
    that the rule would match is counted and said, never a finding of a reach."""
    import test_host_sources as hs
    home = tmp_path / "hs-home"
    home.mkdir()
    project = tmp_path / "proj"
    project.mkdir()
    w, clock = hs.make_host(home, [hs.moved("linux", project, pid=95)] * 3, attach_hooks=True)
    hs.rounds(w, clock, 1)
    src = w.sources[next(k for k in w.sources if k[0] == 95)]
    assert src.kind == "hooks" and len(src.feeds) == 2   # the hooks trace and the host's record, by its own road
    for source in w.sources.values():
        for feed in source.feeds:
            assert not set(host.PROTECTED_RULES) & {r.id for r in feed.rules}, (source.kind, feed.path)
    line = {"ts": "2026-11-04T10:00:00.000Z", "seq": 1, "session_id": "s1", "phase": "pre", "tool": "file",
            "source": "os", "cwd": str(project), "input_meta": {"label": "contracts", "placed": True, "pid": 95,
                                                                 "image": "claude", "done": "read", "kind": "file"}}
    with open(src.feeds[0].path, "a", encoding="ascii") as handle:   # the person's own trace
        handle.write(json.dumps(line) + "\n")
    w.tick()
    assert not [f for f in w.source_findings if f["rule_id"] in host.PROTECTED_RULES]
    assert w.reach_lines_held() == 1 and [n for n in w.notes if "its hooks source: 1 line(s)" in n]
    w.finish()
    state = json.loads(Path(w.state_path).read_text(encoding="ascii"))
    assert state["host"]["reach_lines_held"] == 1


def test_d9_what_c1_keeps_for_each_feed_and_tree_is_bounded_and_what_passes_is_counted_and_said(tmp_path, monkeypatch):
    monkeypatch.setattr(host, "REACH_HELD_MOST", 3)
    monkeypatch.setattr(host, "REACH_SAID_MOST", 2)
    w, clock, _made = make(tmp_path, [inventory(), inventory()], [[answer(), answer([reach(95)])]])
    run(w, clock, 2)
    line = records(w.protected_state["feeds"][TREE].path)[0]
    src = w.sources[TREE]
    for n in range(6):   # six feeds of six trees' words, each with one line the rule would match
        own = tmp_path / ("own-%d.jsonl" % n)
        own.write_text(json.dumps(dict(line, session_id="hooks-%d" % n, seq=1)) + "\n", encoding="ascii")
        feed = host.Feed(str(own), w.src_rules, 0)
        feed.poll()
        w._reach_lines((n, "tree-%d" % n, "boot+1"), src, feed)
    assert len(w.reach_held) == 3 and w.reach_held_folded == 3 and w.reach_lines_held() == 6   # nothing lost
    notes = [x for x in w.notes if "ADR-0015 C-1" in x]
    assert len(notes) == 3 and notes[-1].startswith("more trees' feeds hold line(s)") and notes[-1].endswith(
        "is in the sum: 6 (ADR-0015 C-1, D-9)")
    assert len(w.reach_said) == 3
    w.finish()
