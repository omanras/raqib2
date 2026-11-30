"""ADR-0009 (D-12): the server stores alarms and proves the rest - decision 6's tests, on every database the tests
are given: a run of lines of both kinds keeps the alarms alone and the count and chain value of the whole; a digest
changed, dropped, added or doubled on the way is a break; an older agent's whole lines are kept or counted as the
agent would have sent them; lines held before version 2 stay; a file collected later agrees or does not; a second
tenant sees nothing; a beat is not a row."""

import io
import json

import pytest
import server_fixtures as fx
from raqib import event
from raqib2 import agent
from raqib2.server import proof, store, web, words
from test_ingest import alarms, alpha, clock, enrolled, make_token, url, write   # noqa: F401 - fixtures, helpers

KINDS = ["watch", "tree", "finding", "note", "heartbeat", "hole", "note"]


def chained(run, kinds, host="h.example"):
    """Lines of one run of the engine, chained as its writer chains them: prev the digest of the line before."""
    lines, prev = [], event.FIRST
    for n, kind in enumerate(kinds, 1):
        obj = {"kind": kind, "n": n, "prev": prev, "watch": {"host": host, "run": run}}
        if kind in agent.ALARM_KINDS:
            obj["alarm"] = True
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


def test_the_list_of_what_travels_whole_is_one_and_the_engine_s_own_and_the_agent_judges_by_it():
    assert agent.ALARM_KINDS == tuple(k for k in event.KINDS if "alarm" in event.REQUIRED.get(k, ()))
    assert web.ALARM_KINDS is agent.ALARM_KINDS
    lines = chained("r", KINDS)
    for line, kind in zip(lines, KINDS):
        entry = agent.digest_entry(line)
        assert (entry is None) == (kind in agent.ALARM_KINDS), kind
        if entry is not None:
            assert entry["sha256"] == event.digest(line) and entry["host"] == "h.example" and entry["run"] == "r"
            assert agent.digest_entry(line + b"\r") == entry   # a carriage return before the end is a line end too
    note = json.loads(lines[1])
    for changed in ({"alarm": True}, {"prev": None}, {"prev": "not of its shape"}, {"kind": 7},
                    {"watch": {"host": "h.example"}}, {"watch": {"host": "a\tb", "run": "r"}},
                    {"watch": {"host": "h" * 201, "run": "r"}}):
        assert agent.digest_entry(json.dumps(dict(note, **changed)).encode("ascii")) is None, changed
    no_prev = dict(note)
    del no_prev["prev"]
    for line in (b"", b"not json", b"[1]", "\u00e9".encode("utf-8"), json.dumps(no_prev).encode("ascii")):
        assert agent.digest_entry(line) is None


def test_a_run_of_both_kinds_keeps_the_alarms_alone_and_the_count_and_chain_value_of_the_whole(url, tmp_path):
    with store.open_empty(url) as s:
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
        # an older agent sends every line whole: the same lines kept, the same count and value
        again = send(s, tenant, name, "agent-run-2", lines, whole=True)
        assert [g["answer"] for g in again] == ["counted", "counted", "held", "counted", "counted", "held", "counted"]
        assert len(s.events(tenant, endpoint=name)) == before + 2
        (old,) = [r for r in s.runs(tenant, name) if r["run"] == "agent-run-2"]
        assert (old["count"], old["whole"], old["chain"]) == (7, 2, fold(lines))
        # a whole line that carries no alarm and breaks its run's chain is kept, with its bytes
        more = chained("run-b", ["watch", "note", "note"])
        changed = more[1].replace(b'"n":2', b'"n":9')
        broke = send(s, tenant, name, "agent-run-3", [more[0], changed, more[2]], whole=True)
        assert [g["answer"] for g in broke] == ["counted", "counted", "taken"] and broke[2]["broken"] == "names"
        assert s.events(tenant, endpoint=name)[-1]["line"] == more[2]
        assert s.endpoint(tenant, name)["breaks"] == breaks + 1


def test_a_digest_changed_dropped_added_or_doubled_on_the_way_is_a_break(url, tmp_path):
    with store.open_empty(url) as s:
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
            assert web.shown(row)["line"] == words.digest_only(row["digest"])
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
    with store.open_empty(url) as s:
        a = fx.fill(s, tmp_path)
        tenant, name = a["tenant"], a["endpoint"]
        lines = chained("run-old", ["watch", "note", "finding", "note"])
        for i, line in enumerate(lines[:3]):
            s.take(tenant, name, line, fx.at(2))   # as version 1 kept them: every line whole
            s.take_run(tenant, name, "old-run", i, b'{"a version 1 run": %d}' % i, fx.at(2))
        held = s.events(tenant)
    made = store._engine(url)   # the store's own: no test imports the database's library
    with made.begin() as c:   # the store as version 1 left it: neither table of version 2, and its number
        store.RUN_VALUES.drop(c)
        store.CHAINS.drop(c)
        c.execute(store.update(store.SCHEMA).values(version=1, copying=None))
    made.dispose()
    with pytest.raises(store.StoreError, match="older than this store's"):
        store.open_source(url)
    with store.open(url) as s:
        assert s.version == 2 and s.events(tenant) == held
        (run,) = [r for r in s.runs(tenant, name) if r["run"] == "old-run"]
        assert (run["count"], run["whole"], run["chain"]) == (3, None, None)
        got = send(s, tenant, name, "old-run", [lines[3]], start=3)
        assert got[0]["answer"] == "counted" and got[0]["count"] == 4   # it follows the last line held before
        assert s.events(tenant) == held
        (run,) = [r for r in s.runs(tenant, name) if r["run"] == "old-run"]
        assert (run["count"], run["whole"], run["chain"]) == (4, None, None)
        assert proof.against(file_of(lines), [run])[0]["answer"] == proof.NOT_KEPT


def test_the_endpoint_s_page_lists_alarms_and_says_run_by_run_what_is_held_and_a_beat_is_not_a_row(alpha, clock):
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
