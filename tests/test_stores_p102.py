"""ADR-0023, P10.2: what Amendment B carries into it and decision 6 - a customer's key known by its identifier and never
made anew (A-9, A-15); the split sealing each customer's fields again and holding one read of the old store (A-10,
A-11); "continue" counted by its source, the reads seen at the engine, a sign-in whose store turns not served (A-5,
A-6, B-2 Q-4); the provider's pages and the timer by a deadline for each customer (decision 6). On SQLite and on each
database RAQIB2_TEST_DATABASES names. None skips."""

import json
import os
import re

import pytest
from cryptography.fernet import Fernet
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2 import cli
from test_server_web import clock  # noqa: F401 - the console's clock, replaced (a fixture)
from raqib2.server import api, apart, copy, report, store, web, words

AT = "2026-12-15T10:00:00.000Z"
PASSWORD = "a password long enough for the test"


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def tenant_of(s, name, at=AT, **kw):
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, name, at, **kw)
    return tenant


def key_folder(tmp_path):
    keys = tmp_path / "keys"
    keys.mkdir(mode=0o700)
    os.chmod(str(keys), 0o700)
    return keys


def admin(s, tenant, name):
    salt = "ab" * 16
    s.account_add(tenant, name, "administrator", web.kdf(), salt, web.password_digest(PASSWORD, salt), AT,
                  (name, "made"))


# --- 1. A-9, A-15: a customer's key known by its identifier, never made anew; the key folder judged at the start ----

def test_a_key_missing_unreadable_or_another_is_never_made_anew_and_each_customer_is_a_finding(url, tmp_path):
    """A-9 and A-15: the directory keeps each customer's key's identifier from its making. A key's file missing,
    unreadable, or of another identifier is never made anew: its sealed fields read as not set, a sealing is refused in
    words, its pages say so, and a finding of the installation with an alarm is opened for each customer - all three,
    not the first found."""
    keys = key_folder(tmp_path)
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a, b, c = (tenant_of(s, n) for n in ("Alpha organisation", "Beta organisation", "Gamma organisation"))
        admin(s, a, "alpha-admin")
        console = web.app(s, factor_key=factor, keys=str(keys)).console
        sealed = {t: console.seal_as([t, "x"], "%s secret" % t) for t in (a, b, c)}
        for t in (a, b, c):
            held = web.factor_key_read(str(keys / (t + web.KEY_SUFFIX)))
            assert s.customer_key(t) == web.key_id_of(held) and len(s.customer_key(t)) == store.KEY_ID
        assert s.installation_findings() == []
    os.unlink(str(keys / (a + web.KEY_SUFFIX)))                      # missing
    os.chmod(str(keys / (b + web.KEY_SUFFIX)), 0o644)                # unreadable: open to others
    other = keys / (c + web.KEY_SUFFIX)                              # another: a key of another identifier
    os.unlink(str(other))
    web.factor_key_make(str(other))
    s = store.open(url)
    try:
        application = web.app(s, factor_key=factor, keys=str(keys))
        console = application.console
        found = {f["tenant"]: (f["kind"], f["why"]) for f in s.installation_findings()}
        assert found == {a: (store.KEY_KIND, "key missing"), b: (store.KEY_KIND, "key unreadable"),
                         c: (store.KEY_KIND, "key another")}
        lines = [r["what"] for r in s.installation_record()]
        for t, suffix, why in ((a, "alpha-organisation", "key missing"), (b, "beta-organisation", "key unreadable"),
                               (c, "gamma-organisation", "key another")):
            assert words.record_key_trouble(suffix, store.WHY[why]) in lines
            assert console.unseal_as([t, "x"], sealed[t]) is None   # read as not set
            with pytest.raises(web.KeyMissing):
                console.seal_as([t, "x"], "anew")
        assert not (keys / (a + web.KEY_SUFFIX)).exists()   # never made anew
        assert web.key_id_of(web.factor_key_read(str(other))) != s.customer_key(c)
        assert s.customer_key(a) is not None
        c_ = TestClient(application, base_url="http://console.example", follow_redirects=False)
        assert fx.signed_in(c_, "alpha-admin@alpha-organisation", PASSWORD).status_code == 303
        page = c_.get("/accounts")
        assert page.status_code == 200 and "It is never made anew" in page.text   # its page says so; no fault page
        assert len(s.installation_findings()) == 3   # one open row each, not opened again
    finally:
        s.close()
    web.factor_key_make(str(keys / (a + web.KEY_SUFFIX)))   # a key made by hand in its place: another, refused too
    with store.open(url) as s:
        web.app(s, factor_key=factor, keys=str(keys))
        assert {f["why"] for f in s.installation_findings() if f["tenant"] == a} == {"key another"}


def test_the_key_folder_s_mode_owner_and_place_are_judged_at_the_start(tmp_path, capsys):
    """A-9: `--keys` open to others, inside the state, or inside a stores' folder is refused before anything starts."""
    db = fx.sqlite_url(tmp_path, "raqib2.db")
    with store.open(db) as s:
        tenant_of(s, "Alpha organisation")
    loose = tmp_path / "loose"
    loose.mkdir()
    os.chmod(str(loose), 0o755)
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "keys").mkdir(mode=0o700)
    inside = tmp_path / "stores" / "keys"
    inside.mkdir(mode=0o700)
    os.chmod(str(inside), 0o700)
    for folder, said, more in ((loose, "can be reached by others (mode 755)", []),
                               (state / "keys", "inside the state", ["--state", str(state)]),
                               (inside, "inside a stores' folder", []),
                               (tmp_path / "none", "no folder", [])):
        assert cli.main(["server", "run", "--db", db, "--keys", str(folder)] + more) == 2
        assert said in capsys.readouterr().err
    assert web.keys_problem(str(key_folder(tmp_path)), state=str(state), stores=str(tmp_path / "stores")) is None


# --- 2. A-10, A-11: the split seals each customer's fields again under its own key; one read of the old store held ---

def places_for(url, filled):
    """On a database server: the split's databases, each made beforehand (by the tests' maker)."""
    if store.kind(url) == "sqlite":
        return {}
    places = {"directory": store.TESTS_MADE(None, "directory")}
    for f in filled:
        places[store.suffix_of(f["name"])] = store.TESTS_MADE(f["tenant"], store.suffix_of(f["name"]))
    return places


def sealed_single(url, tmp_path, factor):
    """A store held before the split, of two organisations, each with an account's second factor and an output's token
    sealed by the installation's factor key (as P10.1's code and every number before sealed them), and one field the
    factor key does not open."""
    from raqib2.server import output
    sealer = Fernet(factor)
    with fx.single(url) as old:
        filled = [fx.fill(old, tmp_path, w, minute=i) for i, w in enumerate(("alpha", "beta"))]
        for f in filled:
            t = f["tenant"]
            old.account_add(t, f["who"], "administrator", fx.KDF, fx.SALT, fx.SECRET, AT, (f["who"], "made"))
            key = sealer.encrypt(json.dumps([[t, f["who"]], "%s factor" % f["word"]]).encode("utf-8")).decode("ascii")
            with old._engine.begin() as c:
                c.execute(store.update(store.ACCOUNTS).where(store.ACCOUNTS.c.tenant == t).values(factor_key=key))
            token = sealer.encrypt(json.dumps([[t, output.OWNER], "%s token" % f["word"]]).encode("utf-8"))
            old.output_set(t, fx.output_settings(token=token.decode("ascii")), AT, (f["who"], "output"))
        with old._engine.begin() as c:   # a field sealed by a key lost long ago: carried as it was
            c.execute(store.update(store.ACCOUNTS).where(store.ACCOUNTS.c.tenant == filled[1]["tenant"]).values(
                factor_pending=fx.SEALED_OTHER))
    return filled


def test_the_split_seals_each_customer_s_fields_again_under_its_own_key_and_compares_them_opened(
        url, tmp_path, monkeypatch):
    """A-10: without the factor key and the key folder a store holding sealed fields is refused before anything is
    made; with them, each customer's fields are sealed again under its own key (made in the folder, its identifier in
    the directory) and compared opened - a field sealed again wrongly does not agree; after it the factor key opens
    no customer's field, and the console reads each by the customer's key alone."""
    from raqib2.server import output
    factor = Fernet.generate_key()
    keys = key_folder(tmp_path)
    filled = sealed_single(url, tmp_path, factor)
    places = places_for(url, filled)
    said = []
    assert copy.split(url, said.append, True, places=places) == copy.REFUSED
    assert "give --factor-key FILE and --keys DIR" in said[-1] and store.held_form(url)[0] == "single"
    if store.kind(url) == "sqlite":
        assert not (tmp_path / ("store.db" + copy.SPLIT_NEW)).exists() and os.listdir(str(keys)) == []
    real = copy.Sealers.again
    monkeypatch.setattr(copy.Sealers, "again", lambda self, tenant, sealed: self.of(tenant)[0].encrypt(
        b"not what was sealed").decode("ascii"))
    said = []
    assert copy.split(url, said.append, True, places=places, factor_key=factor, keys=str(keys)) == copy.DIFFER
    assert any(line.endswith("NOT THE SAME") for line in said)
    monkeypatch.setattr(copy.Sealers, "again", real)
    said = []
    assert copy.split(url, said.append, True, places=places, factor_key=factor, keys=str(keys)) == copy.AGREE, said
    assert any("4 of the customers' sealed fields sealed again" in line and "1 the factor key did not open" in line
               for line in said)
    directory = url if store.kind(url) == "sqlite" else places["directory"]
    with store.open(directory) as s:
        console = web.app(s, factor_key=factor, keys=str(keys)).console
        for f in filled:
            t = f["tenant"]
            mine = web.factor_key_read(str(keys / (t + web.KEY_SUFFIX)))
            assert s.customer_key(t) == web.key_id_of(mine)
            row = s.account(t, f["who"])
            with pytest.raises(Exception):
                Fernet(factor).decrypt(row["factor_key"].encode("ascii"))   # the factor key opens none of them
            assert console.unseal_as([t, f["who"]], row["factor_key"]) == "%s factor" % f["word"]
            assert console.output_token(t, s.output(t)["token"]) == "%s token" % f["word"]
        assert s.account(filled[1]["tenant"], filled[1]["who"])["factor_pending"] == fx.SEALED_OTHER
        before = Fernet(factor).encrypt(json.dumps([[filled[0]["tenant"], "x"], "old"]).encode("utf-8")).decode()
        assert console.unseal_as([filled[0]["tenant"], "x"], before) is None   # the factor key's road removed


def test_the_split_holds_one_read_of_the_old_store_from_its_start_to_its_end_so_a_writer_is_refused(url, tmp_path):
    """A-11: from the split's start to its end a writer of the old store waits and is refused (SQLite: its commit;
    PostgreSQL: the tables held in SHARE mode); the split agrees, and the old store is as it was."""
    with fx.single(url) as old:
        filled = [fx.fill(old, tmp_path, w, minute=i) for i, w in enumerate(("alpha", "beta"))]
    places = places_for(url, filled)
    tried = []

    def write():
        sqlite = store.kind(url) == "sqlite"
        engine = store.create_engine(url, poolclass=store.NullPool, connect_args={"timeout": 0.3} if sqlite else {})
        try:
            with engine.connect() as c:
                if not sqlite:
                    c.exec_driver_sql("SET lock_timeout = '300ms'")
                try:
                    c.exec_driver_sql("UPDATE raqib2_tenants SET name = name || ' changed'")
                    c.commit()
                    tried.append("written")
                except Exception:
                    tried.append("refused")
                    c.rollback()
        finally:
            engine.dispose()

    said = []

    def say(line):
        said.append(line)
        if line.endswith(": the same") and not tried:
            write()
    assert copy.split(url, say, True, places=places) == copy.AGREE, said
    assert tried == ["refused"]
    directory = url if store.kind(url) == "sqlite" else places["directory"]
    with store.open(directory) as s:
        assert sorted(s.tenant(f["tenant"])["name"] for f in filled) == ["Alpha organisation", "Beta organisation"]


# --- 3. A-5, A-6, B-2 Q-4: "continue" by its source; the reads seen at the engine; a store turning not served -----

def door_form(c, path):
    return fx.FORM.search(c.get(path).text).group(1)


def test_continue_is_counted_by_its_source_apart_from_the_sign_in_s_own_count(url):
    """A-5 (B-3): "continue" is counted by its source, by a count of its own kind with the start's bound: past its free
    attempts it asks a wait; a sign-in by password is not counted twice (its own count is apart), and a sign-in that
    passes forgets the source's count of "continue"."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        admin(s, a, "alpha-admin")
        c = TestClient(web.app(s), base_url="http://console.example", follow_redirects=False)
        got = []
        for n in range(web.CONTINUE_FREE + 3):
            got.append(c.post("/sign-in", data={"form": door_form(c, "/sign-in"), "name": "stranger%d@x" % n})
                       .status_code)
        assert 429 in got and got[:web.CONTINUE_FREE] == [200] * web.CONTINUE_FREE   # C-14 (Q-7): twenty free
        signed = c.post("/sign-in/local", data={"form": door_form(c, "/sign-in/local"),
                                                "name": "alpha-admin@alpha-organisation", "password": PASSWORD})
        assert signed.status_code == 303   # the sign-in's own count is apart: not counted twice
        c.cookies.clear()
        assert c.post("/sign-in", data={"form": door_form(c, "/sign-in"), "name": "again@x"}).status_code == 200


@pytest.mark.parametrize("fault", [store.NotServed, store.Busy])
def test_a_sign_in_whose_store_turns_not_served_or_busy_while_it_is_answered_gets_the_one_refusal(
        url, monkeypatch, fault):
    """B-2 Q-4: between the start's read and the store's, the store turns not served (or busy): the one refusal of
    every sign-in (403, the password page), never a 503."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        admin(s, a, "alpha-admin")
        c = TestClient(web.app(s), base_url="http://console.example", follow_redirects=False)
        real = store.Store.account

        def turns(self, tenant, name, *rest, **kw):
            if tenant == a:
                raise fault("turned while answered")
            return real(self, tenant, name, *rest, **kw)
        monkeypatch.setattr(store.Store, "account", turns)
        got = c.post("/sign-in/local", data={"form": door_form(c, "/sign-in/local"),
                                             "name": "alpha-admin@alpha-organisation", "password": PASSWORD})
        assert got.status_code == 403 and 'action="/sign-in/local"' in got.text


def test_continue_reads_the_same_at_the_engine_for_a_customer_named_and_one_named_by_none(url):
    """A-6: the statements each engine is given - the directory's, and the customer's store's or the store of no
    tenant's - are the same, in the same order, for "continue" of a suffix the directory names and one it does not
    (each asked once before, as an open store is kept)."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        c = TestClient(web.app(s), base_url="http://console.example", follow_redirects=False)
        own, nobody = fx.store_of(s, a)._engine, s._nobody_store()._engine
        said = []

        def heard(role):
            return lambda conn, cursor, statement, params, context, many: said.append((role, statement))
        listeners = [(s._directory._engine, heard("directory")), (own, heard("store")), (nobody, heard("store"))]
        for engine, fn in listeners:
            store.sa_event.listen(engine, "before_cursor_execute", fn)
        try:
            runs = {}
            for name in ("someone@alpha-organisation", "someone@nobody-organisation") * 2:
                form = door_form(c, "/sign-in")
                c.cookies.clear()
                said.clear()
                assert c.post("/sign-in", data={"form": form, "name": name}, cookies={web.FORM_COOKIE: form}
                              ).status_code == 200
                runs[name] = list(said)
                s.attempt_passed(web.CONTINUE_SOURCE + "testclient", web.CONTINUE_SIDE, "testclient")   # A-5
        finally:
            for engine, fn in listeners:
                store.sa_event.remove(engine, "before_cursor_execute", fn)
        def plain(run):   # the store of no tenant is SQLite in memory: the same statement, in its own dialect
            return [(r, re.sub(r"%\(\w+\)s(::\w+)?", "?", t).replace('"', "")) for r, t in run]
        named, unnamed = plain(runs["someone@alpha-organisation"]), plain(runs["someone@nobody-organisation"])
        assert [r for r, _ in named] == [r for r, _ in unnamed] and named == unnamed
        assert {r for r, _ in named} == {"store", "directory"}


# --- 4. decision 6: the provider's pages, its report and the timer read each customer by a deadline of its own ------

def test_a_store_that_sleeps_five_seconds_delays_the_master_page_by_no_more_than_its_deadline(
        url, clock, capsys, monkeypatch):
    """Decision 6: the master page reads each customer by two seconds of its own, four at once: a store slower than
    that is a row that says so - never left out, never a nought - the page answers without waiting for it, and so does
    a page again while it is still read; entering a customer not served is refused in words. ADR-0023 S-1: the deadline
    is of the test's own clock (a minute of it here: a statement's own bound is of it too), moved past it by the slow
    read once the other customer's has ended; that read ends when the test opens its gate, and no sooner."""
    from test_server_provider import provider_installation
    from test_server_web import escaped
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        beta = tenant_of(s, "Beta organisation")
        assert apart.PAGE_SECONDS == 2 and apart.WHOLE_SECONDS > apart.PAGE_SECONDS   # decision 6's own numbers
        monkeypatch.setattr(apart, "PAGE_SECONDS", 60), monkeypatch.setattr(apart, "WHOLE_SECONDS", 600)
        reads, begun = fx.own_clock(monkeypatch), fx.begun_of(monkeypatch, apart.SHARED)

        def late():   # the other customer's read begun and ended, then the clock moved
            fx.until(lambda: ("page", beta) in begun and fx.ended_of(apart.SHARED, "page", beta),
                     "the end of the other customer's read")
            fx.past(reads, 60, lambda: apart.SHARED.running_late("page") == [])   # T-1: a second before it, waited for
        gate, came = fx.held_at(monkeypatch, "alarms", alpha, late)
        page = op.get("/provider")
        assert page.status_code == 200 and came and not fx.ended_of(apart.SHARED, "page", alpha)   # never waited for
        assert reads.kept == [60]   # past its bound, and not a second sooner
        assert page.text.count(words.customer_not_reached(60)) == 1
        assert "Beta organisation" in page.text and "Alpha organisation" in page.text
        assert words.CUSTOMER_RUNNING in op.get("/provider").text   # C-6: its read runs, marked from its start
        assert reads.at == 61 and not fx.ended_of(apart.SHARED, "page", alpha)   # not begun again, not waited for
        s._not_serve(beta, "older")
        form = fx.FORM.search(op.get("/provider").text).group(1)
        refused = op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": beta})
        assert refused.status_code == 503 and escaped(words.CUSTOMER_NOT_SERVED) in refused.text
        gate.set()
        fx.until(lambda: fx.ended_of(apart.SHARED, "page", alpha), "the end of the late read")
    finally:
        s.close()


def test_the_timer_passes_each_customer_apart_and_another_s_silences_are_judged_on_time(url, tmp_path, monkeypatch):
    """Decision 6: a customer whose store is slow does not hold the timer's pass of another: the other's silences are
    judged while the slow one's pass still runs; the slow one past its deadline is a finding of the installation's with
    an alarm, and the tick ends by that deadline, not by the slow pass. ADR-0023 S-1: the deadline is of the test's own
    clock, moved past it by the slow pass once the other's has ended; that pass ends when the test opens its gate."""
    monkeypatch.setattr(apart, "TIMER_SECONDS", 60)   # of the test's clock (a statement's own bound is of it too)
    with store.open(url) as s:
        f = [fx.fill(s, tmp_path, w, minute=i) for i, w in enumerate(("alpha", "beta"))]
    slow, other = sorted(x["tenant"] for x in f)   # the slow one first, as the walk takes them
    s = store.open(url)
    try:
        application = web.app(s)
        timer = api.Timer(s, application.console)
        clock_, begun = fx.own_clock(monkeypatch), fx.begun_of(monkeypatch, timer.apart)
        judged = []

        def late():   # the other customer's pass begun and ended, its silences judged by then, then the clock moved
            fx.until(lambda: ("timer", other) in begun and fx.ended_of(timer.apart, "timer", other),
                     "the end of the other customer's pass")
            judged.extend(x["kind"] for x in s.findings(other))
            fx.past(clock_, 60, lambda: timer.apart.running_late("timer") == [])   # T-1: a second before it, waited for
        gate, came = fx.held_at(monkeypatch, "silences", slow, late)
        timer.tick()
        assert came and not fx.ended_of(timer.apart, "timer", slow)   # the tick did not wait past that deadline,
        assert clock_.kept == [60]                                    # and waited until it
        assert store.SILENT in judged   # judged on time: while the slow one's pass still ran, before its deadline
        found = [(x["tenant"], x["kind"], x["why"]) for x in s.installation_findings()]
        assert found == [(slow, store.PASS_KIND, "late")]
        assert words.record_not_passed(s.customer(slow)["suffix"], store.WHY["late"]) in [
            r["what"] for r in s.installation_record()]
        gate.set()
        fx.until(lambda: fx.ended_of(timer.apart, "timer", slow), "the end of the late pass")
    finally:
        s.close()


def test_the_provider_s_report_reads_each_customer_by_its_deadline_and_says_where_each_was_read(url, monkeypatch):
    """Decision 6: the report reads each customer by a deadline of its own (ten seconds; a minute of the test's own
    clock here, S-1): a store slower is a row that says so, and is not waited for; the report's words say where each was
    read from, not "the one store"."""
    assert apart.REPORT_SECONDS == 10
    monkeypatch.setattr(apart, "REPORT_SECONDS", 60), monkeypatch.setattr(apart, "WHOLE_SECONDS", 600)
    reads, begun = fx.own_clock(monkeypatch), fx.begun_of(monkeypatch, apart.SHARED)
    with store.open(url) as s:
        a, b = sorted((tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")))

        def late():   # the other customer's read begun and ended, then the clock moved
            fx.until(lambda: ("report", b) in begun and fx.ended_of(apart.SHARED, "report", b),
                     "the end of the other customer's read")
            fx.past(reads, 60, lambda: apart.SHARED.running_late("report") == [])   # T-1
        gate, came = fx.held_at(monkeypatch, "report_measure", a, late)
        now = store.millis("2026-11-28T12:00:00.000Z")
        span = report.span_of("period", "2026-11-27", "2026-11-28", "UTC", 0, now)
        made = report.provider_made(s, span, now, "op-one", AT)
        assert came and not fx.ended_of(apart.SHARED, "report", a) and reads.kept == [60]   # it runs still
        rows = made["tables"][0]["rows"]
        assert made["read"] == [b] and len(rows) == 2   # never left out; C-1: "read" holds what was read alone
        assert sorted(r[-1] == words.customer_not_reached(60) for r in rows) == [False, True]
        gate.set()
        fx.until(lambda: fx.ended_of(apart.SHARED, "report", a), "the end of the late read")
        assert words.PROVIDER_READ_APART in made["said"] and words.PROVIDER_ONE_STORE not in made["said"]
    assert words.PROVIDER_READ_APART == words.provider_read_apart(10, apart.AT_ONCE)


# --- 5. A-14's rest: the marker test rebuilt - a marker of its own for each text, each found in its own store alone --

def filled_with_markers(s, client, tenant, word, tmp_path):
    """A customer filled with a marker of its own in every text a customer can put: the endpoint's name and its
    identity (enrolled and heard over the API's own routes), its policy's name and blind spots, its lines' run and
    host, an account, a group, a policy with an added rule and a rule turned off with its reason, an output's
    address, a case's name and note, a record's reason - then a report, an export, a timeline and a search run.
    Returns {what: its marker}."""
    from raqib2.server import case
    m = {w: "%s-%s-marker" % (word, w) for w in (
        "endpoint", "host", "version", "policy", "blind", "run", "line-host", "account", "account-made", "group",
        "group-made", "policy-act", "reason", "added-title", "added-when", "collector", "case", "note", "act")}
    m["added-id"] = "%s-ADDED-MARKER" % word.upper()
    secret = ("%s-enrolment-secret-" % word * 3)[:40]
    s.token_add(tenant, store.digest_of(secret), fx.at(59, 59), 1, fx.at(0), ("who", "token"))
    got = client.post("/api/v1/enrol", json={"name": m["endpoint"], "system": "linux", "engine": fx.ENGINE_VERSION,
                                             "token": "%s.%s" % (tenant, secret), "identity": {
                                                 "host": m["host"], "system": "linux", "version": m["version"],
                                                 "interfaces": []}})
    assert got.status_code == 200, got.text
    bearer = {"authorization": "Bearer " + got.json()["credential"]}
    beat = client.post("/api/v1/beat", headers=bearer, json={"beat": 60, "engine": fx.ENGINE_VERSION,
                                                             "policy": m["policy"], "blind": [m["blind"]]})
    assert beat.status_code == 200, beat.text
    for i, line in enumerate(fx.written_run(tmp_path / ("%s.jsonl" % word), m["run"], m["line-host"], 3)):
        s.take(tenant, m["endpoint"], line, fx.at(10 + i))
    who = m["account"]
    s.account_add(tenant, who, "administrator", fx.KDF, fx.SALT, fx.SECRET, AT, (who, m["account-made"]))
    group = store.new_tenant_id()
    s.group_add(tenant, group, m["group"], AT, (who, m["group-made"]))
    rule = "%s-RULE" % word.upper()
    s.policy_add(tenant, group, 1, json.dumps({"added": [{"id": m["added-id"], "title": m["added-title"],
                                                          "when": m["added-when"], "fires": "x", "quiet": "y",
                                                          "severity": "high", "values": []}],
                                               "agent": {"beat": 60}, "format": 1, "overlay": {rule: {"status": "off"}}},
                                              sort_keys=True, separators=(",", ":")), AT, (who, m["policy-act"]),
                 reason=m["reason"], offs={rule: m["reason"]})
    s.output_set(tenant, fx.output_settings("https://%s.example:8088" % m["collector"], token=fx.SEALED_OTHER), AT,
                 (who, "output"))
    number = s.case_make(tenant, m["case"], AT, who, lambda n: "case %d made" % n)
    s.case_note(tenant, number, m["note"], AT, who, lambda n, d: "note %d" % n)
    s.case_add(tenant, number, AT, who, lambda counts: "added", lines=[1])   # C-13 (F-10): the case holds its lines
    s.record_add(tenant, who, m["act"], AT)
    now = store.millis(fx.at(0, 30))
    span = report.span_of("period", "2026-11-27", "2026-11-28", "UTC", 0, now)
    for kind in report.KINDS:
        report.file_of(report.made(s, tenant, kind, span, now, word, who, fx.at(0, 30)))
    case.made(s, tenant, number, who, fx.at(0, 31))
    s.timeline(tenant, m["endpoint"], fx.at(0), fx.at(0, 50))
    s.search_fleet(tenant, fx.at(0), fx.at(0, 50), words=m["note"])
    return m


def test_each_of_a_customer_s_markers_is_in_its_own_store_and_in_no_other_file_database_or_temporary_folder(
        url, tmp_path, monkeypatch):
    """Decision 3, A-14: each text of A's has a marker of its own, and each is found in A's store - so that a text
    never written, or written elsewhere, fails - and in no other place: not B's store, not the directory, no file
    under the state outside A's folder (SQLite), nothing in the temporary folder given to the process. The pragma's
    read on every engine is its own test (SQLite's own temporary files cannot be seen once made)."""
    from test_stores import held_in
    temp = tmp_path / "temporary"
    temp.mkdir()
    monkeypatch.setenv("TMPDIR", str(temp))
    monkeypatch.setattr(__import__("tempfile"), "tempdir", None)
    monkeypatch.setattr(web, "now", lambda: fx.at(0, 40))
    state = tmp_path / "state"
    state.mkdir()
    at = "sqlite:///" + str(state / "raqib2.db") if store.kind(url) == "sqlite" else url
    with store.open(at) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        client = TestClient(web.app(s), base_url="http://console.example", follow_redirects=False)
        marks = {a: filled_with_markers(s, client, a, "alpha", tmp_path),
                 b: filled_with_markers(s, client, b, "beta", tmp_path)}
        urls = {t: fx.store_url(s, t) for t in (a, b)}
    assert os.listdir(str(temp)) == []
    for t, other in ((a, b), (b, a)):
        for what, mark in marks[t].items():
            assert held_in(urls[t], mark), (what, mark)          # written, in its own store
            assert not held_in(urls[other], mark), (what, mark)  # in no other customer's
            assert not held_in(at, mark), (what, mark)           # nor in the directory
    if store.kind(url) == "sqlite":
        files = [os.path.join(base, n) for base, _d, names in os.walk(str(state)) for n in names]
        assert files
        for path in files:
            with open(path, "rb") as handle:
                data = handle.read()
            for t in (a, b):
                inside = path.startswith(str(state / "stores" / t) + os.sep)
                for mark in marks[t].values():
                    assert (mark.encode("utf-8") in data) <= inside, (path, mark)


# --- 5. A-17's rest: the stores' file handed to `server init` on its input, written nowhere -------------------------

class Input:
    def __init__(self, data):
        import io
        self.buffer = io.BytesIO(data)


def test_server_init_takes_the_stores_file_on_its_input_after_the_url_and_the_installer_hands_it_so(
        url, monkeypatch, capsys):
    """A-17: `server init --db-file - --stores-file -` reads the URL's line, then the stores' lines, from its input
    (the installer's road: the file root's, 0600, handed on the input and written nowhere); `--stores-file -` without
    `--db-file -` is refused."""
    place = None if store.kind(url) == "sqlite" else store.TESTS_MADE(None, "alpha-organisation")
    lines = ("%s\n" % url + ("alpha-organisation %s\n" % place if place else "# no line on SQLite\n")).encode()
    monkeypatch.setattr("sys.stdin", Input(lines))
    monkeypatch.setattr(store, "TESTS_MADE", None if place else store.TESTS_MADE)
    assert cli.main(["server", "init", "--db-file", "-", "--stores-file", "-", "--organisation",
                     "Alpha organisation"]) == 0, capsys.readouterr()
    with store.open(url) as s:
        tenant = s.tenant_named("Alpha organisation")
        assert tenant is not None and (place is None or fx.store_url(s, tenant) == place)
    assert cli.main(["server", "init", "--db", url, "--stores-file", "-", "--organisation", "Beta organisation"]) == 2
    assert "taken only with --db-file -" in capsys.readouterr().err
    for command in (["server", "split-store"], ["server", "customer-add", "--organisation", "Gamma organisation"]):
        monkeypatch.setattr("sys.stdin", Input(lines))   # C-13: taken by the split and customer-add too
        cli.main(command + ["--db-file", "-", "--stores-file", "-"])
        assert "taken only with --db-file -" not in capsys.readouterr().err, command
    with open(os.path.join(os.path.dirname(__file__), "..", "packaging", "linux", "install-server.sh")) as handle:
        script = handle.read()
    assert script.count('cat -- "$stores_file"') == 4 and 'init_args="$init_args --stores-file -"' in script
    assert "cp -- \"$stores_file\"" not in script and "> \"$stores_file" not in script   # written nowhere
    assert "server split-store --db-file - --cannot-be-undone $seals" in script   # A-10: the split given its seals
