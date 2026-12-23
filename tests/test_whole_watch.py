"""ADR-0014 I-1 (P4.4b): a whole watch with a place a policy named, on Linux, as root - the engine's watch holds real
fanotify marks as root alone. Collected as root on Linux alone (tools/gate.py ROOT_ALONE, read by tests/conftest.py);
where the gate's run is not root's it is not collected and the gate says so in a line of its own; on GitHub's Linux the
workflow runs this file as root, by sudo, in a step of its own, from a checkout another user owns. It holds no skip:
what the service or the engine judges by a folder's owner stands in what the test itself makes, never in the
checkout."""

import io
import json
import os
import socket
import subprocess
import sys
import time

from raqib2 import agent, service
from raqib2 import engine as carried
from raqib2 import policy as policy_
from raqib2 import policy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE_WATCH = ("import sys; sys.path[:0] = [sys.argv[1]]; from raqib import cli; "
                "sys.exit(cli.main(sys.argv[2:]))")   # the engine of engine/, its own command line


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def answering(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            return True
    except OSError:
        return False


PLACE_LABEL = "e2e place"


def test_end_to_end_a_place_named_on_the_console_s_page_is_watched_by_the_service_said_and_shown_then_taken_away(
        tmp_path, monkeypatch):
    """A real console (`server run` on loopback), the real service with the engine's real watch and its helper on
    fanotify: a policy with one place - a folder the test makes - made by the group's page; the service takes it; the
    engine's watch says the place watched; the console's store and its endpoint page show it from what the endpoint
    said; then a policy without the place, made by the page with its reason: the endpoint says it no more, its watch
    holds it no more, and the finding of the act carried its alarm; and at the end the service's stop asks its watch
    by the file alone (ADR-0014 I-2, no signal beside it), and the watch ends closed within the bound."""
    import server_fixtures as fx
    import test_ingest
    import test_policy
    from raqib2.server import store, web, words
    monkeypatch.setitem(web.SCRYPT, "n", 16)
    for name in ("http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY", "no_proxy", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
    place = tmp_path / "protected"
    (place / "inside").mkdir(parents=True)
    (place / "inside" / "a.txt").write_text("made before the policy\n", encoding="ascii")
    url = fx.sqlite_url(tmp_path)
    s_, tenant, application, c = test_ingest.console_of(url)   # the console's own pages, in process, on its store
    _got, token = test_ingest.make_token(c)
    port = free_port()
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONPATH": os.pathsep.join([ROOT, os.path.join(ROOT, "engine")])}
    with open(str(tmp_path / "console.log"), "wb") as console_log:
        console = subprocess.Popen([sys.executable, "-m", "raqib2.cli", "server", "run", "--db", url, "--listen",
                                    "127.0.0.1:%d" % port], stdout=console_log, stderr=subprocess.STDOUT, env=env,
                                   cwd=str(tmp_path))
    s = None
    shift = [0.0, 0.0]   # the wall's clock of the agent, and the service's forward clock, moved on by the test
    monkeypatch.setattr(agent, "now", lambda: time.time() + shift[0])
    try:
        end = time.monotonic() + 120
        while not answering(port) and console.poll() is None and time.monotonic() < end:
            time.sleep(0.2)
        assert answering(port), (tmp_path / "console.log").read_text()
        home = str(tmp_path / "agent")
        agent.Agent(home).enrol("http://127.0.0.1:%d" % port, token, name="loop.example")
        s = service.Supervisor(home, command=[sys.executable, "-I", "-B", "-c", ENGINE_WATCH,
                                              os.path.join(ROOT, "engine"),
                                              "watch", "--host", "--no-page", "--no-notify"],
                               output=subprocess.DEVNULL, out=io.StringIO(), version=lambda: carried.VERSION,
                               mono=lambda: time.monotonic() + shift[1])
        s.prepare()
        s.start()

        def said_until(test, what, bound=120):
            end = time.monotonic() + bound
            while time.monotonic() < end:
                s.look()
                s.policy_look()
                s.send(force=True)
                got = s_.policy_states(tenant, ["loop.example"])["loop.example"]
                if test(got):
                    return got
                time.sleep(0.25)
            raise AssertionError("%s: not said within %d s: %s" % (what, bound, s.out.getvalue()[-3000:]))
        said_until(lambda got: (got["places"] or {}).get("places") == [], "its places, none")   # G-5: said
        page = test_policy.group_page()
        named = c.post(page, data={"form": test_ingest.form_of(c.get(page)), "mine": test_ingest.PASSWORD,
                                   "act": "place-add", "label": PLACE_LABEL, "system": "linux", "path": str(place)})
        assert named.status_code == 200, test_policy.said(named)   # its endpoint said its places: nothing asked
        word = s_.policy(tenant, store.ALL)["word"]
        got = said_until(lambda got: got["said"]["word"] == word and (got["places"] or {}).get("places") == [
            {"label": PLACE_LABEL, "state": "watched", "why": None, "cut": False}], "the place watched")
        assert got["places"]["other"] == 0
        with open(os.path.join(service.engine_home(home), policy_.RAQIB_DIR, policy_.HOST_NAME, policy_.PLACES_NAME),
                  "rb") as handle:   # handed to the watch, the names kept on the machine
            assert json.loads(handle.read()) == {"v": 1, "places": [{"label": PLACE_LABEL, "names_leave": False,
                                                                       "path": str(place)}]}
        state, _words = service.read_state(service.engine_state(home))
        assert [(p["label"], p["state"]) for p in state["host"]["protected"]["places"]] == [(PLACE_LABEL, "watched")]
        shown = c.get("/endpoint?name=loop.example").text   # from what it said
        assert PLACE_LABEL in shown and words.STATES["watched"] in shown
        assert words.places_not_watched_there("linux") not in shown
        gone = test_policy.act(c, page, act="place-remove", place="linux:" + PLACE_LABEL,
                               reason="a test: the place taken away")
        assert gone.status_code == 200, test_policy.said(gone)
        after = s_.policy(tenant, store.ALL)["word"]
        last = [f for f in s_.findings(tenant) if f["kind"] == store.POLICY][-1]
        assert last["alarm"] == 1 and words.place_hole_gone(PLACE_LABEL, "linux") in last["detail"]
        shift[0] += service.TAKEN_EVERY + 1   # its beat come
        shift[1] += service.TAKEN_EVERY + 1   # C-6: and the minute after the policy taken before
        said_until(lambda got: got["said"]["word"] == after and got["places"]["places"] == [], "the place said no more")
        with open(os.path.join(service.engine_home(home), policy_.RAQIB_DIR, policy_.HOST_NAME, policy_.PLACES_NAME),
                  "rb") as handle:
            assert json.loads(handle.read()) == {"v": 1, "places": []}

        def unwatched():   # the watch that runs holds the place no more
            state, _words = service.read_state(service.engine_state(home))
            return state is not None and service.state_pid(state) == s.child.pid and not [
                p for p in ((state.get("host") or {}).get("protected") or {}).get("places") or ()
                if p.get("label") == PLACE_LABEL]
        end = time.monotonic() + 120
        while not unwatched() and time.monotonic() < end:
            s.look()
            time.sleep(0.25)
        assert unwatched(), s.out.getvalue()[-3000:]
        assert words.PLACES_SAID_NONE in c.get("/endpoint?name=loop.example").text
        assert [(line["word"], line["taken"]) for line in policy.record_lines(home)] == [(word, True), (after, True)]
        # ADR-0014 I-2: the policy's own stop asked the watch to end, and it ended closed within its bound
        assert ("the engine's watch was asked to end and ended within %d s, its feeds closed as at a person's "
                "interrupt" % service.ASK_WAIT) in s.out.getvalue()
        s.ask_by_signal = False   # the stop by the file alone, the means a Windows service has: measured here too
        s.stop()
        assert ("the engine's watch was asked to end and ended within %d s" % service.ASK_WAIT) in [
            line for line in s.out.getvalue().splitlines() if "the service stopped at" in line][-1]
        s = None
    finally:
        if s is not None:
            s.stop()
        console.terminate()
        try:
            console.wait(30)
        except subprocess.TimeoutExpired:
            console.kill()
            console.wait(30)
        s_.close()
