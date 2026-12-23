"""ADR-0023 Amendment C, P10.2b: the four musts first - the provider's report's day line only where read (C-1); a
failed pass a finding, ended only by a whole one (C-2); the one refusal on every road of sign-in (C-3); a connection
failing at any call is busy and counted toward "not served: unreachable" (C-4) - then the findings read from the
directory across a restart (C-7). On SQLite and on each database RAQIB2_TEST_DATABASES names. None skips."""

import threading

import pytest
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2.server import api, apart, store, web, words
from test_server_web import clock  # noqa: F401 - the console's clock, replaced (a fixture)
from test_stores_p102 import PASSWORD, admin, key_folder, places_for, sealed_single, tenant_of

AT = "2026-12-15T10:00:00.000Z"
DAY = "2026-12-14"


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def held_busy(s, tenant):
    """The customer's ten connections held: every call of it waits its two seconds and is answered busy."""
    own = fx.store_of(s, tenant)
    for _ in range(store.POOL_MOST):
        assert own._own.acquire(timeout=1)
    return own


def let_go(own):
    for _ in range(store.POOL_MOST):
        own._own.release()


# --- C-1: the provider's report through its own page, one customer not served, one busy, one slow ------------------

@pytest.mark.parametrize("slow_name", ["Slow organisation", "A slow organisation"], ids=["named last", "named first"])
def test_the_report_s_page_writes_its_day_line_only_where_read_and_no_customer_withholds_it(
        url, clock, capsys, monkeypatch, slow_name):
    """ADR-0023 Q-1: the reads' deadline is of the test's own clock, which stands still but where the slow customer's
    read moves it - once every other customer's read has ended - and that read ends when the test opens its gate:
    whatever the machine's load, the others are in time and the slow one late. The page answers while it still runs:
    never waited for. R-2: the directory gives the customers by name, and the test does not rest on it: a read is told
    as ended only where it was seen begun, and the slow customer is read last, and first."""
    from test_server_provider import provider_installation
    monkeypatch.setattr(apart, "REPORT_SECONDS", 3)   # of the test's clock
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    gate, waited, real = threading.Event(), [], store.Store.report_measure
    try:
        alpha = s.tenant_named("Alpha organisation")
        down, busy, slow = (tenant_of(s, n) for n in ("Down organisation", "Busy organisation", slow_name))
        others = [t for t in s.provider_tenants() if t != slow]
        s._not_serve(down, "older")
        own, reads = held_busy(s, busy), fx.own_clock(monkeypatch)
        begun = fx.begun_of(monkeypatch, apart.SHARED)

        def measure(self, tenant, *args, **kwargs):
            if tenant == slow and not waited:
                waited.append(True)
                for t in others:   # each one's read begun and ended, then the clock moved
                    fx.until(lambda t=t: ("report", t) in begun and fx.ended_of(apart.SHARED, "report", t),
                             "the end of another customer's read")
                reads.moved(3.5)
                assert gate.wait(fx.HUNG)
            return real(self, tenant, *args, **kwargs)
        monkeypatch.setattr(store.Store, "report_measure", measure)
        try:
            shown = op.get("/provider/reports?span=day&on=%s" % DAY)
        finally:
            let_go(own)
        assert shown.status_code == 200 and waited
        assert not gate.is_set() and not fx.ended_of(apart.SHARED, "report", slow)   # it runs still: not waited for
        assert "Alpha organisation" in shown.text and words.customer_not_reached(3) in shown.text
        assert words.CUSTOMER_BUSY.split(":")[0] in shown.text and "not served" in shown.text
        assert [r["what"] for r in s.record(alpha, limit=store.BATCH) if r["what"].startswith(words.PROVIDER_READ)]
        gate.set()   # its read ends past its deadline: no line even then
        fx.until(lambda: fx.ended_of(apart.SHARED, "report", slow), "the end of the late read")
        for t in (busy, slow):   # no line where nothing was read
            assert not [r for r in s.record(t, limit=store.BATCH) if r["what"].startswith(words.PROVIDER_READ)]
    finally:
        gate.set()
        s.close()


# --- C-2: a pass in which a step failed is a failed pass; its finding ends only by a whole pass ----------------------

def test_a_pass_whose_step_fails_is_a_finding_and_a_late_then_failing_one_is_not_ended(url, tmp_path, monkeypatch):
    """ADR-0023 P-5: the passes' deadline is of the test's own clock, which stands still but where the slow pass moves
    it - once the other customer's pass has ended - and the slow pass ends when the test opens its gate: whatever the
    machine's load, the good customer's pass is in time and the slow one late."""
    monkeypatch.setattr(apart, "TIMER_SECONDS", 60)   # of the test's clock (a statement's own bound is of it too)
    clock, gate = fx.own_clock(monkeypatch), threading.Event()
    with store.open(url) as s:
        f = [fx.fill(s, tmp_path, w, minute=i) for i, w in enumerate(("alpha", "beta"))]
    bad, good = f[0]["tenant"], f[1]["tenant"]
    s = store.open(url)
    try:
        application = web.app(s)
        timer = api.Timer(s, application.console)
        real = store.Store.silences
        mode = {"how": "fail"}

        def silences(self, tenant, at):
            if tenant == bad and mode["how"] == "fail":
                raise store.StoreError("the database failed (a made-up fault)")
            if tenant == bad and mode["how"] == "slow":
                fx.until(lambda: fx.ended_of(timer.apart, "timer", good, then=lambda: clock.moved(61)),
                         "the end of the other customer's pass")
                assert gate.wait(fx.HUNG)
            return real(self, tenant, at)
        monkeypatch.setattr(store.Store, "silences", silences)
        timer.tick()
        assert [(x["tenant"], x["kind"], x["why"]) for x in s.installation_findings()] == [
            (bad, store.PASS_KIND, "fault")]
        mode["how"] = "slow"
        timer.tick()
        assert {x["why"] for x in s.installation_findings()} == {"late"}
        gate.set()
        fx.until(lambda: fx.ended_of(timer.apart, "timer", bad), "the end of the late pass")
        mode["how"] = "fail"
        timer.tick()   # late, then failing: never "on time again"
        assert [x["why"] for x in s.installation_findings()] == ["fault"]
        assert words.record_passed_again(s.customer(bad)["suffix"]) not in [r["what"] for r in s.installation_record()]
        mode["how"] = "well"
        api.Timer(s, application.console).tick()   # C-7: a new timer (a restart) reads the finding in the directory
        assert s.installation_findings() == [] and words.record_passed_again(s.customer(bad)["suffix"]) in [
            r["what"] for r in s.installation_record()]
        assert good not in {x["tenant"] for x in s.installation_findings(open_only=False)}
    finally:
        s.close()


# --- C-3: the one refusal on every road of sign-in where the store is not served or busy ----------------------------

@pytest.mark.parametrize("how", ["not served", "busy"])
def test_every_road_of_sign_in_answers_the_one_refusal_where_the_store_is_not_served_or_busy(url, monkeypatch, how):
    """The password, the second factor's code page, single sign-on's start and its return, the first run: never a
    503 - the same answer as a suffix not held."""
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 50)   # each road's own count is not what this test holds
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        admin(s, a, "alpha-admin")
        at = web.now()
        s.customer_code_make(b, store.digest_of("y" * 32), at, web.written(web.seconds(at) + 3600), ("op", "a code"))
        application = web.app(s, origin="https://console.example")
        c = TestClient(application, base_url="https://console.example", follow_redirects=False)
        fault = store.NotServed if how == "not served" else store.Busy
        for name in ("account", "sso", "session", "sso_pending_take", "accounts", "account_add"):
            real = getattr(store.Store, name)

            def turned(self, *args, _real=real, **kw):
                if args and args[0] in (a, b):
                    raise fault("turned while answered")
                return _real(self, *args, **kw)
            monkeypatch.setattr(store.Store, name, turned)

        def form(path):
            return fx.FORM.search(c.get(path).text).group(1)
        got = c.post("/sign-in/local", data={"form": form("/sign-in/local"), "name": "alpha-admin@alpha-organisation",
                                             "password": PASSWORD})
        assert got.status_code == 403   # the password
        c.cookies.set("__Host-" + web.SESSION_COOKIE, "%s.%s" % (a, "x" * 43))
        assert c.get("/sign-in/code").status_code == 303   # the code page: the session as not found
        coded = c.post("/sign-in/code", data={"form": "x" * 43, "code": "123456"})
        assert coded.status_code == 403, coded.status_code   # the code's one refusal, never a 503
        c.cookies.clear()
        first = c.post("/first-run", data={"form": form("/first-run"), "code": "%s.%s" % (b, "y" * 32),
                                           "name": "someone", "password": PASSWORD, "again": PASSWORD})
        assert first.status_code == 403   # the first run
        held, unheld = (c.get("/sign-in/oidc/start?name=" + t) for t in ("x@alpha-organisation", "x@not-held"))
        assert held.status_code == unheld.status_code != 503   # the start: as a suffix not held
        assert held.text == unheld.text
        assert c.get(web.BACK_PATH + "?state=s&code=c").status_code != 503   # the return


# --- C-4: a connection failing at any call is busy, and counted toward "not served: unreachable" --------------------

def test_a_connection_failing_under_an_engine_kept_open_is_busy_then_not_served_unreachable(url, tmp_path,
                                                                                           monkeypatch, caplog):
    with store.open(url) as s:
        f = [fx.fill(s, tmp_path, w, minute=i) for i, w in enumerate(("alpha", "beta"))]
    a = f[0]["tenant"]
    s = store.open(url)
    try:
        application = web.app(s)
        timer = api.Timer(s, application.console)
        timer.tick()
        own = fx.store_of(s, a)   # its engine kept open
        assert fx.store_of(s, a) is own

        def down(*args, **kwargs):
            raise store.OperationalError("connect", {}, Exception("the database is stopped (made up)"))
        monkeypatch.setattr(own._engine, "connect", down)
        monkeypatch.setattr(own._engine, "begin", down)
        with pytest.raises(store.Busy):
            s.endpoints(a)
        for _ in range(store.UNREACHABLE_PASSES):
            timer.tick()
        assert s.not_served() == {a: "unreachable"}
        (finding,) = [x for x in s.installation_findings() if x["kind"] == store.NOT_SERVED_KIND]
        assert (finding["tenant"], finding["why"]) == (a, "unreachable")
        assert words.record_not_served(s.customer(a)["suffix"], store.WHY["unreachable"]) in [
            r["what"] for r in s.installation_record()]
        assert s.endpoints(f[1]["tenant"])   # the other is served
    finally:
        s.close()


# --- C-7: a key's finding read from the directory, ended at the start after the key is put back ---------------------

def test_a_key_put_back_while_the_console_was_stopped_ends_its_finding_at_the_next_start(url, tmp_path):
    import os
    from cryptography.fernet import Fernet
    keys = key_folder(tmp_path)
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        web.app(s, factor_key=factor, keys=str(keys)).console.seal_as([a, "x"], "secret")
    path = str(keys / (a + web.KEY_SUFFIX))
    with open(path, "rb") as handle:
        kept = handle.read()
    os.unlink(path)
    with store.open(url) as s:
        web.app(s, factor_key=factor, keys=str(keys))
        assert [x["kind"] for x in s.installation_findings()] == [store.KEY_KIND]
    with open(path, "wb") as handle:
        handle.write(kept)
    os.chmod(path, 0o600)
    with store.open(url) as s:
        web.app(s, factor_key=factor, keys=str(keys))
        assert s.installation_findings() == []
        assert words.record_key_well("alpha-organisation") in [r["what"] for r in s.installation_record()]


# --- C-8: a factor key that opens none of the sealed fields: the split refused before anything is made -------------

def test_the_split_refuses_a_factor_key_that_opens_none_of_the_sealed_fields(url, tmp_path):
    import os
    from cryptography.fernet import Fernet
    from raqib2.server import copy
    keys = key_folder(tmp_path)
    filled = sealed_single(url, tmp_path, Fernet.generate_key())
    said = []
    assert copy.split(url, said.append, True, places=places_for(url, filled), factor_key=Fernet.generate_key(),
                      keys=str(keys)) == copy.REFUSED
    assert "opens none of the" in said[-1] and store.held_form(url)[0] == "single" and os.listdir(str(keys)) == []
