"""ADR-0009 (D-12): the server stores alarms and proves the rest - decision 6's tests, on every database the tests
are given: a run of lines of both kinds keeps the alarms alone and the count and chain value of the whole; a digest
changed, dropped, added or doubled on the way is a break; an older agent's whole lines are kept or counted as the
agent would have sent them; lines held before version 2 stay; a file collected later agrees or does not; a second
tenant sees nothing; a beat is not a row."""

import ast
import io
import json
import os

import pytest
import server_fixtures as fx
from raqib import event
from raqib2 import agent
from raqib2.server import copy, proof, store, web, words
from test_ingest import (ROOT, alarms, alpha, clock, console_of, enrolled, make_token, url,  # noqa: F401
                         write)

KINDS = ["watch", "tree", "finding", "note", "heartbeat", "hole", "note"]


def chained(run, kinds, host="h.example", said=None):
    """Lines of one run of the engine, chained as its writer chains them: prev the digest of the line before;
    said, by the place of a line (from 0), what that line says more."""
    lines, prev = [], event.FIRST
    for n, kind in enumerate(kinds, 1):
        obj = {"kind": kind, "n": n, "prev": prev, "watch": {"host": host, "run": run}}
        if kind in agent.ALARM_KINDS:
            obj["alarm"] = True
        obj.update((said or {}).get(n - 1, {}))
        line = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("ascii")
        lines.append(line)
        prev = event.digest(line)
    return lines


def fold(lines):
    value = store.CHAIN_FIRST
    for line in lines:
        value = store.chain_value(value, event.digest(line))
    return value


def send(s, tenant, name, run, entries, whole=False, start=0):
    """Each line as the agent sends it - whole where it carries an alarm, else its digest - or, whole=True, as an
    older agent sends every line; an entry that is a dict is sent as the digest it is."""
    got = []
    for i, entry in enumerate(entries):
        counted = entry if isinstance(entry, dict) else None if whole else agent.digest_entry(entry)
        line = None if counted is not None else entry
        got.append(s.take_run(tenant, name, run, start + i, line, fx.at(1, 1), counted=counted))
    return got


def file_of(lines):
    return io.BytesIO(b"".join(line + b"\n" for line in lines))


def test_whole_unless_of_a_kind_known_quiet_held_against_the_engine_s_own_kinds():
    """A-3: one short list of the kinds known quiet; every other kind - an alarm's, one the engine adds later, one
    nobody knows - travels whole; held here against the engine's own kinds."""
    assert set(agent.QUIET_KINDS) <= set(event.KINDS)
    assert set(event.KINDS) - set(agent.QUIET_KINDS) == {"finding", "source-finding", "hole", "knock"}
    assert agent.ALARM_KINDS == tuple(k for k in event.KINDS if "alarm" in event.REQUIRED.get(k, ()))
    assert web.ALARM_KINDS is agent.ALARM_KINDS and not set(agent.ALARM_KINDS) & set(agent.QUIET_KINDS)
    kinds = list(event.KINDS) + ["a-kind-nobody-knows"]
    lines = chained("r", kinds)
    for line, kind in zip(lines, kinds):
        entry = agent.digest_entry(line)
        assert (entry is None) == (kind not in agent.QUIET_KINDS), kind
        if entry is not None:
            assert entry["sha256"] == event.digest(line) and entry["host"] == "h.example" and entry["run"] == "r"
            assert agent.digest_entry(line + b"\r") == entry   # a carriage return before the end is a line end too
    note = json.loads(lines[kinds.index("note")])
    for changed in ({"alarm": True}, {"prev": None}, {"prev": "not of its shape"}, {"kind": 7},
                    {"watch": {"host": "h.example"}}, {"watch": {"host": "a\tb", "run": "r"}},
                    {"watch": {"host": "h" * 201, "run": "r"}}):
        assert agent.digest_entry(json.dumps(dict(note, **changed)).encode("ascii")) is None, changed
    no_prev = dict(note)
    del no_prev["prev"]
    for line in (b"", b"not json", b"[1]", "\u00e9".encode("utf-8"), json.dumps(no_prev).encode("ascii")):
        assert agent.digest_entry(line) is None
    # A-6: one bound for n, the agent's and the server's
    assert agent.digest_entry(json.dumps(dict(note, n=agent.N_MOST)).encode("ascii"))["n"] == agent.N_MOST
    assert "n" not in agent.digest_entry(json.dumps(dict(note, n=agent.N_MOST + 1)).encode("ascii"))


def test_a_run_of_both_kinds_keeps_the_alarms_alone_and_the_count_and_chain_value_of_the_whole(url, tmp_path):
    with store.open(url) as s:
        a = fx.fill(s, tmp_path)
        tenant, name = a["tenant"], a["endpoint"]
        before, breaks = len(s.events(tenant, endpoint=name)), s.endpoint(tenant, name)["breaks"]
        lines = chained("run-a", KINDS)
        got = send(s, tenant, name, "agent-run-1", lines)
        assert [g["answer"] for g in got] == ["counted", "counted", "taken", "counted", "counted", "taken", "counted"]
        assert [g["count"] for g in got] == list(range(1, 8)) and [g.get("broken") for g in got] == [None] * 7
        kept = s.events(tenant, endpoint=name)[before:]
        assert [r["line"] for r in kept] == [lines[2], lines[5]] and [r["broken"] for r in kept] == [None, None]
        assert s.endpoint(tenant, name)["breaks"] == breaks
        (run,) = [r for r in s.runs(tenant, name) if r["run"] == "agent-run-1"]
        assert (run["count"], run["whole"], run["chain"]) == (7, 2, fold(lines))
        # an older agent sends every line whole: its alarms kept, the rest counted, the same count and value
        others = chained("run-older", KINDS)
        again = send(s, tenant, name, "agent-run-2", others, whole=True)
        assert [g["answer"] for g in again] == ["counted", "counted", "taken", "counted", "counted", "taken", "counted"]
        assert len(s.events(tenant, endpoint=name)) == before + 4
        (old,) = [r for r in s.runs(tenant, name) if r["run"] == "agent-run-2"]
        assert (old["count"], old["whole"], old["chain"]) == (7, 2, fold(others))
        # a whole line that carries no alarm and breaks its run's chain is kept, with its bytes
        more = chained("run-b", ["watch", "note", "note"])
        changed = more[1].replace(b'"n":2', b'"n":9')
        broke = send(s, tenant, name, "agent-run-3", [more[0], changed, more[2]], whole=True)
        assert [g["answer"] for g in broke] == ["counted", "counted", "taken"] and broke[2]["broken"] == "names"
        assert s.events(tenant, endpoint=name)[-1]["line"] == more[2]
        assert s.endpoint(tenant, name)["breaks"] == breaks + 1


def test_a_line_that_says_alarm_true_is_an_alarm_of_its_endpoint_whatever_its_kind(url, tmp_path):
    """ADR-0009 B-1 (ADR-0001 D-7): a line of a kind not known - a name the engine does not hold, or no name - that
    says alarm: true is kept with its alarm set, counted among the tenant's alarms and shown with them, as a line of
    a kind not known (its text whole); one of such a kind that says no alarm, or an alarm that is not true, is kept
    whole (A-3) and is no alarm."""
    with store.open(url) as s:
        a = fx.fill(s, tmp_path)
        tenant, name = a["tenant"], a["endpoint"]
        before = s.open_alarms(tenant)["events"]
        alarmed = len(s.events(tenant, alarmed=True, limit=1000))
        kinds = ["watch", "a-kind-nobody-knows", "a-kind-nobody-knows", "a-kind-nobody-knows", 7,
                 "a-kind-nobody-knows"]
        lines = chained("run-k", kinds, said={1: {"alarm": True}, 2: {"alarm": "true"}, 3: {"alarm": False},
                                              4: {"alarm": True}})
        got = send(s, tenant, name, "agent-run-k", lines)
        assert [g["answer"] for g in got] == ["counted"] + ["taken"] * 5
        assert [r["line"] for r in s.events(tenant, endpoint=name)[-5:]] == lines[1:]
        now = s.events(tenant, alarmed=True, limit=1000)
        assert [r["line"] for r in now[alarmed:]] == [lines[1], lines[4]]
        assert s.open_alarms(tenant)["events"] == before + 2
        for row, line in zip(now[alarmed:], (lines[1], lines[4])):
            seen = web.shown(row)
            assert seen["alarm"] is True and seen["line"] == line.decode("ascii")   # a line of a kind not known
        assert web.shown(now[alarmed])["kind"] == "a-kind-nobody-knows"
        assert "any line that says it is an alarm, of whatever kind" in words.findings_intro(agent.ALARM_KINDS)


def test_a_run_with_nothing_held_whole_copied_then_sent_on_counts_no_line_twice_and_breaks_nothing(tmp_path):
    """ADR-0009 C-1 (finding 11 of P1.10's review): a copy carries the runs' counts, their values and the heads of
    the engine's runs. A run none of whose lines was held whole, copied, is answered its true count on the target:
    an agent that asks from an earlier line is told the count and nothing is taken again; the lines after it are
    counted on, once each, with no break, to the count and the chain value of the whole."""
    at, to = fx.sqlite_url(tmp_path, "source.db"), fx.sqlite_url(tmp_path, "target.db")
    lines = chained("run-q", ["watch", "note", "note", "note", "note", "note"])
    with store.open(at) as s:   # made as `raqib2 server init` makes it
        a = fx.fill(s, tmp_path)
        tenant, name = a["tenant"], a["endpoint"]
        got = send(s, tenant, name, "agent-run-q", lines[:4])
        assert [g["answer"] for g in got] == ["counted"] * 4
        events, breaks = s.copy_count(tenant, "events"), s.endpoint(tenant, name)["breaks"]
        findings = s.copy_count(tenant, "findings")
    said = []
    assert copy.copy(at, to, say=said.append) == copy.AGREE, said
    with store.open(to) as t:
        (run,) = [r for r in t.runs(tenant, name) if r["run"] == "agent-run-q"]
        assert (run["count"], run["whole"], run["chain"]) == (4, 0, fold(lines[:4]))
        for start in (0, 2, 3):   # an agent that rewound is answered the count held, and nothing is taken
            moved = t.take_run(tenant, name, "agent-run-q", start, None, fx.at(2, 1),
                               counted=agent.digest_entry(lines[start]))
            assert moved == {"answer": "moved", "count": 4}
        on = send(t, tenant, name, "agent-run-q", lines[4:], start=4)
        assert [g["answer"] for g in on] == ["counted", "counted"] and [g["count"] for g in on] == [5, 6]
        (run,) = [r for r in t.runs(tenant, name) if r["run"] == "agent-run-q"]
        assert (run["count"], run["whole"], run["chain"]) == (6, 0, fold(lines))
        assert t.copy_count(tenant, "events") == events and t.endpoint(tenant, name)["breaks"] == breaks
        assert t.copy_count(tenant, "findings") == findings
        # C-2: every head's agent run has its count held, on the target as on the source
        heads = [row["run"] for row in t.copy_rows(tenant, "chains")]
        assert heads and set(heads) <= {row["run"] for row in t.copy_rows(tenant, "runs")}


def test_a_digest_changed_dropped_added_or_doubled_on_the_way_is_a_break(url, tmp_path):
    with store.open(url) as s:
        a = fx.fill(s, tmp_path)
        tenant, name = a["tenant"], a["endpoint"]
        breaks = s.endpoint(tenant, name)["breaks"]
        for i, how in enumerate(("changed", "dropped", "added", "doubled")):
            lines = chained("run-%s" % how, ["watch", "note", "tree", "note"])
            entries = [agent.digest_entry(line) for line in lines]
            if how == "changed":
                entries[1] = dict(entries[1], sha256="ab" * 32)
            elif how == "dropped":
                del entries[1]
            elif how == "added":
                entries.insert(1, dict(entries[1], sha256="cd" * 32))
            else:
                entries.insert(1, entries[1])
            got = send(s, tenant, name, "sent-%s" % how, entries)
            broken = [g for g in got if g["answer"] == "taken"]
            assert len(broken) == 1 and broken[0]["broken"] == "names", how
            row = s.events(tenant, endpoint=name, newest=True, limit=1)[0]
            assert row["line"] == b"" and store.DIGEST_ONLY in row["reason"] and row["run"] == "run-%s" % how
            assert web.shown(row)["line"] == words.digest_only(row["digest"], row["n"])
            assert s.endpoint(tenant, name)["breaks"] == breaks + i + 1
            (run,) = [r for r in s.runs(tenant, name) if r["run"] == "sent-%s" % how]
            assert run["count"] == len(entries) and run["whole"] == 0
            assert proof.against(file_of(lines), [run])[0]["answer"] == proof.DOES_NOT, how
        # the same request asked again is answered by the count, and nothing is counted twice
        lines = chained("run-again", ["watch", "note"])
        send(s, tenant, name, "sent-again", lines)
        assert send(s, tenant, name, "sent-again", lines) == [{"answer": "moved", "count": 2}] * 2


def test_a_file_collected_later_agrees_or_does_not_and_a_run_of_no_value_is_not_kept():
    lines = chained("r", KINDS)
    runs = [{"run": "whole", "count": 7, "chain": fold(lines)}, {"run": "first", "count": 3, "chain": fold(lines[:3])},
            {"run": "old", "count": 7, "chain": None}, {"run": "longer", "count": 8, "chain": fold(lines + lines[:1])}]
    got = proof.against(file_of(lines + [b'{"written": "after"}']), runs)
    assert [g["answer"] for g in got] == [proof.AGREES, proof.AGREES, proof.NOT_KEPT, proof.DOES_NOT]
    changed = list(lines)
    changed[3] = changed[3].replace(b'"note"', b'"tree"')
    assert [g["answer"] for g in proof.against(file_of(changed), runs[:2])] == [proof.DOES_NOT, proof.AGREES]
    assert proof.against(file_of(lines[:5]), runs[:1])[0]["why"].startswith("the file holds 5 whole lines")
    assert proof.against(io.BytesIO(b"\n".join(lines)), runs[:1])[0]["answer"] == proof.DOES_NOT   # no last newline


def test_lines_held_before_this_version_stay_and_an_older_run_goes_on_with_its_values_not_kept(url, tmp_path):
    with store.open(url) as s:
        a = fx.fill(s, tmp_path)
        tenant, name = a["tenant"], a["endpoint"]
        lines = chained("run-old", ["watch", "note", "finding", "note"])
        for i, line in enumerate(lines[:3]):
            s.take(tenant, name, line, fx.at(2))   # as version 1 kept them: every line whole
            s.take_run(tenant, name, "old-run", i, b'{"a version 1 run": %d}' % i, fx.at(2))
        held = s.events(tenant)
        own = fx.store_url(s, tenant)   # ADR-0023: the customer's own store
    made = store._engine(own)   # the store's own: no test imports the database's library
    with made.begin() as c:   # the store as version 1 left it: neither table of version 2, and its number
        store.RUN_VALUES.drop(c)
        store.CHAINS.drop(c)
        store.OUTPUTS.drop(c)   # and none of version 3's (ADR-0011)
        store.PLACES_SAID.drop(c)   # nor version 5's (ADR-0014 E-4)
        c.execute(store.update(store.SCHEMA).values(version=1, copying=None))
    made.dispose()
    for opening in (store.open_source, store.open):   # ADR-0017 A-1: no opening moves it (ADR-0023: not served)
        with opening(url) as s:
            assert s.not_served() == {tenant: "older"}
    assert [step[:2] for step in fx.moved(own)] == [(v, v + 1) for v in range(1, store.VERSION)]
    with store.open(url) as s:
        assert fx.store_of(s, tenant).version == store.VERSION == 13 and s.events(tenant) == held
        assert s.output(tenant) is None
        (run,) = [r for r in s.runs(tenant, name) if r["run"] == "old-run"]
        assert (run["count"], run["whole"], run["chain"]) == (3, None, None)
        got = send(s, tenant, name, "old-run", [lines[3]], start=3)
        assert got[0]["answer"] == "counted" and got[0]["count"] == 4   # it follows the last line held before
        assert s.events(tenant) == held
        (run,) = [r for r in s.runs(tenant, name) if r["run"] == "old-run"]
        assert (run["count"], run["whole"], run["chain"]) == (4, None, None)
        assert proof.against(file_of(lines), [run])[0]["answer"] == proof.NOT_KEPT


@pytest.fixture
def every(url, tmp_path, clock):
    """A console on each database the tests are given (A-8), signed in as its administrator."""
    s, tenant, application, c = console_of(url)
    yield {"store": s, "tenant": tenant, "app": application, "client": c, "tmp": tmp_path, "clock": clock}
    s.close()


def test_the_endpoint_s_page_lists_alarms_and_says_run_by_run_what_is_held_and_a_beat_is_not_a_row(every, clock):
    alpha = every
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    _g, token = make_token(c)
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    lines = write(events, clock, "alpha-run", count=2)
    assert one.run(once=True) == 0
    sent = [given for path, given, _s, _t in one.transport.said if path == "lines"]
    assert [isinstance(x, dict) for x in sent[0]["lines"]] == [agent.digest_entry(x) is not None for x in lines]
    kept = s.events(tenant)
    assert [r["line"] for r in kept] == alarms(lines) and len(alarms(lines)) == len(lines) - 1
    findings = len(s.findings(tenant))
    for _ in range(3):   # beats: the endpoint's one row moves, and no row of a line or a finding is written
        clock.t += 61
        assert one.run(once=True) == 0
    assert s.events(tenant) == kept and len(s.findings(tenant)) == findings
    page = c.get("/endpoint?name=alpha-laptop.example").text
    for said in (words.RUNS, words.RUNS_SAID, words.ON_THE_ENDPOINT, words.HELD_WHOLE, words.ONLY_COUNTED):
        assert web.html_escape(said) in page if hasattr(web, "html_escape") else said.replace("'", "&#39;") in page
    (run,) = s.runs(tenant, "alpha-laptop.example")
    assert (run["count"], run["whole"]) == (len(lines), len(lines) - 1) and run["run"] in page
    with open(str(events), "rb") as handle:
        assert proof.against(handle, [run])[0]["answer"] == proof.AGREES


def test_a_first_line_in_a_new_run_continues_at_the_one_head_begins_or_is_one_break(url, tmp_path):
    """A-1: one head for the endpoint's run of the engine, whichever run of the agent counted it."""
    with store.open(url) as s:
        a = fx.fill(s, tmp_path)
        tenant, name = a["tenant"], a["endpoint"]
        lines = chained("run-one", ["watch", "note", "tree", "note", "note"])
        # continues: the first line of it in a new run of the agent names the head
        assert [g["answer"] for g in send(s, tenant, name, "agent-1", lines[:3])] == ["counted"] * 3
        assert [g["answer"] for g in send(s, tenant, name, "agent-2", lines[3:])] == ["counted"] * 2
        breaks = s.endpoint(tenant, name)["breaks"]
        # sent again: it names the start of a run counted already - one break, then the run counts on
        got = send(s, tenant, name, "agent-3", lines)
        assert [g.get("broken") for g in got] == ["again", None, None, None, None]
        assert s.endpoint(tenant, name)["breaks"] == breaks + 1
        # two heads: a line naming another place than the head - one break each way, then each counts on
        fork = json.dumps({"kind": "note", "n": 3, "prev": event.digest(lines[1]), "fork": 1,
                           "watch": {"host": "h.example", "run": "run-one"}}, sort_keys=True).encode("ascii")
        after = json.dumps({"kind": "note", "n": 4, "prev": event.digest(fork),
                            "watch": {"host": "h.example", "run": "run-one"}}, sort_keys=True).encode("ascii")
        got = send(s, tenant, name, "agent-4", [fork, after])
        assert [g.get("broken") for g in got] == ["heads", None]
        more = json.dumps({"kind": "note", "n": 6, "prev": event.digest(lines[4]),
                           "watch": {"host": "h.example", "run": "run-one"}}, sort_keys=True).encode("ascii")
        assert send(s, tenant, name, "agent-3", [more], start=5)[0]["broken"] == "heads"
        assert s.endpoint(tenant, name)["breaks"] == breaks + 3
        # begins: a run nothing of which was counted or held, naming its start, in any run of the agent
        assert [g["answer"] for g in send(s, tenant, name, "agent-4", chained("run-new", ["watch"]), start=2)] == [
            "counted"]
        # the last row held serves as the head only where no head is kept (lines held before version 2)
        held = s.events(tenant, endpoint=name)
        old = [r for r in held if r["run"] == a["run"]][-1]
        follows = json.dumps({"kind": "note", "n": 9, "prev": old["digest"],
                              "watch": {"host": a["host"], "run": a["run"]}}, sort_keys=True).encode("ascii")
        assert send(s, tenant, name, "agent-5", [follows])[0]["answer"] == "counted"
        start = json.dumps({"kind": "note", "n": 1, "prev": "first",
                            "watch": {"host": a["host"], "run": a["run"] + "-x"}}, sort_keys=True).encode("ascii")
        s.take(tenant, name, start, fx.at(3))   # held as version 1 held it, no head kept
        assert send(s, tenant, name, "agent-6", [start.replace(b"\"n\": 1", b"\"n\": 2")])[0]["broken"] == "again"


def test_a_line_held_and_come_again_moves_the_head_only_where_it_follows_and_is_whole_only_with_bytes(url, tmp_path):
    """A-5."""
    with store.open(url) as s:
        a = fx.fill(s, tmp_path)
        tenant, name = a["tenant"], a["endpoint"]
        lines = chained("run-held", ["watch", "finding", "note", "note"])
        send(s, tenant, name, "agent-1", lines[:3])
        # the finding again, out of its place: held, whole, and the head stays - the line naming it breaks
        got = send(s, tenant, name, "agent-2", [lines[1], lines[3].replace(event.digest(lines[2]).encode(),
                                                                            event.digest(lines[1]).encode())])
        assert got[0]["answer"] == "held" and got[1]["broken"] == "heads"
        assert [r["whole"] for r in s.runs(tenant, name) if r["run"] == "agent-2"] == [1]
        # a break kept as its digest alone, come again whole: held, and not counted as held whole
        quiet = chained("run-digest", ["watch", "note"])
        send(s, tenant, name, "agent-3", [dict(agent.digest_entry(quiet[0]), sha256="ab" * 32), quiet[1]])
        row = s.events(tenant, endpoint=name, newest=True, limit=1)[0]
        assert row["line"] == b"" and row["digest"] == event.digest(quiet[1])
        assert send(s, tenant, name, "agent-4", [quiet[1]], whole=True)[0]["answer"] == "held"
        assert [r["whole"] for r in s.runs(tenant, name) if r["run"] == "agent-4"] == [0]


def test_two_tenants_with_one_endpoint_name_and_one_run_neither_sees_nor_moves_the_other_s(url, tmp_path):
    """A-8: runs, values and chains are each tenant's own, an endpoint's name and a run's id shared."""
    with store.open(url) as s:
        one, two = fx.fill(s, tmp_path, "alpha"), fx.fill(s, tmp_path, "beta", minute=1)
        lines = chained("shared-run", ["watch", "note", "finding", "note"])
        for t in (one["tenant"], two["tenant"]):
            s.endpoint_heard(t, "shared.example", fx.ENGINE_VERSION, "p", [], fx.at(1, 2))
        first = send(s, one["tenant"], "shared.example", "agent-run", lines)
        assert [g.get("broken") for g in first] == [None] * 4
        second = send(s, two["tenant"], "shared.example", "agent-run", lines)   # begins: nothing of it in this tenant
        assert [g["answer"] for g in second] == [g["answer"] for g in first] and [g.get("broken") for g in second] == [
            None] * 4
        for t in (one["tenant"], two["tenant"]):
            (run,) = s.runs(t, "shared.example")
            assert (run["count"], run["whole"], run["chain"]) == (4, 1, fold(lines))
            assert s.endpoint(t, "shared.example")["breaks"] == 0
            assert [f for f in s.findings(t) if f["kind"] == store.ELSEWHERE] == []


def test_a_line_the_server_refuses_is_passed_as_a_gap_with_its_reason_and_never_sent_for_ever(every, clock,
                                                                                            monkeypatch):
    """A-6, A-8: a batch refused is sent line by line; the line refused alone is passed as a gap, its own finding."""
    s, tenant = every["store"], every["tenant"]
    _g, token = make_token(every["client"])
    one, events = enrolled(every["tmp"], every["app"], token)
    lines = write(events, clock, "alpha-run")
    real = agent.digest_entry
    monkeypatch.setattr(agent, "digest_entry", lambda raw: dict(real(raw), n=-1) if real(raw) else None)
    assert one.run(once=True) == 0
    said = [(given, status) for path, given, status, _t in one.transport.said if path == "lines"]
    assert [st for _g, st in said][:2] == [400, 400] and len(said[1][0]["lines"]) == 1
    assert list(said[2][0]["lines"][0]) == ["refused", "sha256"] and said[2][1] == 200
    (gap,) = [f for f in s.findings(tenant) if f["kind"] == store.GAP and "refused" in f["detail"]]
    assert "neither a line, a digest of one, nor a gap" in gap["detail"]
    assert s.run_count(tenant, "alpha-laptop.example", one.state["cursor"]["run"]) == len(lines)
    assert [r["line"] for r in s.events(tenant)] == alarms(lines)
    from test_ingest import wire
    status = wire(every["app"])("POST", "https://console.example/api/v1/lines", {
        "Authorization": "Bearer " + one.credential(), "Content-Type": "application/json"},
        json.dumps({"run": "r", "from": 0, "lines": [{"made": "up"}]}).encode("ascii"))
    assert status[0] == 400 and "line 1 of the request" in json.loads(status[1])["why"]


def test_nothing_of_the_server_calls_take():
    """A-9: Store.take() stays for the tests alone."""
    for base, _dirs, names in os.walk(os.path.join(ROOT, "raqib2")):
        for n in names:
            if n.endswith(".py"):
                with open(os.path.join(base, n), encoding="ascii") as handle:
                    tree = ast.parse(handle.read())
                assert not [c for c in ast.walk(tree) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)
                            and c.func.attr == "take"], n


def test_the_findings_page_shows_an_alarm_of_a_kind_not_known_and_its_words_say_it_holds_such(alpha, clock):
    """ADR-0001 E-3 (ADR-0009 B-1): the Findings page holds a line of a kind not known that says alarm: true, whole,
    and its own words say that it holds any line that says it is an alarm, of whatever kind; a line of that kind
    that says no alarm is not there."""
    _g, token = make_token(alpha["client"])
    enrolled(alpha["tmp"], alpha["app"], token)
    s, tenant = alpha["store"], alpha["tenant"]
    lines = chained("run-p", ["watch", "a-kind-nobody-knows", "a-kind-nobody-knows"],
                    said={1: {"alarm": True, "summary": "zz-said-an-alarm"}, 2: {"summary": "zz-said-none"}})
    assert [g["answer"] for g in send(s, tenant, "alpha-laptop.example", "agent-run-p", lines)] == [
        "counted", "taken", "taken"]
    page = alpha["client"].get("/findings").text
    assert ("and any line that says it is an alarm, of whatever kind, shown whole as a line of a kind not known"
            in page)
    assert "zz-said-an-alarm" in page and "a-kind-nobody-knows" in page and "zz-said-none" not in page
