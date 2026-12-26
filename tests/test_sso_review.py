"""ADR-0022 Amendment A (P9.1b), part one: the fixes of P9.1's review on the console - each can go red on the code of
454cd31. Against the tests' stand-in provider over TLS on the loopback (the loopback's refusal lifted for it alone);
no real provider and no real browser is measured. On SQLite and on each database the tests are given."""

import html
import threading
import time
import types
import urllib.parse

import pytest
import server_fixtures as fx
import sso_stand as stand
from raqib2 import cli
from raqib2.server import sso, store, web, words
from test_server_provider import act, code_now, give_code, turn_on
from test_server_web import FACTOR_KEY, PASSWORD, add_account, client, clock, fast_digests, form_of  # noqa: F401
from test_server_web import sign_in, url  # noqa: F401
from test_sso_console import (CONFIRMED, ORIGIN, back, fresh, installation, lifted, local, notice, person,  # noqa: F401
                              provider, refusals, signed, sso_on, started)


def writes(monkeypatch):
    """Every write method of the store called, by name, in order."""
    called = []
    for name, method in list(vars(store.Store).items()):
        if callable(method) and getattr(method, "writes", False):
            monkeypatch.setattr(store.Store, name, lambda self, *a, _m=method, _n=name, **k: called.append(_n) or _m(
                self, *a, **k))
    return called


# --- A-1 (must): a fresh sign-in is a sign-in --------------------------------------------------------------------------

def test_a_person_lowered_at_the_provider_between_sign_in_and_a_fresh_one_gets_no_mark_by_the_old_role(
        refusals, url, clock, provider, lifted):
    got = installation(url, clock, provider, roles="administrator raqib-admins\nanalyst raqib-analysts",
                       group_claim="groups")
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant, role="analyst")
    c, done = signed(application, provider, groups=["raqib-analysts"])
    assert done.status_code == 200 and s.account(tenant, "person")["role"] == "analyst"
    s.account_role_set(tenant, "person", "administrator", web.now(), ("alpha-admin", "raised"))   # held here only
    marked = fresh(c, provider, "accounts.provider", groups=["raqib-analysts"])   # the provider says analyst
    assert notice(marked) == words.SSO_FRESH_DONE and s.account(tenant, "person")["role"] == "analyst"
    page = c.get("/fleet")
    refused = c.post("/accounts", data={"form": form_of(page), "act": "provider", "name": "x", "provider_name": "x",
                                        "role": "auditor"})
    assert refused.status_code == 403   # the act judged by the role as written
    out = fresh(c, provider, "accounts.provider", groups=["nothing-mapped"])   # taken out of every mapped group
    assert notice(out) == words.SSO_NO_ROLE and c.get("/fleet").headers["location"] == "/sign-in"
    assert s.sso_fresh_spend(tenant, store.digest_of("x"), "accounts.provider", web.now()) is False
    got["store"].close()


# --- A-2 (must): break-glass by the store's one test -------------------------------------------------------------------

def test_a_marked_account_whose_factor_is_reset_loses_its_mark_and_signs_in_no_more_while_on(url, clock, provider,
                                                                                            lifted):
    got = installation(url, clock, provider)
    s, tenant, application, admin, key = got["store"], got["tenant"], got["app"], got["admin"], got["key"]
    add_account(s, tenant, "glass-two", "administrator")
    other = client(application, https=True)
    assert local(other, "glass-two@alpha-organisation", PASSWORD).status_code == 403   # not marked
    s.account_role_set(tenant, "glass-two", "administrator", web.now(), ("x", "y"))
    two = client(application, https=True)
    s.factor_begin(tenant, "glass-two", application.console.seal_as([tenant, "glass-two"], "JBSWY3DPEHPK3PXP"),
                   web.now())
    s.factor_confirm(tenant, "glass-two", 1, [store.digest_of("s%d" % n) for n in range(10)], web.now(), ("x", "y"))
    s.account_way_set(tenant, "glass-two", "break-glass", web.now(), ("x", "marked"))
    assert local(two, "glass-two@alpha-organisation", PASSWORD).headers["location"] == "/sign-in/code"   # A-2: never
    reset = act(admin, clock, "/accounts", key, act="reset", name="glass-two")              # whole before its code
    assert notice(reset) == words.FACTOR_RESET and s.account_way(tenant, "glass-two")["way"] == "local"
    again = client(application, https=True)
    refused = local(again, "glass-two@alpha-organisation", PASSWORD)
    assert refused.status_code == 403 and notice(refused) == words.SIGN_IN_REFUSED
    got["store"].close()


# --- A-3 (must): a right password refused costs what a wrong one costs -----------------------------------------------

def test_a_right_password_refused_while_on_writes_what_a_wrong_one_writes_and_no_line_of_its_own(url, clock, provider,
                                                                                                lifted, monkeypatch):
    """A-3, ADR-0023 A-21 (G-4): while single sign-on is on, a right password refused costs what a wrong one costs -
    the same reads and the same writes: the same methods of the store called, in the same order, and the same
    statements given to each engine (the directory's and the customer's store's), in the same order; one counted try
    each, and no line of its own."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    add_account(s, tenant, "plain-admin", "administrator")
    record = len(s.record(tenant))
    called = writes(monkeypatch)
    every, said = [], []
    for cls in (store.Store, store.Directory):   # every method, reads among them, by name in order
        for name, method in list(vars(cls).items()):
            if isinstance(method, types.FunctionType) and not name.startswith("__"):
                monkeypatch.setattr(cls, name, lambda self, *a, _m=method, _n=name, **k: every.append(_n) or _m(
                    self, *a, **k))
    engines = [(s._directory._engine, "directory"), (fx.store_of(s, tenant)._engine, "store")]
    heard = [(engine, lambda conn, cursor, statement, params, context, many, _r=role: said.append((_r, statement)))
             for engine, role in engines]
    for engine, fn in heard:
        store.sa_event.listen(engine, "before_cursor_execute", fn)
    try:
        runs = []
        for password in ("not the password at all", PASSWORD, "not the password at all"):   # the first: warmed alike
            for held in (called, every, said):
                held.clear()
            answer = local(client(application, https=True), "plain-admin@alpha-organisation", password)
            runs.append((answer.status_code, notice(answer), list(called), list(every), list(said)))
    finally:
        for engine, fn in heard:
            store.sa_event.remove(engine, "before_cursor_execute", fn)
    _warm, right, wrong = runs
    assert right[:2] == wrong[:2] == (403, words.SIGN_IN_REFUSED)
    assert right[2] == wrong[2] == ["attempt"] and len(s.record(tenant)) == record   # one counted try; no line
    assert right[3] == wrong[3] and "account" in right[3] and "sso_lead" in right[3]   # the same reads, in order
    assert right[4] == wrong[4] and {r for r, _ in right[4]} == {"directory", "store"}   # the same at each engine
    got["store"].close()


# --- A-5, A-6, A-7: the start's reads, a sign-in passes what its start counted, the return before its first write -----

def test_the_public_start_reads_alike_whatever_the_suffix_until_its_answer(url, clock, provider, lifted, monkeypatch):
    got = installation(url, clock, provider)
    s, application = got["store"], got["app"]
    s.tenant_add(store.new_tenant_id(), "Beta organisation", web.now())
    calls = []
    for name in ("tenant_signing", "attempt", "sso", "sso_lead", "account"):
        for cls in [c for c in (store.Store, store.Directory) if name in vars(c)]:   # ADR-0023: as held
            method = vars(cls)[name]
            monkeypatch.setattr(cls, name, lambda self, *a, _m=method, _n=name, **k: calls.append(_n) or _m(
                self, *a, **k))
    seen = []
    for typed in ("x@not-held-anywhere", "x@beta-organisation", "x@alpha-organisation"):
        calls.clear()
        client(application, https=True).get("/sign-in/oidc/start?" + urllib.parse.urlencode({"name": typed}))
        seen.append(list(calls))
    assert seen[0] == seen[1] == seen[2] == ["tenant_signing", "attempt", "sso"]
    got["store"].close()


def test_twelve_people_from_one_source_sign_in_in_a_row_with_no_wait(url, clock, provider, lifted):
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    for n in range(12):
        person(s, tenant, name="person-%d" % n, provider_name="person-%d@sign-in.example" % n)
    for n in range(12):
        c, done = signed(application, provider, "person-%d@alpha-organisation" % n, sub="sub-%d" % n,
                         preferred_username="person-%d@sign-in.example" % n)
        assert done.status_code == 200, (n, notice(done))
    got["store"].close()


def test_a_return_with_no_seal_writes_nothing_and_every_refusal_of_it_is_the_one_answer(refusals, url, clock,
                                                                                       provider, lifted, monkeypatch):
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant)
    called = writes(monkeypatch)
    forged = client(application, https=True)
    forged.cookies.set(web.BINDING_COOKIE, "%s.%s.%s" % (tenant, "a" * 43, "b" * 43), domain="console.example",
                       path=web.BINDING_PATH)
    refused = back(forged, {"code": "c", "state": "s"})
    assert refused.status_code == 403 and notice(refused) == words.SSO_ROAD_REFUSED and called == []
    nobody = client(application, https=True)   # a cookie sealed by the console that names no organisation
    response = web.Response()
    application.console.binding_set(response, store.new_tenant_id(), "a" * 43, "b" * 43)
    nobody.cookies.set(web.BINDING_COOKIE, response.headers["set-cookie"].split(";")[0].split("=", 1)[1],
                       domain="console.example", path=web.BINDING_PATH)
    answer = back(nobody, {"code": "c", "state": "s"})
    assert answer.status_code == 403 and notice(answer) == words.SSO_ROAD_REFUSED
    c, query = started(application)
    given = provider.give(query, preferred_username="person@sign-in.example")
    binding = c.cookies.get(web.BINDING_COOKIE)
    answers = []

    def returning():
        one = client(application, https=True)
        one.cookies.set(web.BINDING_COOKIE, binding, domain="console.example", path=web.BINDING_PATH)
        answers.append(back(one, given).status_code)

    runs = [threading.Thread(target=returning) for _ in range(2)]
    for t in runs:
        t.start()
    for t in runs:
        t.join(30)
    assert sorted(answers) == [200, 403]   # two returns of one state at once: one signs in, one the one answer
    got["store"].close()


# --- A-8, A-9: the name claim and the subject -------------------------------------------------------------------------

def test_no_default_name_claim_email_must_be_verified_and_an_administrator_s_first_binding_is_an_alarm(
        refusals, url, clock, provider, lifted):
    got = installation(url, clock, provider)
    s, tenant, application, admin, key = got["store"], got["tenant"], got["app"], got["admin"], got["key"]
    assert s.sso(tenant)["name_claim"] == "preferred_username"
    found = act(admin, clock, "/settings", key, act="sso_discover", issuer=provider.issuer, trust=provider.trust)
    unnamed = act(admin, clock, "/settings", key, act="sso_set", issuer=provider.issuer, trust=provider.trust,
                  client_id=stand.CLIENT, enabled="on", confirmed=found.text.split('name="confirmed" value="')[1]
                  .split('"')[0])
    assert notice(unnamed) == words.SSO_NAME_CLAIM_NEEDED
    assert words.SSO_NAME_CLAIM_SAYS in html.unescape(admin.get("/settings").text)
    person(s, tenant, name="boss", role="administrator", provider_name="boss@sign-in.example")
    done = signed(application, provider, sub="boss-subject-0001", preferred_username="boss@sign-in.example")[1]
    assert done.status_code == 200
    (bound,) = [f for f in s.findings(tenant) if f["kind"] == store.SSO_BOUND]
    assert bound["alarm"] == 1 and "boss" in bound["detail"] and "boss-subject-0001" not in bound["detail"]
    with store.open(url) as other:   # where the name claim is email, email_verified must be true
        other.sso_set(tenant, dict({k: s.sso(tenant)[k] for k in ("issuer", "client_id", "trust", "group_claim",
                                                                    "scopes")}, name_claim="email", enabled=True,
                                   secret=None, found=None, roles=None), web.now(), ("alpha-admin", "email"))
    person(s, tenant, name="mail", provider_name="mail@sign-in.example")
    for verified in (None, False, "true"):
        _c, refused = signed(application, provider, sub="mail-sub", email="mail@sign-in.example",
                             email_verified=verified)
        assert refused.status_code == 403
        assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_sso_refused("email not verified")
    _c, taken = signed(application, provider, sub="mail-sub", email="mail@sign-in.example", email_verified=True)
    assert taken.status_code == 200
    got["store"].close()


def test_a_subject_of_255_bytes_binds_and_a_name_bound_elsewhere_is_its_own_kind(refusals, url, clock, provider,
                                                                                 lifted):
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant)
    person(s, tenant, name="second", provider_name="second@sign-in.example")
    person(s, tenant, name="third", provider_name="third@sign-in.example")

    def refusals_of():   # ADR-0023 A-21 (G-4): what each refusal wrote - its line, and the findings it opened
        return s.record(tenant, newest=True, limit=1)[0]["what"], [
            (f["kind"], f["detail"], f["alarm"]) for f in s.findings(tenant) if f["kind"] == store.SSO_REFUSED]
    for too_long in ("s" * (store.SUB_MOST + 1), chr(0xE9) * 128):   # 256 bytes: of one byte each, and of two
        _c, refused = signed(application, provider, sub=too_long, preferred_username="third@sign-in.example")
        assert refused.status_code == 403   # the reader's bound is of bytes: a subject refused for its form
        assert refusals_of() == (words.record_sso_refused("subject"), [])   # its own kind; no alarm
        assert s.account_way(tenant, "third")["sub"] is None
    long_sub = "s" * store.SUB_MOST
    assert signed(application, provider, sub=long_sub)[1].status_code == 200
    assert s.account_way(tenant, "person")["sub"] == long_sub   # 255 bytes: bound, and kept whole by the store
    _c, refused = signed(application, provider, sub="another")
    assert refused.status_code == 403
    elsewhere = (store.SSO_REFUSED, words.sso_bound_elsewhere("person"), 1)
    assert refusals_of() == (words.record_sso_refused("bound elsewhere", "person"), [elsewhere])   # its kind, an alarm
    real = store.Store.session_add   # ADR-0024 B-1: the write a first sign-in's binding is made in
    raced = []

    def other_first(self, tenant_, digest, name, form, at, *args, **kwargs):   # two first sign-ins of one name at
        if not raced:   # once: the other's binding written between this one's read and write
            raced.append(name)
            self.account_bind(tenant_, name, kwargs["subject"][0], "the-other-sign-in", at, (name, "the other sign-in"))
        return real(self, tenant_, digest, name, form, at, *args, **kwargs)
    store.Store.session_add = other_first
    try:
        _c, refused = signed(application, provider, sub="second-sub", preferred_username="second@sign-in.example")
    finally:
        store.Store.session_add = real
    assert raced == ["second"] and refused.status_code == 403
    at_once = (store.SSO_REFUSED, words.sso_bound_at_once("second"), 1)
    assert refusals_of() == (words.record_sso_refused("bound at once", "second"), [elsewhere, at_once])
    assert s.account_way(tenant, "second")["sub"] == "the-other-sign-in"   # the first stands; the second bound nothing
    got["store"].close()


# --- A-10: who turns it off, what ends, the command, the unbinding ---------------------------------------------------

def test_turning_on_ends_other_sessions_turning_off_is_a_break_glass_sign_in_s_and_ends_the_provider_s(
        refusals, url, clock, provider, lifted, capsys):
    s = store.make(url)
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, "Alpha organisation", web.now())
    add_account(s, tenant, "alpha-admin", "administrator")
    add_account(s, tenant, "watcher", "analyst")
    application = web.app(s, origin=ORIGIN, factor_key=FACTOR_KEY)
    admin = client(application, https=True)
    sign_in(admin, "Alpha organisation", "alpha-admin")
    key, _ = turn_on(admin, clock)
    act(admin, clock, "/accounts", key, act="way", name="alpha-admin", glass="on")
    watcher = client(application, https=True)
    assert sign_in(watcher, "Alpha organisation", "watcher").status_code == 303
    sso_on(admin, clock, key, provider)
    assert watcher.get("/fleet").headers["location"] == "/sign-in"   # every session but the one that did it
    assert admin.get("/fleet").status_code == 200
    person(s, tenant)
    by_provider, _ = signed(application, provider)
    off = act(admin, clock, "/settings", key, act="sso_set", issuer=provider.issuer, trust=provider.trust,
              client_id=stand.CLIENT, name_claim="preferred_username")
    assert notice(off) == words.SSO_OFF_BY_GLASS   # a local session opened before it was on
    glass = client(application, https=True)
    assert local(glass, "alpha-admin@alpha-organisation", PASSWORD).headers["location"] == "/sign-in/code"
    clock.t += web.STEP
    assert give_code(glass, code_now(key)).headers["location"] == "/overview"
    clock.t += web.STEP
    done = act(glass, clock, "/settings", key, act="sso_set", issuer=provider.issuer, trust=provider.trust,
               client_id=stand.CLIENT, name_claim="preferred_username")
    assert notice(done) == words.SSO_SET_DONE and s.sso(tenant)["enabled"] == 0
    assert by_provider.get("/fleet").headers["location"] == "/sign-in"   # the provider's sessions ended
    assert cli.main(["server", "sso-off", "--db", url, "--organisation", "alpha-organisation"]) == 0
    assert "single sign-on of Alpha organisation is off" in capsys.readouterr().out
    assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_server_command(
        words.record_sso_off("Alpha organisation"))
    assert [f for f in s.findings(tenant) if f["detail"] == words.sso_off_alarm("Alpha organisation")]
    s.close()


def test_after_an_issuer_s_change_an_account_is_refused_until_it_is_unbound(refusals, url, clock, provider, lifted,
                                                                         tmp_path):
    """A-10, ADR-0023 A-21 (G-4): the issuer changed for real - on the Settings page, by a break-glass administrator in
    a session made at /sign-in/local, to a second stand-in provider of its own issuer. The provider's sessions end; the
    account stays bound to the old issuer and is refused (bound elsewhere) through the new one until it is unbound,
    one account, by a guarded act of its own, recorded; then its next sign-in binds it to the new issuer."""
    got = installation(url, clock, provider)
    s, tenant, application, key = got["store"], got["tenant"], got["app"], got["key"]
    person(s, tenant)
    before, done = signed(application, provider)
    assert done.status_code == 200 and before.get("/fleet").status_code == 200
    assert (s.account_way(tenant, "person")["iss"], s.account_way(tenant, "person")["sub"]) == (provider.issuer,
                                                                                                stand.SUB)
    glass = client(application, https=True)
    local(glass, "alpha-admin@alpha-organisation", PASSWORD)
    clock.t += web.STEP
    give_code(glass, code_now(key))
    clock.t += web.STEP
    (tmp_path / "second").mkdir()
    second = stand.Provider(tmp_path / "second" / "")
    second.now = provider.now
    try:
        assert second.issuer != provider.issuer
        sso_on(glass, clock, key, second)   # the issuer changed on the page: discovered, confirmed, set with its secret
        assert s.sso(tenant)["issuer"] == second.issuer and s.sso(tenant)["enabled"] == 1
        assert before.get("/fleet").headers["location"] == "/sign-in"   # every session a provider made, ended
        _c, refused = signed(application, second)
        assert refused.status_code == 403   # bound to the old issuer: refused through the new one
        assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_sso_refused("bound elsewhere",
                                                                                             "person")
        assert s.account_way(tenant, "person")["iss"] == provider.issuer   # still the old issuer's
        unbound = act(glass, clock, "/accounts", key, act="unbind", name="person")
        assert notice(unbound) == words.ACCOUNT_UNBOUND
        assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_unbound("person")
        assert signed(application, second)[1].status_code == 200
        assert s.account_way(tenant, "person")["iss"] == second.issuer   # bound again, to the new issuer
    finally:
        second.close()
    got["store"].close()


def test_neither_a_provider_s_person_nor_an_entered_operator_turns_it_off_or_changes_its_issuer(
        refusals, url, clock, provider, lifted, tmp_path, capsys):
    """A-10, ADR-0023 A-21 (G-4): turning single sign-on off, or changing its issuer, is a break-glass administrator's
    alone - in a provider's installation, an administrator who came by the provider (its fresh mark for the act and its
    console code given) and an operator entered as the customer's administrator (its own password and code) each pass
    the act's guard and are refused, both acts, with the setting left as it was."""
    from test_server_provider import source, typed
    from test_server_web import first_run
    assert cli.main(["server", "init", "--db", url, "--organisation", "Alpha organisation", "--provider"]) == 0
    said = capsys.readouterr().out.splitlines()
    s = store.open(url)
    application = web.app(s, origin=ORIGIN, factor_key=FACTOR_KEY)
    assert first_run(client(application, https=True), said[-1]).status_code == 200
    assert first_run(client(application, https=True), said[2], name="op-one").status_code == 200
    op = client(application, https=True, **source(50))
    assert typed(op, "op-one@provider").headers["location"] == "/provider"
    op_key, _spare = turn_on(op, clock)
    alpha = s.tenant_named("Alpha organisation")
    act(op, clock, "/provider", op_key, act="sso_private", tenant=alpha, allowed="on")   # the stand-in's loopback
    admin = client(application, https=True)
    assert sign_in(admin, "Alpha organisation", "alpha-admin").status_code == 303
    key, _spare = turn_on(admin, clock)
    act(admin, clock, "/accounts", key, act="way", name="alpha-admin", glass="on")
    sso_on(admin, clock, key, provider)
    (tmp_path / "second").mkdir()
    second = stand.Provider(tmp_path / "second" / "")
    second.now = provider.now
    held = dict(s.sso(alpha))
    asked = dict(trust=provider.trust, client_id=stand.CLIENT, name_claim="preferred_username", scope_email="on")

    def refused(c, seat_key, before=None):   # off, then the issuer changed: each passes the guard, each refused
        for data in (dict(asked, act="sso_set", issuer=provider.issuer),
                     dict(asked, act="sso_set", issuer=second.issuer, trust=second.trust, enabled="on",
                          secret=stand.SECRET)):
            if data["issuer"] == second.issuer:
                if before is not None:
                    before("settings.sso_discover")
                found = act(c, clock, "/settings", seat_key, act="sso_discover", issuer=second.issuer,
                            trust=second.trust)
                assert notice(found) == words.SSO_FOUND_SAYS, notice(found)
                data["confirmed"] = CONFIRMED.search(found.text).group(1)
            if before is not None:
                before("settings.sso_set")
            got = act(c, clock, "/settings", seat_key, **data)
            assert got.status_code == 403 and notice(got) == words.SSO_OFF_BY_GLASS, notice(got)
            assert dict(s.sso(alpha)) == held   # nothing changed
    try:
        boss_key = "JBSWY3DPEHPK3PXP"   # an administrator by the provider, its console's second factor on
        person(s, alpha, name="boss", role="administrator", provider_name="boss@sign-in.example")
        s.factor_begin(alpha, "boss", application.console.seal_as([alpha, "boss"], boss_key), web.now())
        s.factor_confirm(alpha, "boss", 1, [store.digest_of("s%d" % n) for n in range(10)], web.now(), ("x", "y"))
        claims = dict(sub="boss-subject", preferred_username="boss@sign-in.example")
        boss, done = signed(application, provider, "boss@alpha-organisation", **claims)
        assert done.status_code == 200
        clock.t += web.STEP
        assert give_code(boss, code_now(boss_key)).headers["location"] == "/overview"
        clock.t += web.STEP

        def marked(act_):   # its fresh sign-in at the provider for the one act, in the password's place
            assert notice(fresh(boss, provider, act_, **claims)) == words.SSO_FRESH_DONE, act_
        refused(boss, boss_key, before=marked)
        inside = act(op, clock, "/provider", op_key, act="enter", role="administrator", tenant=alpha,
                     reason="the customer's ticket 7")
        assert inside.headers["location"] == "/overview"
        refused(op, op_key)
    finally:
        second.close()
        s.close()


# --- A-11: a provider's silence ------------------------------------------------------------------------------------------

def test_a_failed_daily_fetch_is_a_record_line_two_in_a_row_an_alarm_once_and_a_success_recorded(url, clock, provider,
                                                                                                lifted):
    got = installation(url, clock, provider)
    s, tenant, console = got["store"], got["tenant"], got["app"].console
    provider.answers["/realm/.well-known/openid-configuration"] = (503, b"{}", {})
    for n in range(3):
        clock.t += console.DAY + 1
        console.sso_tick(tenant, web.now()).join(fx.HUNG)
    lines = [r["what"] for r in s.record(tenant) if r["who"] == store.SSO_CHECK_WHO]
    assert len(lines) == 3 and all("refused by status (503)" in x for x in lines)
    alarms = [f for f in s.findings(tenant) if f["detail"] == words.sso_check_alarm(store.SSO_CHECK_ALARM)]
    assert len(alarms) == 1   # once
    del provider.answers["/realm/.well-known/openid-configuration"]
    clock.t += console.DAY + 1
    console.sso_tick(tenant, web.now()).join(fx.HUNG)
    assert s.record(tenant, newest=True, limit=1)[0]["what"] == store.CHECK_AGAIN % 3
    assert s.sso(tenant)["check_word"] == store.CHECK_TAKEN
    glass = client(got["app"], https=True)   # the page says the last check's time and its word
    local(glass, "alpha-admin@alpha-organisation", PASSWORD)
    give_code(glass, code_now(got["key"]))
    assert store.CHECK_TAKEN in html.unescape(glass.get("/settings").text)
    got["store"].close()


# --- A-13, A-14: the alarms of a change; a mark for one act -----------------------------------------------------------

def test_every_change_that_can_change_who_gets_in_is_an_alarm(url, clock, provider, lifted, tmp_path):
    """A-13, ADR-0023 A-21 (G-4): each of the seven changes A-13 names, made alone on the Settings page while single
    sign-on is on - the client's id, the name claim, the roles claim, the trust, the confirmed addresses, the issuer, and
    a row of the role table added, changed and taken out - opens one finding with an alarm, in words that name that
    change and no other. (Turning it on and off: test_sso_store.py's test of on and off, and the tests of A-10.)"""
    got = installation(url, clock, provider)
    s, tenant, application, key = got["store"], got["tenant"], got["app"], got["key"]
    glass = client(application, https=True)   # a break-glass session made since it was on: it may change the issuer
    local(glass, "alpha-admin@alpha-organisation", PASSWORD)
    clock.t += web.STEP
    give_code(glass, code_now(key))
    clock.t += web.STEP
    (tmp_path / "second").mkdir()
    second = stand.Provider(tmp_path / "second" / "")
    second.now = provider.now

    def alarms():
        return [(f["detail"], f["alarm"]) for f in s.findings(tenant) if f["kind"] == store.SSO_CHANGED]

    def changed(act_, expected, **data):
        before = alarms()
        done = act(glass, clock, "/settings", key, act=act_, **data)
        assert notice(done) in (words.SSO_SET_DONE, words.SSO_ROLES_DONE), notice(done)
        said = dict({"on": False, "off": False, "issuer": None, "changed": [], "roles": ([], [], [])}, **expected)
        assert alarms() == before + [(words.sso_alarm(said, s.sso(tenant)["issuer"]), 1)], expected

    def setting(**over):   # the setting as held, with what is given changed
        held = s.sso(tenant)
        data = dict(issuer=held["issuer"], trust=held["trust"] or "", client_id=held["client_id"], enabled="on",
                    name_claim=held["name_claim"], group_claim=held["group_claim"] or "", scope_email="on")
        return dict(data, **over)

    def confirmed(issuer, trust):   # discovered on the page; the secret given again with what it confirms
        found = act(glass, clock, "/settings", key, act="sso_discover", issuer=issuer, trust=trust)
        return {"confirmed": CONFIRMED.search(found.text).group(1), "secret": stand.SECRET}
    try:
        changed("sso_set", {"changed": ["client id"]}, **setting(client_id="another-client"))
        changed("sso_set", {"changed": ["name claim"]}, **setting(name_claim="email"))
        changed("sso_set", {"changed": ["roles claim"]}, **setting(group_claim="groups"))
        both = provider.trust + second.trust   # the trust changed: an authority more, the provider's still in it
        changed("sso_set", {"changed": ["trust"]}, **setting(trust=both, **confirmed(provider.issuer, both)))
        provider.document["token_endpoint"] = provider.issuer + "/token-moved"
        changed("sso_set", {"changed": ["addresses"]}, **setting(**confirmed(provider.issuer, both)))
        changed("sso_set", {"issuer": provider.issuer, "changed": ["addresses"]},   # another issuer: its own addresses
                **setting(issuer=second.issuer, **confirmed(second.issuer, both)))
        changed("sso_roles", {"roles": (["raqib-admins"], [], [])}, roles="administrator raqib-admins")
        changed("sso_roles", {"roles": ([], ["raqib-admins"], [])}, roles="analyst raqib-admins")
        changed("sso_roles", {"roles": ([], [], ["raqib-admins"])}, roles="")
    finally:
        second.close()
    got["store"].close()


def test_a_fresh_mark_serves_its_one_act_its_session_and_its_organisation_alone(url, clock, provider, lifted):
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant, role="administrator")
    c, _ = signed(application, provider)
    page = c.get("/second-factor")
    for act_ in web.FRESH_PAGE_ACTS["second-factor"]:
        assert "fresh=second-factor.%s" % act_ in page.text
    fresh(c, provider, "second-factor.off")   # a mark for another act of the same page
    refused = c.post("/second-factor", data={"form": form_of(page), "act": "begin"})
    assert notice(refused) == words.SSO_FRESH_NEEDED
    digest = [k for k in s.copy_rows(tenant, "accounts") if k["name"] == "person"]
    assert digest and s.sso_fresh_spend(tenant, "ab" * 32, "second-factor.off", web.now()) is False   # another session
    other = store.new_tenant_id()
    s.tenant_add(other, "Beta organisation", web.now())
    assert s.sso_fresh_spend(other, "ab" * 32, "second-factor.off", web.now()) is False   # another organisation
    got["store"].close()


# --- A-15: the stand-in and the tests -----------------------------------------------------------------------------------

def test_the_return_refuses_crit_jku_x5u_jwk_before_any_keys_call_and_200_unknown_kids_make_one(
        refusals, url, clock, provider, lifted, monkeypatch):
    monkeypatch.setattr(web, "CONTINUE_FREE", 1000)   # ADR-0023 A-5, C-14: "continue"'s own count is not held here
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant)
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 1000)   # two hundred refusals from one source on purpose
    stood = time.monotonic()   # S-1: the road's clock stands: the two hundred fall within one five minutes
    monkeypatch.setattr(application.console.sso_road, "clock", lambda: stood)
    real = provider.token_for
    for name in ("crit", "jku", "x5u", "jwk"):
        provider.token_for = lambda nonce, _n=name, **claims: stand.signed(
            provider.rsa, {"alg": "RS256", "kid": "rsa-one", _n: provider.issuer + "/keys"},
            dict(stand.claims_of(provider.issuer, nonce, provider.now()), **claims))
        _c, refused = signed(application, provider)
        assert refused.status_code == 403 and provider.count("/realm/keys") == 0, name
    provider.token_for = real
    assert signed(application, provider)[1].status_code == 200 and provider.count("/realm/keys") == 1
    for n in range(200):
        provider.kid["rsa"] = "unknown-%d" % n
        _c, waited = signed(application, provider)
        assert notice(waited) == words.SSO_KEYS_WAIT
    assert provider.count("/realm/keys") <= 2
    got["store"].close()


def test_the_client_authenticates_by_basic_and_by_post_with_the_unsealed_secret_and_a_wrong_one_is_refused(
        refusals, url, clock, provider, lifted):
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant)
    assert signed(application, provider)[1].status_code == 200
    assert [x for x in provider.seen if x["path"] == "/realm/token"][-1]["authorization"].startswith("Basic ")
    with store.open(url) as other:   # the posted form, as a provider that offers it alone is set
        found = {k: s.sso(tenant)[k] for k in ("authorization", "token", "keys", "iss_sent")}
        other.sso_set(tenant, dict({k: s.sso(tenant)[k] for k in ("issuer", "client_id", "trust", "name_claim",
                                                                    "group_claim", "scopes")}, enabled=True,
                                   secret=None, found=dict(found, auth="client_secret_post"), roles=None),
                      web.now(), ("alpha-admin", "post"))
    assert signed(application, provider)[1].status_code == 200
    posted = [x for x in provider.seen if x["path"] == "/realm/token"][-1]
    assert posted["authorization"] is None and b"client_secret=" in posted["body"]
    provider.secret = "another-made-up-secret-9999"
    _c, refused = signed(application, provider)
    assert refused.status_code == 403 and notice(refused) == words.SSO_NOT_REACHED
    got["store"].close()


def test_pages_hold_no_code_state_or_token_and_the_provider_s_error_has_its_own_kind(refusals, url, clock, provider,
                                                                                    lifted):
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant)
    c, query = started(application)
    answer = provider.give(query, preferred_username="person@sign-in.example")
    pages = [back(c, answer)]
    pages += [c.get(p) for p in ("/fleet", "/findings", "/record")] + [got["admin"].get(p) for p in (
        "/record", "/settings", "/accounts")]
    marks = [answer["code"], answer["state"], query["nonce"], query["code_challenge"]] + provider.tokens
    assert [m for p in pages for m in marks if m in p.text or m in str(p.headers.get("location", ""))] == []
    c2, query2 = started(application)
    back(c2, {"error": "access_denied", "state": query2["state"], "iss": provider.issuer})
    assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_sso_refused("provider error",
                                                                                        "access_denied")
    got["store"].close()


def test_an_issuer_or_an_address_changed_at_the_console_without_the_secret_is_refused(refusals, url, clock, provider,
                                                                                    lifted):
    got = installation(url, clock, provider)
    s, tenant, admin, key = got["store"], got["tenant"], got["admin"], got["key"]
    held = s.sso(tenant)
    provider.document["jwks_uri"] = provider.issuer + "/keys-moved"   # an endpoint the console calls, changed
    found = act(admin, clock, "/settings", key, act="sso_discover", issuer=provider.issuer, trust=provider.trust)
    confirmed = found.text.split('name="confirmed" value="')[1].split('"')[0]
    refused = act(admin, clock, "/settings", key, act="sso_set", issuer=provider.issuer, trust=provider.trust,
                  enabled="on", client_id=stand.CLIENT, name_claim="preferred_username", confirmed=confirmed)
    assert notice(refused) == words.SSO_SECRET_AGAIN and s.sso(tenant) == held
    got["store"].close()


def test_a_fresh_token_of_another_subject_makes_no_mark_and_the_server_s_reset_of_the_last_glass_is_refused(
        refusals, url, clock, provider, lifted, capsys):
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant, role="administrator")
    c, _ = signed(application, provider)
    other = fresh(c, provider, "second-factor.begin", sub="another-subject")
    assert other.status_code == 403
    assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_sso_refused("fresh")
    page = c.get("/second-factor")
    assert notice(c.post("/second-factor", data={"form": form_of(page), "act": "begin"})) == words.SSO_FRESH_NEEDED
    s.account_role_set(tenant, "person", "analyst", web.now(), ("x", "lowered"))   # alpha-admin the one administrator
    assert cli.main(["server", "factor-reset", "--db", url, "--account", "alpha-admin@alpha-organisation"]) == 2
    assert "last break-glass administrator" in capsys.readouterr().err
    assert s.account(tenant, "alpha-admin")["factor_key"] and s.account_way(tenant, "alpha-admin")["way"] == (
        "break-glass")
    got["store"].close()
