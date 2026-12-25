"""ADR-0015 decision 9 (P4.5): the road on Linux as root - the socket in a folder of root's own, callers of other numbers
each answered with its own notices alone by the kernel's word of who calls, and the app's check that its other end is
the system's. Collected as root on Linux alone once the Table names this file in the gate's list (tools/gate.py
ROOT_ALONE, read by tests/conftest.py); it holds no skip. The callers are children of this test made to run as made-up
numbers that hold no account; each imports raqib2/notice.py (the standard library alone) from a copy of its own in a
folder anyone may read, so that nothing of the checkout's owner is asked.

ADR-0028 decision 1 (P14.1): the tests that give a file away to another user are here too, at the end, whole as they were
in tests/test_stores.py (ADR-0023 A-17, A-18) and tests/test_install_linux.py: root alone can do it, and this is the file
the gate collects as root alone, says where it is not, and GitHub's Linux runs as root in a step of its own."""

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

from raqib2 import notice
from test_install_linux import lab, refused_and_nothing_installed   # noqa: F401

ALICE, BOB, NOBODY_HERE = 4321, 4322, 4323   # made-up numbers, no account's
TREES = {"101:claude:2026-12-03T10:00:01.000000Z": "uid:%d" % ALICE,
         "202:codex:2026-12-03T10:00:02.000000Z": "uid:%d" % BOB}
CLIENT = ("import json, sys; sys.path.insert(0, sys.argv[1]); import notice\n"
          "try:\n"
          "    print(json.dumps({'answer': notice.ask_socket(sys.argv[3].encode('ascii') + b'\\n', sys.argv[2])}))\n"
          "except notice.NotBelieved as exc:\n"
          "    print(json.dumps({'not believed': str(exc)}))\n"
          "except notice.NotAnswered as exc:\n"
          "    print(json.dumps({'not answered': str(exc)}))\n")
LISTENER = ("import os, socket, sys; s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.bind(sys.argv[1]); "
            "os.chmod(sys.argv[1], 0o666); s.listen(4); print('listening', flush=True)\n"
            "while True:\n"
            "    c, _ = s.accept(); c.sendall(b'{\"v\": 1, \"answer\": \"state\", \"service\": \"runs\"}\\n'); c.close()\n")


def python():
    return os.path.realpath(sys.executable)


def ask_as(uid, code, folder, request="notices 0"):
    done = subprocess.run([python(), "-I", "-B", "-c", CLIENT, code, folder, request], user=uid, group=uid,
                          extra_groups=[], capture_output=True, text=True, timeout=60, cwd="/")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def findings(path):
    with open(path, "a", encoding="ascii") as handle:
        for n, (tree, image) in enumerate(((t, t.split(":")[1]) for t in TREES), 1):
            handle.write(json.dumps({"kind": "finding", "alarm": True, "about": "finding:%d" % n, "severity": "high",
                                     "time": "2026-12-03T10:00:05.000Z", "rule": {"id": "NEW-AGENT"},
                                     "summary": "a sentence no notice holds", "watch": {"run": "r1"},
                                     "subject": {"tree": tree, "image": image}}) + "\n")


def test_as_root_each_caller_of_another_number_is_answered_with_its_own_alone_and_the_app_believes_the_system(
        tmp_path):
    assert os.geteuid() == 0
    base = tempfile.mkdtemp()
    os.chmod(base, 0o755)
    try:
        code = os.path.join(base, "code")
        os.mkdir(code)
        os.chmod(code, 0o755)
        shutil.copy(notice.__file__, os.path.join(code, "notice.py"))
        os.chmod(os.path.join(code, "notice.py"), 0o644)
        events, owners = str(tmp_path / "events.jsonl"), str(tmp_path / notice.OWNERS_NAME)
        open(events, "w").close()
        maker = notice.Maker(events, owners, titles={"NEW-AGENT": "An agent tree appears on the host"})
        maker.look(dict(notice.DEFAULT))
        with open(owners, "w", encoding="ascii") as handle:
            json.dump({"v": 1, "run": "r1", "trees": {k: {"owner": v} for k, v in TREES.items()}}, handle)
        findings(events)
        maker.look(dict(notice.DEFAULT))
        assert maker.counted()["made"] == 2
        folder = os.path.join(base, "run")
        road = notice.Road(lambda caller, request: maker.answer(caller, request, notice.DEFAULT,
                                                                {"watch": "running"}), folder=folder)
        assert road.open() is None
        try:
            info, sock = os.lstat(folder), os.lstat(road.path())
            assert (info.st_uid, info.st_mode & 0o777, sock.st_uid, sock.st_mode & 0o777) == (0, 0o755, 0, 0o666)
            alice = ask_as(ALICE, code, folder)["answer"]
            bob = ask_as(BOB, code, folder)["answer"]
            assert [(n["rule"], n["agent"]) for n in alice["notices"]] == [("NEW-AGENT", "claude")]
            assert [(n["rule"], n["agent"]) for n in bob["notices"]] == [("NEW-AGENT", "codex")]
            assert "codex" not in json.dumps(alice) and "claude" not in json.dumps(bob)
            assert ask_as(NOBODY_HERE, code, folder)["answer"]["notices"] == []
            state = ask_as(BOB, code, folder, "state")["answer"]
            assert state["service"] == "runs" and state["since"] == maker.since and state["newest"] == 1   # A-3
            assert alice["notices"][0]["n"] == bob["notices"][0]["n"] == 1   # each person's own numbers, from one
            assert road.counts["answered"] == 4
        finally:
            road.close()
        # the app's check: a folder another owns; then a folder and a socket made root's by root, whose listening end
        # is another's - each not believed, nothing it says taken
        fake = os.path.join(base, "fake")
        os.mkdir(fake)
        os.chmod(fake, 0o755)
        os.chown(fake, ALICE, ALICE)
        listener = subprocess.Popen([python(), "-I", "-B", "-c", LISTENER, os.path.join(fake, notice.SOCKET_NAME)],
                                    user=ALICE, group=ALICE, extra_groups=[], stdout=subprocess.PIPE, text=True,
                                    cwd="/")
        try:
            assert listener.stdout.readline().strip() == "listening"
            got = ask_as(BOB, code, fake, "state")
            assert "is not the system's own" in got["not believed"]
            os.lchown(os.path.join(fake, notice.SOCKET_NAME), 0, 0)
            os.chown(fake, 0, 0)
            got = ask_as(BOB, code, fake, "state")
            assert got == {"not believed": "the listening end is not the system's own account (it is another's)"}
        finally:
            listener.kill()
            listener.wait(30)
        end = time.monotonic() + 120   # S-1: a wait for an event; its number ends a hang alone
        while os.path.lexists(os.path.join(folder, notice.SOCKET_NAME)) and time.monotonic() < end:
            time.sleep(0.05)
        assert not os.path.lexists(os.path.join(folder, notice.SOCKET_NAME))   # closed, removed
        got = ask_as(ALICE, code, folder, "state")
        assert "there is no socket" in got["not answered"]
    finally:
        shutil.rmtree(base, ignore_errors=True)


def test_as_root_the_service_s_folder_is_made_root_s_and_never_taken_where_another_owns_it(tmp_path):
    base = tempfile.mkdtemp()
    try:
        folder = os.path.join(base, "run")
        os.mkdir(folder)
        os.chmod(folder, 0o755)
        os.chown(folder, ALICE, ALICE)
        road = notice.Road(lambda caller, request: {}, folder=folder)
        assert "is not the service's own" in road.open() and not os.path.lexists(road.path())
        os.chown(folder, 0, 0)
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as other:   # a socket another left: not ours to take
            other.bind(road.path())
        os.lchown(road.path(), ALICE, ALICE)
        assert "is not a socket of the service's own" in road.open() and os.lstat(road.path()).st_uid == ALICE
    finally:
        shutil.rmtree(base, ignore_errors=True)


def test_as_root_the_engine_reads_a_process_s_owner_from_the_kernel_with_its_start_and_root_s_is_no_person():
    """ADR-0015 decision 1, on this machine's own /proc: a child run as a made-up number is that number's; this
    process, root's, is the system's (no person); a process number the start does not match is not read."""
    from raqib import discover, owner
    read = owner.linux_reader()
    child = subprocess.Popen([python(), "-I", "-c", "import time; time.sleep(600)"], user=ALICE, group=ALICE,
                             extra_groups=[], cwd="/")
    try:
        end = time.monotonic() + 120
        while time.monotonic() < end and os.stat("/proc/%d" % child.pid).st_uid != ALICE:
            time.sleep(0.02)
        started = discover.proc_start_times([child.pid])[0][child.pid]
        assert read(child.pid, started) == ("uid:%d" % ALICE, None)
        assert read(child.pid, "2026-01-01T00:00:00.000000Z") == (None, owner.UNREAD)
        mine = discover.proc_start_times([os.getpid()])[0][os.getpid()]
        assert read(os.getpid(), mine) == (None, owner.SYSTEM)
    finally:
        child.kill()
        child.wait(30)


def test_as_root_after_a_hard_end_of_the_watch_its_own_helper_is_looked_for_in_its_group_ended_and_said(tmp_path,
                                                                                                         monkeypatch):
    """P4.5b (ADR-0015 A-9, G-4): the real engine's watch with a place, its helper on the kernel's marks (root alone);
    the watch not let close (no asking waited for): killed, and its own group - its helpers, the product's own children,
    no other program's - looked at, ended and said; nothing of the group left."""
    import io
    from raqib2 import agent, service
    from raqib2 import engine as carried
    from raqib2 import policy as policy_
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    watch = ("import sys; sys.path[:0] = [sys.argv[1]]; from raqib import cli; sys.exit(cli.main(sys.argv[2:]))")
    place = tmp_path / "protected"
    place.mkdir()
    home = str(tmp_path / "agent")
    s = service.Supervisor(home, command=[sys.executable, "-I", "-B", "-c", watch, os.path.join(root, "engine"),
                                          "watch", "--host", "--no-page", "--no-notify"],
                           output=subprocess.DEVNULL, out=io.StringIO(), version=lambda: carried.VERSION)
    s.prepare()
    host = os.path.join(service.engine_home(home), policy_.RAQIB_DIR, policy_.HOST_NAME)
    os.makedirs(host, 0o700, exist_ok=True)
    agent.write_private(os.path.join(host, policy_.PLACES_NAME), json.dumps(
        {"v": 1, "places": [{"label": "g4 place", "names_leave": False, "path": str(place)}]}).encode("ascii"))
    s.start()
    try:
        end = time.monotonic() + 120
        while time.monotonic() < end:
            state, _words = service.read_state(service.engine_state(home))
            places = ((state or {}).get("host") or {}).get("protected") or {}
            if [(p.get("label"), p.get("state")) for p in places.get("places") or ()] == [("g4 place", "watched")]:
                break
            time.sleep(0.25)
        group = s.child.pid
        members = service.group_members(group)
        assert group in members and len(members) >= 2, (members, s.out.getvalue()[-2000:])   # the watch and its helper
        monkeypatch.setattr(service, "ASK_WAIT", 0)   # not let close: its hard end
        s.ask_by_signal = False
        words = s.end_child()
        assert "it was killed (SIGKILL)" in words, words
        assert ("helper(s) of its own left in its group" in words and "were ended with it" in words
                and "NOT seen ended" not in words) or "no helper of its own was left in its group" in words, words
        assert service.group_members(group) == []   # nothing of its group is left
    finally:
        if s.child is not None:
            s.end_child()


def test_as_root_p46_after_every_end_of_the_watch_its_group_is_looked_at_and_what_is_left_ended_and_said(tmp_path):
    """P4.6 (ADR-0015 C-2): the real engine's watch with a place, its helpers on the kernel's marks (root alone). Its
    end of its own (its own process ended by this test, its child) is found by the service's look; then a watch asked
    to end that ends within its bound: after each, what is left of its group is looked for, ended and said, and
    nothing of the group is left. P4.6b (D-2): each while the watch's number is held - ended, not yet reaped."""
    import io
    import signal
    from raqib2 import agent, service
    from raqib2 import engine as carried
    from raqib2 import policy as policy_
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    watch = ("import sys; sys.path[:0] = [sys.argv[1]]; from raqib import cli; sys.exit(cli.main(sys.argv[2:]))")
    place = tmp_path / "protected"
    place.mkdir()
    home = str(tmp_path / "agent")
    s = service.Supervisor(home, command=[sys.executable, "-I", "-B", "-c", watch, os.path.join(root, "engine"),
                                          "watch", "--host", "--no-page", "--no-notify"],
                           output=subprocess.DEVNULL, out=io.StringIO(), version=lambda: carried.VERSION)
    s.prepare()
    host = os.path.join(service.engine_home(home), policy_.RAQIB_DIR, policy_.HOST_NAME)
    os.makedirs(host, 0o700, exist_ok=True)
    agent.write_private(os.path.join(host, policy_.PLACES_NAME), json.dumps(
        {"v": 1, "places": [{"label": "c2 place", "names_leave": False, "path": str(place)}]}).encode("ascii"))

    def watched():
        end = time.monotonic() + 120
        while time.monotonic() < end:
            state, _words = service.read_state(service.engine_state(home))
            places = ((state or {}).get("host") or {}).get("protected") or {}
            if [(p.get("label"), p.get("state")) for p in places.get("places") or ()] == [("c2 place", "watched")] \
                    and (state or {}).get("pid") == s.child.pid:
                return True
            time.sleep(0.25)
        return False
    try:
        for how in ("its own", "asked"):
            if how == "asked":
                end = time.monotonic() + 120   # started again after its own end (its heartbeat no longer fresh)
                while s.child is None and time.monotonic() < end:
                    s.restart_at = time.monotonic() - 1
                    s.look()
                    time.sleep(0.5)
            else:
                s.start()
            assert s.child is not None and watched(), (how, s.out.getvalue()[-2000:])
            group = s.child.pid
            members = service.group_members(group)
            assert group in members and len(members) >= 2, (how, members)   # the watch and its helper(s)
            if how == "its own":
                s.child.send_signal(signal.SIGKILL)   # the test's own child alone: the watch ends by itself
                end = time.monotonic() + 120   # P4.6b (D-2): its end learned as the service learns it, not reaped
                while os.waitid(os.P_PID, group, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None and \
                        time.monotonic() < end:
                    time.sleep(0.05)
                assert s.look() is True
                said = s.out.getvalue()
                # read here as root, one run in six: the helpers had ended of themselves before the service looked -
                # either is the product's true word; that nothing of the group is left is held below
                assert "the engine's watch was ended by SIGKILL (" in said and (
                    "helper(s) of its own left in its group (the protected places' marks among what they hold) were "
                    "ended with it" in said or "no helper of its own was left in its group" in said), said[-2000:]
            else:
                words = s.end_child()
                assert "the engine's watch was asked to end and ended within" in words and (
                    "helper(s) of its own left in its group" in words or
                    "no helper of its own was left in its group" in words), words
                assert "NOT seen ended" not in words, words
            assert service.group_members(group) == [], how   # nothing of its group is left
    finally:
        if s.child is not None:
            s.end_child()


def test_as_root_a_collection_is_told_on_the_socket_before_its_first_part_leaves_whatever_the_policy(tmp_path,
                                                                                                    monkeypatch):
    """ADR-0021 decision 9: the service and its socket - the state's fixed line and the notice of a collection, to
    callers of other numbers, under a policy that shows none, before the first part of it leaves; never its case, its
    reason or who asked."""
    assert os.geteuid() == 0
    import server_fixtures as fx
    import test_collect as collect
    import test_ingest as ingest
    from raqib2 import agent, service
    from raqib2.server import web
    monkeypatch.setitem(web.SCRYPT, "n", 16)
    clock = ingest.Clock()
    monkeypatch.setattr(web, "now", clock)
    monkeypatch.setattr(agent, "now", clock.seconds)
    monkeypatch.setattr(agent, "sleep", clock.sleep)
    base = tempfile.mkdtemp()
    os.chmod(base, 0o755)
    try:
        code = os.path.join(base, "code")
        os.mkdir(code)
        os.chmod(code, 0o755)
        shutil.copy(notice.__file__, os.path.join(code, "notice.py"))
        os.chmod(os.path.join(code, "notice.py"), 0o644)
        s, tenant, application, c, one, events = collect.road(fx.sqlite_url(tmp_path), tmp_path, clock)
        collect.two_hours(one, events, clock, [])
        reason = "a reason no person at the machine reads"
        assert collect.ask(c, "alpha-laptop.example", "2026-11-28T10:00:00.000Z", "2026-11-28T10:59:59.000Z",
                           reason=reason).status_code == 200
        folder = os.path.join(base, "run")
        sup = service.Supervisor(one.home, road=folder)
        monkeypatch.setattr(sup, "setting_now", lambda: {"level": "none", "places_always": False})
        sup.road_look()
        heard = []
        try:
            assert sup.road_stands()

            def tell(entry):
                told = sup.collection_tell(entry)
                heard.append((len([x for x in one.transport.said if x[0] == "collected"]),
                              ask_as(ALICE, code, folder, "state")["answer"],
                              ask_as(BOB, code, folder, "notices 0")["answer"]))
                return told
            clock.t += 61
            assert one.step(said={"collects": 1}, tell=tell) == ("sent", 0)
        finally:
            sup.road_close()
        (parts_before, state, notices) = heard[0]   # A-7: told at the beginning, and again before the part
        assert parts_before == 0 and [x[0] for x in one.transport.said].count("collected") == 1
        for got in (state, notices):
            assert got["not_shown"] == notice.NOT_SHOWN and got["collected"] == [
                "COLLECTED: the organisation collected this machine's watcher's lines from 2026-11-28T10:00:00.000Z "
                "to 2026-11-28T10:59:59.000Z, asked at 2026-11-28T12:00:00.000Z: 0 lines given (being given)"]
            assert reason not in json.dumps(got) and "a case" not in json.dumps(got) and "alpha-admin" not in (
                json.dumps(got))
    finally:
        shutil.rmtree(base, ignore_errors=True)


# --- ADR-0028 decision 1: a file given to another user, which root alone can do -------------------------------

def test_as_root_a_stores_file_of_another_user_s_is_refused_and_a_store_is_made_by_its_directory_s_owner(
        tmp_path, capsys):
    """ADR-0023 A-17: the stores' file's owner checked. A-18: on SQLite a command that makes a store refuses
    where it is not run as the directory's file's owner."""
    assert os.geteuid() == 0
    import server_fixtures as fx
    from raqib2 import cli
    from raqib2.server import store
    url = fx.sqlite_url(tmp_path)
    store.open(url).close()
    places = tmp_path / "stores.txt"
    places.write_text("alpha postgresql+psycopg:///one?host=db.example\n")
    os.chmod(str(places), 0o600)
    os.chown(str(places), 65534, 65534)   # another user's file
    assert cli.main(["server", "customer-add", "--db", url, "--organisation", "Alpha organisation", "--stores-file",
                     str(places)]) == 2
    assert "neither the user's who runs the command nor root's" in capsys.readouterr().err
    os.chown(str(tmp_path / "store.db"), 65534, 65534)
    assert cli.main(["server", "customer-add", "--db", url, "--organisation", "Alpha organisation"]) == 2
    assert "run the command as that user" in capsys.readouterr().err
    os.chown(str(tmp_path / "store.db"), 0, 0)
    assert cli.main(["server", "customer-add", "--db", url, "--organisation", "Alpha organisation"]) == 0
    code = capsys.readouterr().out.splitlines()[-1]
    assert store.TENANT_ID.match(code.partition(".")[0])
    for folder in (tmp_path / "store.db.stores", tmp_path / "store.db.stores" / code.partition(".")[0]):
        assert oct(os.stat(str(folder)).st_mode & 0o777) == "0o700"


def test_as_root_a_token_file_not_root_s_installs_nothing_and_asks_the_console_nothing(lab):   # noqa: F811
    """ADR-0007's script for a new machine: the file its token is read from is root's, or nothing is begun."""
    assert os.geteuid() == 0
    given = ["--token-file", str(lab.token_file())]
    os.chown(str(lab.token_file()), 65534, 65534)
    refused_and_nothing_installed(lab, lab.run(*given), "is not root's")
    assert lab.lines("connection ") == []   # refused before the console was asked anything
