"""ADR-0022 Amendment A (P9.1b), part one: the fixes of P9.1's review on the console - each can go red on the code of
454cd31. Against the tests' stand-in provider over TLS on the loopback (the loopback's refusal lifted for it alone);
no real provider and no real browser is measured. On SQLite and on each database the tests are given."""

import html
import threading
import time
import urllib.parse

import pytest
import sso_stand as stand
from raqib2 import cli
from raqib2.server import sso, store, web, words
from test_server_provider import act, code_now, give_code, turn_on
from test_server_web import FACTOR_KEY, PASSWORD, add_account, client, clock, fast_digests, form_of  # noqa: F401
from test_server_web import sign_in, url  # noqa: F401
from test_sso_console import (ORIGIN, back, fresh, installation, lifted, local, notice, person, provider,  # noqa: F401
                              refusals, signed, sso_on, started)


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
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    add_account(s, tenant, "plain-admin", "administrator")
    record = len(s.record(tenant))
    called = writes(monkeypatch)
    right = local(client(application, https=True), "plain-admin@alpha-organisation", PASSWORD)
    right_writes = list(called)
    called.clear()
    wrong = local(client(application, https=True), "plain-admin@alpha-organisation", "not the password at all")
    assert right.status_code == wrong.status_code == 403 and notice(right) == notice(wrong)
    assert right_writes == list(called) == ["attempt"] and len(s.record(tenant)) == record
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
    long_sub = "s" * store.SUB_MOST
    assert signed(application, provider, sub=long_sub)[1].status_code == 200
    assert s.account_way(tenant, "person")["sub"] == long_sub
    _c, refused = signed(application, provider, sub="another")
    assert refused.status_code == 403
    assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_sso_refused("bound elsewhere", "person")
    assert words.SSO_REFUSED_SAID["bound at once"] and words.sso_bound_at_once("person")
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
    assert give_code(glass, code_now(key)).headers["location"] == "/fleet"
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


def test_after_an_issuer_s_change_an_account_is_refused_until_it_is_unbound(refusals, url, clock, provider, lifted):
    got = installation(url, clock, provider)
    s, tenant, application, key = got["store"], got["tenant"], got["app"], got["key"]
    person(s, tenant)
    assert signed(application, provider)[1].status_code == 200
    s.account_unbind(tenant, "person", web.now(), ("x", "y"))   # stands for an issuer's change: bound elsewhere
    s.account_bind(tenant, "person", "https://old-sign-in.example/realm", stand.SUB, web.now(), ("x", "old"))
    _c, refused = signed(application, provider)
    assert refused.status_code == 403   # bound to the old issuer: refused
    glass = client(application, https=True)
    local(glass, "alpha-admin@alpha-organisation", PASSWORD)
    clock.t += web.STEP
    give_code(glass, code_now(key))
    clock.t += web.STEP
    done = act(glass, clock, "/accounts", key, act="unbind", name="person")
    assert notice(done) == words.ACCOUNT_UNBOUND
    assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_unbound("person")
    assert signed(application, provider)[1].status_code == 200
    got["store"].close()


# --- A-11: a provider's silence ------------------------------------------------------------------------------------------

def test_a_failed_daily_fetch_is_a_record_line_two_in_a_row_an_alarm_once_and_a_success_recorded(url, clock, provider,
                                                                                                lifted):
    got = installation(url, clock, provider)
    s, tenant, console = got["store"], got["tenant"], got["app"].console
    provider.answers["/realm/.well-known/openid-configuration"] = (503, b"{}", {})
    for n in range(3):
        clock.t += console.DAY + 1
        console.sso_tick(tenant, web.now()).join(10)
    lines = [r["what"] for r in s.record(tenant) if r["who"] == store.SSO_CHECK_WHO]
    assert len(lines) == 3 and all("refused by status (503)" in x for x in lines)
    alarms = [f for f in s.findings(tenant) if f["detail"] == words.sso_check_alarm(store.SSO_CHECK_ALARM)]
    assert len(alarms) == 1   # once
    del provider.answers["/realm/.well-known/openid-configuration"]
    clock.t += console.DAY + 1
    console.sso_tick(tenant, web.now()).join(10)
    assert s.record(tenant, newest=True, limit=1)[0]["what"] == store.CHECK_AGAIN % 3
    assert s.sso(tenant)["check_word"] == store.CHECK_TAKEN
    glass = client(got["app"], https=True)   # the page says the last check's time and its word
    local(glass, "alpha-admin@alpha-organisation", PASSWORD)
    give_code(glass, code_now(got["key"]))
    assert store.CHECK_TAKEN in html.unescape(glass.get("/settings").text)
    got["store"].close()


# --- A-13, A-14: the alarms of a change; a mark for one act -----------------------------------------------------------

def test_every_change_that_can_change_who_gets_in_is_an_alarm(url, clock, provider, lifted):
    got = installation(url, clock, provider)
    s, tenant, admin, key = got["store"], got["tenant"], got["admin"], got["key"]
    before = len([f for f in s.findings(tenant) if f["kind"] == store.SSO_CHANGED])
    found = act(admin, clock, "/settings", key, act="sso_discover", issuer=provider.issuer, trust=provider.trust)
    confirmed = found.text.split('name="confirmed" value="')[1].split('"')[0]
    act(admin, clock, "/settings", key, act="sso_set", issuer=provider.issuer, trust=provider.trust, enabled="on",
        client_id=stand.CLIENT, name_claim="email", confirmed=confirmed)
    act(admin, clock, "/settings", key, act="sso_roles", roles="administrator raqib-admins")
    details = [f["detail"] for f in s.findings(tenant) if f["kind"] == store.SSO_CHANGED][before:]
    assert len(details) == 2 and "name claim" in details[0] and "raqib-admins" in details[1]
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
    real = provider.token_for
    for name in ("crit", "jku", "x5u", "jwk"):
        provider.token_for = lambda nonce, _n=name, **claims: stand.signed(
            provider.rsa, {"alg": "RS256", "kid": "rsa-one", _n: provider.issuer + "/keys"},
            dict(stand.claims_of(provider.issuer, nonce, provider.now()), **claims))
        _c, refused = signed(application, provider)
        assert refused.status_code == 403 and provider.count("/realm/keys") == 0, name
    provider.token_for = real
    assert signed(application, provider)[1].status_code == 200 and provider.count("/realm/keys") == 1
    begun = time.monotonic()
    for n in range(200):
        provider.kid["rsa"] = "unknown-%d" % n
        _c, waited = signed(application, provider)
        assert notice(waited) == words.SSO_KEYS_WAIT
    assert provider.count("/realm/keys") <= 2 and time.monotonic() - begun < 600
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
