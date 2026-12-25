"""ADR-0023 Amendments C and D, P10.2c: one read of a kind for a customer, late reads counted, the statement's own
deadline (C-6); the tick's other work apart (C-5); the first administrator judged in its making (C-10); the findings
never without a reader (C-11); the agent's own fault said as its own (C-12); key findings at a start, counted by kind
(C-14, D-5, C-7); the named tests and a database really stopped (C-13, D-6). On SQLite and on each database
RAQIB2_TEST_DATABASES names. None skips."""

import json
import os
import threading

import pytest
from cryptography.fernet import Fernet
from starlette.testclient import TestClient

import needs
import server_fixtures as fx
from raqib2 import agent, cli
from raqib2.server import api, apart, copy, store, web, words
from test_server_web import clock  # noqa: F401 - the console's clock, replaced (a fixture)
from test_stores_p102 import PASSWORD, admin, key_folder, places_for, sealed_single, tenant_of
from test_stores_p102b import held_busy, let_go

AT = "2026-12-15T10:00:00.000Z"


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


# --- 1. C-6: one read of a kind for a customer, marked from its start; late reads counted; the statement's deadline -

def test_one_read_of_a_kind_runs_for_a_customer_and_beyond_eight_late_none_is_begun(monkeypatch):
    """ADR-0023 S-1: the deadlines are of the test's own clock, which stands still but where the second read moves it;
    each read ends when the test opens its gate."""
    clock_ = fx.own_clock(monkeypatch)
    reads = []
    gate, second = fx.Gate(), fx.Gate()

    def slow(tenant):
        reads.append(tenant)
        assert gate.wait()
        return tenant

    def past(tenant):   # its deadline falls while it runs
        clock_.moved(1)
        assert second.wait()
        return tenant
    reads_ = apart.Apart()
    first = {}
    t = threading.Thread(target=lambda: first.update(reads_.each("page", ["a" * 32], slow, 3)))
    t.start()
    fx.until(lambda: reads == ["a" * 32], "the first read's beginning")
    got = reads_.each("page", ["a" * 32], slow, 3)   # begun while the first runs, not yet late
    assert got == {"a" * 32: (apart.RUNNING, None)} and reads == ["a" * 32]
    gate.set()
    t.join(fx.HUNG)
    assert first["a" * 32][0] == apart.DONE
    monkeypatch.setattr(apart, "LATE_MOST", 1)
    late = reads_.each("page", ["b" * 32], past, 0.2)
    assert late == {"b" * 32: (apart.LATE, None)} and reads_.running_late() == ["b" * 32]
    assert reads_.each("report", ["c" * 32], slow, 1) == {"c" * 32: (apart.CROWDED, None)}   # beyond the bound
    second.set()
    fx.until(lambda: reads_.running_late() == [], "the end of the late read")


def test_a_late_read_on_a_database_server_is_ended_by_its_statement_s_deadline(url, monkeypatch):
    """C-6: on PostgreSQL the read's own statement deadline ends it at the server, and its connection returns to the
    bound; on SQLite a late read holds its thread until it ends (said in README) - here one held in the store's own
    connection, counted as running late. ADR-0023 S-1: the read's deadline is of the test's own clock, moved by the read
    once its statement's own bound was given to the server; it asks the server a sleep longer than the test waits at
    all, once it is told as late - so that its end is the server's, whatever the machine's load."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        own = fx.store_of(s, a)
        sqlite = store.kind(url) == "sqlite"
        reads, clock_, gate, ended = apart.Apart(), fx.own_clock(monkeypatch), fx.Gate(), []

        def read(tenant):
            try:
                with own._read() as c:
                    clock_.moved(1.5)
                    fx.until(lambda: reads.running_late() == [a], "the read told as late")
                    if sqlite:
                        assert gate.wait()
                    else:
                        c.exec_driver_sql("SELECT pg_sleep(%d)" % (10 * fx.HUNG))
            except Exception as exc:
                ended.append(str(exc))
                raise
            ended.append("read")
            return "read"
        assert reads.each("timer", [a], read, 1)[a][0] == apart.LATE
        if sqlite:
            assert reads.running_late() == [a] and ended == []   # it holds its thread until it ends
            gate.set()
        fx.until(lambda: reads.running_late() == [], "the end of the late read")
        if sqlite:
            assert ended == ["read"]
        else:   # cancelled by the server at its deadline: no longer running, though it asked twenty minutes
            assert len(ended) == 1 and "statement timeout" in ended[0], ended
            assert s._bound._value == store.CONNECTIONS_MOST


# --- 2. C-5: the tick's other work apart - an owed line to a slow store does not hold another's silences ------------

def test_a_slow_store_owed_a_line_does_not_hold_another_customer_s_silences(url, tmp_path, monkeypatch, caplog):
    """ADR-0023 S-1: the timer's deadline is of the test's own clock, moved past it by the owed line's write alone,
    which ends when the test opens its gate: the other customer's silences are judged, and the tick ends, while it
    runs."""
    monkeypatch.setattr(apart, "TIMER_SECONDS", 60)   # of the test's clock (a statement's own bound is of it too)
    with store.open(url) as s:
        f = [fx.fill(s, tmp_path, w, minute=i) for i, w in enumerate(("alpha", "beta"))]
    slow, other = f[0]["tenant"], f[1]["tenant"]
    s = store.open(url)
    try:
        application = web.app(s)
        s.owe(slow, "op", "a line owed", AT)
        clock_ = fx.own_clock(monkeypatch)
        gate, came = fx.held_at(monkeypatch, "record_add", slow, lambda: clock_.moved(61))
        judged = {}
        real = store.Store.silences

        def seen(self, tenant, at):
            done = real(self, tenant, at)
            judged.setdefault(tenant, bool(came) and not gate.is_set())   # judged while the owed line's write runs
            return done
        monkeypatch.setattr(store.Store, "silences", seen)
        timer = api.Timer(s, application.console)
        timer.tick()
        assert judged[other] is True, judged
        assert came and not gate.is_set() and not fx.ended_of(timer.apart, "owed", slow)   # the tick did not wait
        assert words.LOG_TIMER_SKIPPED % ("owed", 1) in [r.getMessage() for r in caplog.records]   # late, and said
        gate.set()
        fx.until(lambda: fx.ended_of(timer.apart, "owed", slow), "the end of the owed line's write")
        s.owed_write()   # a server's database ended the late write by its own bound: the line waits owed, for this pass
        assert [r["what"] for r in s.record(slow, limit=store.BATCH)].count("a line owed") == 1 and s.owed() == []
    finally:
        s.close()


# --- 3. C-10: the first administrator made only where none is held, judged in its making's transaction -------------

def test_a_first_administrator_is_made_only_where_none_is_held_judged_in_the_same_transaction(url, monkeypatch):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        s.customer_code_make(a, "33" * 32, fx.at(0), fx.at(0, 59), ("op", "made"))
        admin(s, a, "first-admin")   # made by another road between the take's look and its making
        monkeypatch.setattr(store.Store, "accounts", lambda self, tenant, *a_, **k: [])   # the look sees none
        with pytest.raises(store.StoreError):
            s.first_run_take("33" * 32, "second-admin", fx.KDF, fx.SALT, fx.SECRET, fx.at(1), ("x", "first run"),
                             tenant=a)
        monkeypatch.undo()
        assert [x["name"] for x in s.accounts(a)] == ["first-admin"]
        if s._bound is not None:   # C-10: a customer's database made is counted in the bound
            held = [s._bound.acquire(timeout=1) for _ in range(store.CONNECTIONS_MOST)]
            try:
                with pytest.raises(store.Busy):
                    tenant_of(s, "Beta organisation")
            finally:
                for _ in held:
                    s._bound.release()


# --- 4. C-11: the installation's findings never without a reader ---------------------------------------------------

def test_the_findings_are_shown_to_the_one_organisation_s_administrators_and_printed_by_stores(tmp_path, capsys):
    db = fx.sqlite_url(tmp_path, "raqib2.db")
    assert cli.main(["server", "init", "--db", db, "--organisation", "Alpha organisation"]) == 0
    code = capsys.readouterr().out.splitlines()[-1]
    with store.open(db) as s:
        a = s.tenant_signing(None)
        s.finding(store.PASS_KIND, a, "fault", AT)
        c = TestClient(web.app(s), base_url="http://console.example", follow_redirects=False)
        page = c.get("/first-run")
        assert c.post("/first-run", data={"form": fx.FORM.search(page.text).group(1), "code": code,
                                          "name": "alpha-admin", "password": PASSWORD, "again": PASSWORD}
                      ).status_code == 200
        assert fx.signed_in(c, "alpha-admin", PASSWORD).status_code == 303
        fleet = c.get("/fleet")
        assert fleet.status_code == 200 and "the timer&#39;s pass of it failed" in fleet.text
    assert cli.main(["server", "stores", "--check", "--db", db]) == 1
    assert "the timer's pass of it failed" in capsys.readouterr().out


# --- 5. C-12: the agent's own fault said as its own; a withdrawal still passed on ----------------------------------

def test_the_agent_s_own_fault_ends_its_collection_by_a_word_of_its_own_and_a_withdrawal_is_passed_on(monkeypatch):
    from raqib2.server import api as api_
    held = agent.Agent.__new__(agent.Agent)
    for fault, word in ((IndexError, {"word": "fault", "kind": "IndexError"}),
                        (PermissionError, {"word": "file", "how": "not readable"})):
        held.state = {"collect": {"id": "aa" * 16, "stage": "begin", "said": [], "request": {"run": "r"}, "part": 0}}
        monkeypatch.setattr(agent.Agent, "collect_part", lambda *a, f=fault, **k: (_ for _ in ()).throw(f("x")))
        held.collect_guarded(None, None, lambda entry: True)
        assert held.state["collect"]["said"] == [word]
        assert api_.part_of({"id": "aa" * 16, "part": 1, "kind": "end", "said": [word]}) is not None
    assert api_.part_of({"id": "aa" * 16, "part": 1, "kind": "end", "said": [{"word": "fault", "kind": "a b"}]}) is None
    monkeypatch.setattr(agent.Agent, "collect_part", lambda *a, **k: (_ for _ in ()).throw(agent.Withdrawn()))
    with pytest.raises(agent.Withdrawn):
        held.collect_guarded(None, None, lambda entry: True)
    assert "fault" in store.COLLECT_SAID and words.collect_said({"word": "fault", "kind": "IndexError"})


# --- 6. C-14 (Q-2, Q-4), D-5, C-7: key findings at a start, counted by kind, ended at the next start ---------------

def test_sealed_fields_with_no_key_or_not_opened_by_it_are_key_findings_at_a_start_and_end_when_mended(url, tmp_path):
    keys = key_folder(tmp_path)
    factor = Fernet.generate_key()
    other = Fernet(Fernet.generate_key())
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        for t in (a, b):
            admin(s, t, "admin")
        sealed = other.encrypt(json.dumps([[a, "admin"], "x"]).encode("utf-8")).decode("ascii")
        with fx.store_of(s, a)._engine.begin() as c:   # a field sealed by another key, and no key of its own
            c.execute(store.update(store.ACCOUNTS).values(factor_key=sealed))
        console = web.app(s, factor_key=factor, keys=str(keys)).console
        console.seal_as([b, "x"], "beta")   # b's key made
        with fx.store_of(s, b)._engine.begin() as c:   # a field its own key does not open
            c.execute(store.update(store.ACCOUNTS).values(factor_key=sealed))
    with store.open(url) as s:
        console = web.app(s, factor_key=factor, keys=str(keys)).console
        found = {f["tenant"]: f["why"] for f in s.installation_findings()}
        assert found == {a: "sealed no key f1", b: "key unopened f1"}
        assert words.finding_why(found[a], store.WHY).endswith("1 of the kind second factor's secret")
        with pytest.raises(web.KeyMissing):
            console.seal_as([a, "x"], "anew")
        assert not (keys / (a + web.KEY_SUFFIX)).exists()   # no key made for it
        for t in (a, b):
            with fx.store_of(s, t)._engine.begin() as c:
                c.execute(store.update(store.ACCOUNTS).values(factor_key=None))
    with store.open(url) as s:   # C-7: mended while stopped - ended at the next start, read from the directory
        web.app(s, factor_key=factor, keys=str(keys))
        assert s.installation_findings() == []


def test_the_split_s_sealed_unopened_finding_counts_its_fields_by_kind(url, tmp_path):
    factor = Fernet.generate_key()
    keys = key_folder(tmp_path)
    filled = sealed_single(url, tmp_path, factor)
    places = places_for(url, filled)
    assert copy.split(url, lambda line: None, True, places=places, factor_key=factor, keys=str(keys)) == copy.AGREE
    with store.open(url if store.kind(url) == "sqlite" else places["directory"]) as s:
        (f,) = s.installation_findings()
        assert (f["tenant"], f["kind"], f["why"]) == (filled[1]["tenant"], store.KEY_KIND, "sealed unopened f1")


# --- 7. C-13's named tests; D-6: a database really stopped under an engine kept open ------------------------------

@needs.owners
def test_the_key_folder_of_another_owner_is_refused(tmp_path, capsys, monkeypatch):
    db = fx.sqlite_url(tmp_path, "raqib2.db")
    with store.open(db) as s:
        tenant_of(s, "Alpha organisation")
    keys = key_folder(tmp_path)
    real = os.geteuid()
    monkeypatch.setattr(web.os, "geteuid", lambda: real + 1)   # the folder is not this user's own
    assert cli.main(["server", "run", "--db", db, "--keys", str(keys)]) == 2
    assert "not the service's user's own" in capsys.readouterr().err


def test_a_busy_customer_entered_is_refused_in_words(url, clock, capsys):
    from test_server_provider import provider_installation
    from test_server_web import escaped
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        beta = tenant_of(s, "Beta organisation")
        own = held_busy(s, beta)
        try:
            form = fx.FORM.search(op.get("/provider").text).group(1)
            got = op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": beta})
        finally:
            let_go(own)
        assert got.status_code == 503 and escaped(words.CUSTOMER_BUSY) in got.text
    finally:
        s.close()


def test_a_two_factor_account_is_still_asked_its_factor_while_its_key_is_in_trouble(url, tmp_path):
    keys = key_folder(tmp_path)
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        admin(s, a, "alpha-admin")
        console = web.app(s, factor_key=factor, keys=str(keys)).console
        sealed = console.seal_as([a, "alpha-admin"], "JBSWY3DPEHPK3PXP")
        with fx.store_of(s, a)._engine.begin() as c:
            c.execute(store.update(store.ACCOUNTS).values(factor_key=sealed))
    os.unlink(str(keys / (a + web.KEY_SUFFIX)))
    with store.open(url) as s:
        c = TestClient(web.app(s, factor_key=factor, keys=str(keys)), base_url="http://console.example",
                       follow_redirects=False)
        got = fx.signed_in(c, "alpha-admin@alpha-organisation", PASSWORD)
        assert got.status_code == 303 and got.headers["location"] == "/sign-in/code"   # never let in without it
        assert c.get("/fleet").headers["location"] in ("/sign-in", "/second-factor", "/sign-in/code")


def test_a_store_really_stopped_under_an_engine_kept_open_is_busy_then_not_served_unreachable(url, tmp_path):
    """D-6: on PostgreSQL the test's own customer database is closed to connections and its sessions ended, by its
    name alone (never the server, never another database); on SQLite its file is made one that cannot be opened (D-4).
    The calls are busy, and two passes make it not served: unreachable, with its finding."""
    with store.open(url) as s:
        f = [fx.fill(s, tmp_path, w, minute=i) for i, w in enumerate(("alpha", "beta"))]
    a = f[0]["tenant"]
    s = store.open(url)
    try:
        timer = api.Timer(s, web.app(s).console)
        own_url = fx.store_url(s, a)
        assert fx.store_of(s, a) is fx.store_of(s, a)   # its engine kept open
        stopped = fx.stopped(own_url, url)
        fx.store_of(s, a)._engine.dispose()   # its idle connections ended with it (on SQLite, the pool's own); kept open
        try:
            with pytest.raises(store.Busy):
                s.endpoints(a)
            for _ in range(store.UNREACHABLE_PASSES):
                timer.tick()
            assert s.not_served() == {a: "unreachable"}
            assert {(x["tenant"], x["kind"], x["why"]) for x in s.installation_findings()} == {
                (a, store.NOT_SERVED_KIND, "unreachable"), (a, store.PASS_KIND, "fault")}   # C-2: its pass failed
        finally:
            stopped()
        assert s.endpoints(f[1]["tenant"])
    finally:
        s.close()
