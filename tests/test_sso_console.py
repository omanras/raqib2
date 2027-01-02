"""ADR-0022 on the console, end to end: the name first, the road there and back, accounts and roles, break-glass,
guarded acts by a fresh sign-in, two organisations - against the tests' stand-in provider over TLS on the loopback (its
certificate made for the test, trusted through the setting's own trust; the loopback's refusal lifted for it alone).
The browser's side is played by the test client, which honours neither SameSite nor a refresh: no real browser and no
real provider is measured here. On SQLite and on each database the tests are given."""

import html
import logging
import re
import threading
import urllib.parse

import pytest
import server_fixtures as fx
import sso_stand as stand
from raqib2.server import output, sso, store, web, words
from starlette.testclient import TestClient
from test_identity import CONSOLE, console_of
from test_server_provider import act, code_now, give_code, turn_on
from test_server_web import FACTOR_KEY, PASSWORD, add_account, client, clock, escaped, fast_digests, form_of  # noqa: F401
from test_server_web import sign_in, url  # noqa: F401

ORIGIN = "https://console.example"
START = re.compile(r'href="(/sign-in/oidc/start[^"]*)"')
NEXT = re.compile(r'url=([^"]+)"')
CONFIRMED = re.compile(r'name="confirmed" value="([^"]+)"')
NOTICE = re.compile(r'<p class="notice[^"]*"[^>]*>(.*?)</p>', re.S)


def logged(caplog):
    """What the console's own loggers wrote (the test client's own lines, the browser's side, are not the console's)."""
    return "\n".join(r.getMessage() for r in caplog.records if r.name.startswith("raqib2"))


@pytest.fixture
def refusals(monkeypatch):
    """For a test that refuses on purpose more than three times from the test client's one source: its free tries
    raised, so that what it holds is the refusal itself and not the source's wait (which a test below holds)."""
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 60)


@pytest.fixture
def lifted(monkeypatch):
    """The tests' own loopback taken for the stand-in alone (and a test below holds it refused otherwise)."""
    monkeypatch.setattr(output, "REFUSED_ALWAYS", output.REFUSED_ALWAYS[1:])
    monkeypatch.setattr(output, "own_address", lambda address: False)


@pytest.fixture
def provider(tmp_path):
    p = stand.Provider(tmp_path / "")
    p.now = lambda: web.seconds(web.now())
    yield p
    p.close()


def organisation(s, name, admin):
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, name, web.now())
    add_account(s, tenant, admin, "administrator")
    return tenant


def sso_on(c, clock, key, p, roles=None, **more):
    """The administrator's two guarded acts: the provider's addresses fetched and shown, then set with the secret."""
    found = act(c, clock, "/settings", key, act="sso_discover", issuer=p.issuer, trust=p.trust)
    assert found.status_code == 200 and escaped(words.SSO_FOUND_SAYS) in found.text, NOTICE.findall(found.text)
    data = dict(act="sso_set", issuer=p.issuer, trust=p.trust, client_id=stand.CLIENT, secret=stand.SECRET,
                confirmed=CONFIRMED.search(found.text).group(1), enabled="on", scope_email="on",
                name_claim="preferred_username")
    data.update(more)
    done = act(c, clock, "/settings", key, **{k: v for k, v in data.items() if v is not None})
    assert done.status_code == 200 and escaped(words.SSO_SET_DONE) in done.text, NOTICE.findall(done.text)
    if roles is not None:
        got = act(c, clock, "/settings", key, act="sso_roles", roles=roles)
        assert escaped(words.SSO_ROLES_DONE) in got.text
    return done


def installation(url_, clock, p, roles=None, **more):
    """A console of one organisation at an https origin: its administrator signed in, its second factor on, marked
    break-glass, and single sign-on set on to the stand-in."""
    s = store.make(url_)
    tenant = organisation(s, "Alpha organisation", "alpha-admin")
    application = web.app(s, origin=ORIGIN, factor_key=FACTOR_KEY)
    admin = client(application, https=True)
    assert sign_in(admin, "Alpha organisation", "alpha-admin").status_code == 303
    key, _spare = turn_on(admin, clock)
    marked = act(admin, clock, "/accounts", key, act="way", name="alpha-admin", glass="on")
    assert escaped(words.BREAK_GLASS_DONE) in marked.text, (   # Z-3: it says what the page said
        marked.status_code, NOTICE.findall(marked.text))
    sso_on(admin, clock, key, p, roles=roles, **more)
    return {"store": s, "tenant": tenant, "app": application, "admin": admin, "key": key}


def person(s, tenant, name="person", role="analyst", provider_name="person@sign-in.example"):
    s.account_add_provider(tenant, name, role, provider_name, web.kdf(), "0f" * 16, "ab" * 32, web.now(),
                           ("alpha-admin", "made"))


def started(application, typed="person@alpha-organisation", c=None):
    """The browser's road to the provider: the name, Continue, the console's own page, the start - (client, the
    query the provider is sent)."""
    c = c or client(application, https=True)
    page = c.get("/sign-in")
    lead = c.post("/sign-in", data={"form": form_of(page), "name": typed})
    assert lead.status_code == 200 and 'http-equiv="refresh"' in lead.text, lead.text[-400:]
    start = html.unescape(START.search(lead.text).group(1))
    went = c.get(start)
    assert went.status_code == 303, went.status_code
    return c, dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(went.headers["location"]).query))


def back(c, answer):
    return c.get("/sign-in/oidc/back?" + urllib.parse.urlencode(answer))


def signed(application, p, typed="person@alpha-organisation", **claims):
    claims.setdefault("preferred_username", "person@sign-in.example")
    c, query = started(application, typed)
    return c, back(c, p.give(query, **claims))


def local(c, typed, password):
    """The password page, the same in every installation and for every suffix (decision 11)."""
    page = c.get("/sign-in/local")
    return c.post("/sign-in/local", data={"form": form_of(page), "name": typed, "password": password})


def notice(page):
    found = NOTICE.search(page.text)
    return html.unescape(found.group(1)) if found else None


# --- decisions 5, 6, 12, 14: the road there and back ---------------------------------------------------------------

def test_a_person_made_first_signs_in_through_the_provider_bound_once_by_rs256_and_es256(url, clock, provider,
                                                                                          lifted):
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant)
    c, query = started(application)
    assert query["response_type"] == "code" and query["code_challenge_method"] == "S256"
    assert query["response_mode"] == "query" and query["scope"] == "openid email" and "prompt" not in query
    assert query["redirect_uri"] == ORIGIN + "/sign-in/oidc/back" and query["client_id"] == stand.CLIENT
    answer = provider.give(query, preferred_username="person@sign-in.example")
    done = back(c, answer)
    assert done.status_code == 200 and NEXT.search(done.text).group(1) == "/overview"
    assert notice(done) == words.SIGN_IN_BACK
    cookies = [v for k, v in done.headers.multi_items() if k == "set-cookie"]
    assert any(v.startswith("__Host-raqib2_session=") and "SameSite=strict" in v for v in cookies)
    assert any(v.startswith(web.BINDING_COOKIE + '=""') or (web.BINDING_COOKIE + "=") in v and "Max-Age=0" in v
               for v in cookies)
    assert c.get("/fleet").status_code == 200
    way = s.account_way(tenant, "person")
    assert (way["iss"], way["sub"]) == (provider.issuer, stand.SUB)
    assert [r["what"] for r in s.record(tenant)][-2:] == [words.record_sso_bound("person", provider.issuer),
                                                           words.record_sso_signed_in("person@sign-in.example")]
    provider.signer = "ec"   # ES256, by the same subject: found by iss and sub alone, the name claim not read
    c2, done2 = signed(application, provider, preferred_username="someone-else@sign-in.example")
    assert done2.status_code == 200 and c2.get("/fleet").status_code == 200
    for _ in range(24):   # decision 14: eight hours at most for a session by the provider, however used
        clock.t += 20 * 60
        assert c2.get("/fleet").status_code == 200
    clock.t += 20 * 60
    assert c2.get("/fleet").headers["location"] == "/sign-in"
    got["store"].close()


def test_a_return_without_its_binding_or_its_state_once_or_in_time_is_refused_before_the_token(refusals, url, clock, provider,
                                                                                               lifted, caplog):
    caplog.set_level(logging.DEBUG)
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant)
    tokens = lambda: provider.count("/realm/token")
    stranger = client(application, https=True)
    refused = stranger.get("/sign-in/oidc/back?code=made-up&state=made-up")   # no binding cookie
    assert refused.status_code == 403 and notice(refused) == words.SSO_ROAD_REFUSED and tokens() == 0
    a, query_a = started(application)
    b, query_b = started(application)
    answer_a = provider.give(query_a, preferred_username="person@sign-in.example")
    assert back(b, answer_a).status_code == 403 and tokens() == 0   # another browser's binding: its own state differs
    assert back(b, provider.give(query_b)).status_code == 403 and tokens() == 0   # and its row is spent: once
    binding = a.cookies.get(web.BINDING_COOKIE)
    assert back(a, answer_a).status_code == 200 and tokens() == 1
    replay = client(application, https=True)
    replay.cookies.set(web.BINDING_COOKIE, binding, domain="console.example", path=web.BINDING_PATH)
    assert back(replay, answer_a).status_code == 403 and tokens() == 1   # a state used once
    late, query = started(application)
    clock.t += store.SSO_PENDING_SECONDS + 1
    assert back(late, provider.give(query)).status_code == 403 and tokens() == 1   # after ten minutes
    for change, kind in ((dict(iss=None), "iss"), (dict(iss=provider.issuer + "/x"), "iss")):
        c, query = started(application)
        answer = dict(provider.give(query), **change)
        assert back(c, {k: v for k, v in answer.items() if v is not None}).status_code == 403, change
        assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_sso_refused(kind)
    c, query = started(application)
    said = back(c, {"error": "access_denied", "error_description": "MADE-UP-DESCRIPTION-OF-THE-PROVIDER",
                    "state": query["state"], "iss": provider.issuer})
    assert notice(said) == words.sso_provider_said("access_denied") and "MADE-UP-DESCRIPTION" not in said.text
    assert tokens() == 1
    marks = [answer_a["code"], answer_a["state"], query_a["nonce"], query_a["code_challenge"], binding,
             stand.SECRET, "MADE-UP-DESCRIPTION"] + provider.tokens
    held = repr(s.record(tenant)) + repr(s.findings(tenant)) + repr([s.copy_rows(tenant, t) for t in store.ORDER])
    assert logged(caplog) and [m for m in marks if m in logged(caplog) or m in held] == []
    got["store"].close()


def test_continue_reads_the_suffix_alone_and_a_suffix_not_known_answers_as_one_without_single_sign_on(
        url, clock, provider, lifted, monkeypatch):
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 20)   # ADR-0023 A-5: "continue" has a count of its own by source
    got = installation(url, clock, provider)
    s, application = got["store"], got["app"]
    organisation(s, "Beta organisation", "beta-admin")
    calls = []
    for name in ("tenant_signing", "sso_lead", "sso", "account", "account_way", "operator", "attempt",
                 "account_by_provider_name"):
        for cls in [c for c in (store.Store, store.Directory) if name in vars(c)]:   # ADR-0023: as held
            method = vars(cls)[name]
            monkeypatch.setattr(cls, name, lambda self, *a, _m=method, _n=name, **k: calls.append(_n) or _m(
                self, *a, **k))
    pages = {}
    c = client(application, https=True)
    form = form_of(c.get("/sign-in"))
    for typed in ("someone@beta-organisation", "someone@not-held-anywhere"):
        calls.clear()
        page = c.post("/sign-in", data={"form": form, "name": typed})
        pages[typed] = (page.status_code, page.text.replace(html.escape(typed), "TYPED"), list(calls))
    one, two = pages.values()
    assert one == two and one[0] == 200 and one[2] == ["attempt", "tenant_signing", "sso_lead", "tenant_signing"]
    assert 'action="/sign-in/local"' in one[1]
    calls.clear()
    lead = c.post("/sign-in", data={"form": form, "name": "anyone@alpha-organisation"})
    assert "account" not in calls and provider.issuer + "/authorize" in lead.text and provider.seen[-1]["path"] != (
        "/realm/authorize")
    seen = len(provider.seen)
    for typed in ("op-one@provider", "alpha-admin@provider"):   # decision 17: an operator never reaches the road
        page = c.post("/sign-in", data={"form": form, "name": typed})
        assert 'action="/sign-in/local"' in page.text and "oidc" not in page.text
        assert client(application, https=True).get("/sign-in/oidc/start?" + urllib.parse.urlencode(
            {"name": typed})).status_code == 403
    assert len(provider.seen) == seen   # no outbound call at Continue or at a start
    got["store"].close()


def test_starts_are_counted_by_source_and_by_the_name_typed_as_sign_ins_are(url, clock, provider, lifted,
                                                                             monkeypatch):
    got = installation(url, clock, provider)
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 3)   # decision 19
    for _n in range(3):
        started(got["app"], "counted@alpha-organisation")
    slowed = client(got["app"], https=True).get("/sign-in/oidc/start?name=counted%40alpha-organisation")
    assert slowed.status_code == 429 and notice(slowed) == words.sign_in_wait(2)
    got["store"].close()


# --- decisions 2, 3, 4, 8: the setting --------------------------------------------------------------------------------

def test_the_setting_is_fetched_confirmed_by_a_person_its_secret_sealed_and_asked_again_where_it_goes(
        url, clock, provider, lifted, tmp_path, caplog):
    caplog.set_level(logging.DEBUG)
    got = installation(url, clock, provider)
    s, tenant, admin, key, application = got["store"], got["tenant"], got["admin"], got["key"], got["app"]
    held = s.sso(tenant)
    assert held["enabled"] == 1 and held["secret"] != stand.SECRET and held["keys"] == provider.issuer + "/keys"
    assert application.console.sso_secret(tenant, held["secret"]) == stand.SECRET
    alarms = [f for f in s.findings(tenant) if f["kind"] == store.SSO_CHANGED]
    assert [a["detail"] for a in alarms] == [words.sso_alarm({"on": True, "issuer": None, "changed": [],
                                                              "roles": ([], [], [])}, provider.issuer)]
    page = admin.get("/settings")
    assert stand.SECRET not in page.text and escaped(words.SSO_NOT_MEASURED) in page.text
    (tmp_path / "other").mkdir()
    other_authority, _c, _k = stand.certificates(tmp_path / "other")
    two = provider.trust + other_authority   # a change of the trust: the secret again, or nothing changes
    found = act(admin, clock, "/settings", key, act="sso_discover", issuer=provider.issuer, trust=two)
    base = dict(act="sso_set", issuer=provider.issuer, trust=two, client_id=stand.CLIENT, enabled="on",
                name_claim="preferred_username",
                confirmed=CONFIRMED.search(found.text).group(1))
    refused = act(admin, clock, "/settings", key, **base)
    assert refused.status_code == 400 and notice(refused) == words.SSO_SECRET_AGAIN and s.sso(tenant) == held
    again = act(admin, clock, "/settings", key, **dict(base, secret="a-new-made-up-secret-1111"))
    assert notice(again) == words.SSO_CONFIRM_STALE   # a value carried is good once
    found = act(admin, clock, "/settings", key, act="sso_discover", issuer=provider.issuer, trust=two)
    base["confirmed"] = CONFIRMED.search(found.text).group(1)
    done = act(admin, clock, "/settings", key, **dict(base, secret="a-new-made-up-secret-1111"))
    assert notice(done) == words.SSO_SET_DONE and s.sso(tenant)["trust"] == two
    unconfirmed = act(admin, clock, "/settings", key, **dict(base, confirmed=None, issuer=provider.issuer + "/b"))
    assert notice(unconfirmed) == words.SSO_DISCOVER_FIRST
    lines = repr(s.record(tenant)) + logged(caplog) + repr([s.copy_rows(tenant, t) for t in store.ORDER])
    for secret in (stand.SECRET, "a-new-made-up-secret-1111"):
        assert not [secret[i:i + 8] for i in range(len(secret) - 7) if secret[i:i + 8] in lines]
    wrong = act(admin, clock, "/settings", key, act="sso_discover", issuer=provider.issuer + "/", trust=two)
    assert notice(wrong) == words.SSO_FOUND_ISSUER   # byte for byte: a trailing slash is another issuer
    got["store"].close()


def test_the_three_addresses_stand_on_the_page_and_on_the_page_that_asks_their_confirmation(
        url, clock, provider, lifted):
    """ADR-0029 Y-2: each address the console calls, as an address - the one the keys are fetched from decides
    whose tokens are believed, and the page asks that they be read before they are confirmed."""
    got = installation(url, clock, provider)
    s, tenant, admin, key = got["store"], got["tenant"], got["admin"], got["key"]

    def addresses(text, part):
        (facts,) = re.findall(r'<dl class="facts %s">(.*?)</dl>' % part, text, re.S)
        named = dict(re.findall(r"<dt>([^<]*)</dt><dd><code>([^<]*)</code></dd>", facts))
        return [html.unescape(named[escaped(word)]) for word in (
            words.SSO_AUTHORIZATION, words.SSO_TOKEN, words.SSO_KEYS)]
    held = s.sso(tenant)
    wanted = [held["authorization"], held["token"], held["keys"]]
    assert all(address.startswith(provider.issuer + "/") for address in wanted) and len(set(wanted)) == 3
    page = admin.get("/settings").text
    assert addresses(page, "sso-now") == wanted and "sso-found" not in page
    moved = [address + "/new" for address in wanted]   # AA-1: the provider names others now, each of the three
    provider.document.update(zip(("authorization_endpoint", "token_endpoint", "jwks_uri"), moved))
    asked = act(admin, clock, "/settings", key, act="sso_discover", issuer=provider.issuer,
                trust=provider.trust)
    assert asked.status_code == 200 and CONFIRMED.search(asked.text)
    assert addresses(asked.text, "sso-found") == moved and addresses(asked.text, "sso-now") == wanted
    for text in (page, asked.text):
        assert "built-in method" not in text and " object at 0x" not in text
    s.close()


def test_the_loopback_is_refused_for_discovery_without_the_tests_lift_and_without_the_key_or_an_origin(
        url, clock, provider):
    s = store.make(url)
    tenant = organisation(s, "Alpha organisation", "alpha-admin")
    for factor_key, origin, said in ((FACTOR_KEY, ORIGIN, None), (None, ORIGIN, words.SSO_NO_KEY),
                                     (FACTOR_KEY, None, words.SSO_NO_ORIGIN)):
        application = web.app(s, origin=origin, factor_key=factor_key)
        c = client(application, https=True)
        sign_in(c, "Alpha organisation", "alpha-admin")
        page = c.get("/settings")
        if said is not None:
            assert escaped(said) in page.text
            continue
        refused = act(c, clock, "/settings", None, act="sso_discover", issuer=provider.issuer, trust=provider.trust)
        assert notice(refused) == words.output_refused_address(output.REFUSED_ALWAYS[0][1])   # the loopback
        assert provider.seen == []
    assert s.sso(tenant) is None
    s.close()


# --- decision 11: break-glass ---------------------------------------------------------------------------------------

def test_break_glass_is_kept_its_sign_in_an_alarm_and_other_local_passwords_refused_while_on(url, clock, provider,
                                                                                            lifted):
    got = installation(url, clock, provider)
    s, tenant, application, admin, key = got["store"], got["tenant"], got["app"], got["admin"], got["key"]
    add_account(s, tenant, "plain-admin", "administrator")
    other = client(application, https=True)
    lead = other.post("/sign-in", data={"form": form_of(other.get("/sign-in")), "name": "plain-admin@alpha-organisation"})
    assert 'http-equiv="refresh"' in lead.text   # Continue leads to the provider; the password page stands apart
    refused = local(other, "plain-admin@alpha-organisation", PASSWORD)
    wrong = local(other, "plain-admin@alpha-organisation", "not the password at all")
    assert refused.status_code == wrong.status_code == 403 and notice(refused) == notice(wrong) == (
        words.SIGN_IN_REFUSED)
    assert s.account(tenant, "plain-admin")["digest"]   # kept, not cleared
    glass = client(application, https=True)
    assert local(glass, "alpha-admin@alpha-organisation", PASSWORD).headers["location"] == "/sign-in/code"
    (alarm,) = [f for f in s.findings(tenant) if f["kind"] == store.SSO_LOCAL]
    assert alarm["alarm"] == 1 and alarm["detail"] == words.sso_local_alarm("alpha-admin")
    assert words.sso_local_alarm("alpha-admin") in [r["what"] for r in s.record(tenant)]   # and its record line
    assert give_code(glass, code_now(key)).headers["location"] == "/overview"
    clock.t += web.STEP
    unmark = act(admin, clock, "/accounts", key, act="way", name="alpha-admin")
    assert notice(unmark) == words.BREAK_GLASS_REFUSED and s.account_way(tenant, "alpha-admin")["way"] == "break-glass"
    off = act(admin, clock, "/second-factor", key, act="off")
    assert notice(off) == words.BREAK_GLASS_REFUSED and s.account(tenant, "alpha-admin")["factor_key"]
    got["store"].close()


# --- decisions 12, 13: accounts and roles ---------------------------------------------------------------------------

def test_roles_follow_the_claim_by_the_table_at_the_next_sign_in_and_no_match_gives_no_entry(refusals, url, clock, provider,
                                                                                             lifted):
    got = installation(url, clock, provider, roles="administrator raqib-admins\nanalyst raqib-analysts",
                       group_claim="groups")
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant, role="auditor")
    c, done = signed(application, provider, groups=["other", "raqib-analysts"])
    assert done.status_code == 200 and s.account(tenant, "person")["role"] == "analyst"
    assert words.record_role_changed("person", "auditor", "analyst") in [r["what"] for r in s.record(tenant)]
    c2, query = started(application)   # the stand-in now holds the person in another row: nothing before its return
    answer = provider.give(query, preferred_username="person@sign-in.example", groups=["raqib-admins"])
    assert c.get("/fleet").status_code == 200 and s.account(tenant, "person")["role"] == "analyst"
    back(c2, answer)
    assert s.account(tenant, "person")["role"] == "administrator"   # and at its return, the role written
    assert c2.get("/fleet").headers["location"] == "/second-factor"   # decision 16: an administrator, always
    for claims in (dict(groups=["nothing-matched"]), dict(groups=None, _claim_names={"groups": "src1"})):
        c3, refused = signed(application, provider, **claims)
        assert refused.status_code == 403 and notice(refused) == words.SSO_NO_ROLE
        assert c3.get("/fleet").headers["location"] == "/sign-in"
    assert c.get("/fleet").headers["location"] == "/sign-in"   # its sessions ended
    got["store"].close()


def test_a_name_bound_to_another_subject_is_refused_and_an_alarm_and_a_name_not_held_gives_no_entry(
        refusals, url, clock, provider, lifted):
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant)
    assert signed(application, provider)[1].status_code == 200
    c, refused = signed(application, provider, sub="a-reassigned-subject")
    assert refused.status_code == 403 and c.get("/fleet").headers["location"] == "/sign-in"
    (alarm,) = [f for f in s.findings(tenant) if f["kind"] == store.SSO_REFUSED]
    assert alarm["alarm"] == 1 and alarm["detail"] == words.sso_bound_elsewhere("person")
    _c, nobody = signed(application, provider, sub="another", preferred_username="not-held@sign-in.example")
    assert notice(nobody) == words.SSO_NO_ACCOUNT
    got["store"].close()


# --- decisions 15, 16: guarded acts by a fresh sign-in, and the console's own code -----------------------------------

def fresh(c, p, page, **claims):
    went = c.get("/sign-in/oidc/start?fresh=" + page)
    assert went.status_code == 303
    query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(went.headers["location"]).query))
    assert query["prompt"] == "login" and query["max_age"] == "0"
    claims.setdefault("auth_time", int(web.seconds(web.now())))
    return back(c, p.give(query, **{k: v for k, v in claims.items() if v is not None}))


def test_a_person_by_the_provider_does_a_guarded_act_only_by_a_fresh_sign_in_spent_once_for_its_act(
        refusals, url, clock, provider, lifted):
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    person(s, tenant, role="administrator")
    c, _done = signed(application, provider)
    assert c.get("/fleet").headers["location"] == "/second-factor"
    page = c.get("/second-factor")
    assert "/sign-in/oidc/start?fresh=second-factor.begin" in page.text
    refused = c.post("/second-factor", data={"form": form_of(page), "act": "begin"})
    assert notice(refused) == words.SSO_FRESH_NEEDED
    for claims in (dict(auth_time=None), dict(auth_time=int(web.seconds(web.now())) - 3600)):
        assert notice(fresh(c, provider, "second-factor.begin", **claims)) == words.SSO_FRESH_OLD
    marked = fresh(c, provider, "second-factor.begin")
    assert notice(marked) == words.SSO_FRESH_DONE and NEXT.search(marked.text).group(1) == "/second-factor"
    begun = c.post("/second-factor", data={"form": form_of(page), "act": "begin"})
    key = re.search(r"secret=([A-Z2-7]+)", begun.text).group(1)
    clock.t += web.STEP
    c.post("/second-factor", data={"form": form_of(page), "act": "confirm", "code": code_now(key)})
    assert s.account(tenant, "person")["factor_key"]
    again = c.post("/second-factor", data={"form": form_of(page), "act": "off", "code": code_now(key)})
    assert notice(again) == words.SSO_FRESH_NEEDED and s.account(tenant, "person")["factor_key"]   # spent once
    clock.t += web.STEP
    fresh(c, provider, "second-factor.begin")
    other = c.post("/accounts", data={"form": form_of(page), "act": "provider", "name": "x", "provider_name": "x",
                                      "role": "auditor", "code": code_now(key)})
    assert notice(other) == words.SSO_FRESH_NEEDED   # only for its act
    clock.t += web.STEP
    fresh(c, provider, "accounts.provider")
    wrong = c.post("/accounts", data={"form": form_of(page), "act": "provider", "name": "y", "provider_name": "y",
                                      "role": "auditor", "code": "000000"})
    assert notice(wrong) == words.OWN_PASSWORD_WRONG   # decision 16: the console's own code beside it
    clock.t += web.STEP
    fresh(c, provider, "accounts.provider")
    done = c.post("/accounts", data={"form": form_of(page), "act": "provider", "name": "y", "provider_name": "y",
                                     "role": "auditor", "code": code_now(key)})
    assert notice(done) == words.ACCOUNT_PROVIDER_ADDED
    signed_again, answer = signed(application, provider)   # its sign-ins now ask the console's own code
    assert NEXT.search(answer.text).group(1) == "/sign-in/code"
    got["store"].close()


def test_a_key_for_many_machines_is_made_by_a_fresh_sign_in_of_its_own_act_alone_spent_once(
        refusals, url, clock, provider, lifted, tmp_path):
    """ADR-0030 B-5: held by what the console answers, and not by the list of the acts alone."""
    got = installation(url, clock, provider)
    s, tenant = got["store"], got["tenant"]
    person(s, tenant, role="administrator")
    c, _done = signed(got["app"], provider)
    page = c.get("/second-factor")
    fresh(c, provider, "second-factor.begin")
    key = re.search(r"secret=([A-Z2-7]+)", c.post("/second-factor", data={
        "form": form_of(page), "act": "begin"}).text).group(1)
    clock.t += web.STEP
    c.post("/second-factor", data={"form": form_of(page), "act": "confirm", "code": code_now(key)})
    # the same installation served with a certificate of its own and the endpoint's bundle: a script can be made here
    here = TestClient(console_of(s, tmp_path, factor_key=FACTOR_KEY), base_url=CONSOLE, follow_redirects=False)
    here.cookies = c.cookies

    def asked(act="machines"):
        clock.t += web.STEP   # a code is taken once
        held = here.get("/enrolment")
        assert "/sign-in/oidc/start?fresh=enrolment.machines" in held.text   # the page leads to it, by its name
        return here.post("/enrolment", data={
            "form": form_of(held), "act": act, "system": "linux", "address": "console.example", "machines": "12",
            "days": "7", "code": code_now(key)})
    answers = [asked()]   # no fresh sign-in; then those of the page's two other acts
    for other in ("enrolment.machine", "enrolment.make"):
        assert notice(fresh(c, provider, other)) == words.SSO_FRESH_DONE
        answers.append(asked())
    assert [(a.status_code, words.SSO_FRESH_NEEDED in html.unescape(a.text)) for a in answers] == [(403, True)] * 3
    assert s.tokens(tenant) == []
    fresh(c, provider, "enrolment.machines")
    done = asked()
    assert done.status_code == 200 and words.many_made(12, 7) in html.unescape(done.text)
    assert [t["uses"] for t in s.tokens(tenant)] == [12]
    assert asked().status_code == 403 and len(s.tokens(tenant)) == 1   # spent, once
    clock.t += 5 * 60   # the two others, which were not spent, are good no more
    fresh(c, provider, "enrolment.machines")
    assert asked(act="machine").status_code == 403 and len(s.tokens(tenant)) == 1   # and good for no other act
    s.close()


# --- decision 19: one tenant; decision 4: the daily fetch -----------------------------------------------------------

def test_two_organisations_b_holds_nothing_of_a_and_a_s_silent_provider_delays_nothing_of_b(refusals, url, clock, tmp_path,
                                                                                            lifted, monkeypatch,
                                                                                            caplog):
    caplog.set_level(logging.DEBUG)
    monkeypatch.setattr(sso, "CALL_SECONDS", 600)   # ADR-0023 T-1: the calls' bound, and every wait for a place among
    calls = fx.own_waits(monkeypatch, fx.OwnClock(), sso, output)   # them, are time of the test's own clock
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    pa, pb = stand.Provider(tmp_path / "a"), stand.Provider(tmp_path / "b")
    try:
        for p in (pa, pb):
            p.now = lambda: web.seconds(web.now())
        got = installation(url, clock, pa)
        s, application = got["store"], got["app"]
        beta = organisation(s, "Beta organisation", "beta-admin")
        b_admin = client(application, https=True)
        sign_in(b_admin, "Beta organisation", "beta-admin")
        b_key, _ = turn_on(b_admin, clock)
        act(b_admin, clock, "/accounts", b_key, act="way", name="beta-admin", glass="on")
        sso_on(b_admin, clock, b_key, pb)
        person(s, got["tenant"])
        person(s, beta, provider_name="person@sign-in.example")
        pa.release = fx.Gate(times=3)
        pa.silent.add("/realm/token")
        a_road, a_query = started(application, "person@alpha-organisation")
        done = []

        def beside():   # B's whole sign-in while A's call is held: it took no time of that clock
            if pa.count("/realm/token") == 1 and not done:
                done.append(signed(application, pb, "person@beta-organisation")[1])
                assert calls.at == 0, calls.at
            return done
        kind, a_got = fx.at_its_bound(calls, 600, lambda: back(a_road, pa.give(a_query)), beside,
                                      "A's call to its silent provider")
        assert kind == "answer" and a_got.status_code == 403   # A's own, at its bound, its provider silent still
        (done,) = done
        assert done.status_code == 200
        b_pages = done.text + b_admin.get("/settings").text + b_admin.get("/record").text + b_admin.get(
            "/findings").text
        a_marks = [pa.issuer, "127.0.0.1:%d" % pa.port, "Alpha organisation"]
        assert [m for m in a_marks if m in b_pages] == []
        assert [m for m in a_marks if m in repr(s.record(beta)) + repr(s.findings(beta))] == []
        assert "127.0.0.1:%d" % pa.port not in logged(caplog) and "127.0.0.1:%d" % pb.port not in logged(caplog)
        got["store"].close()
    finally:
        pa.close()
        pb.close()


def test_the_timer_fetches_the_addresses_once_a_day_and_a_changed_one_is_not_taken_but_said(url, clock, provider,
                                                                                            lifted):
    got = installation(url, clock, provider)
    s, tenant, console = got["store"], got["tenant"], got["app"].console
    seen = provider.count("/realm/.well-known/openid-configuration")
    clock.t += console.DAY + 1
    provider.document["jwks_uri"] = provider.issuer + "/keys-moved"
    thread = console.sso_tick(tenant, web.now())
    thread.join(fx.HUNG)
    assert provider.count("/realm/.well-known/openid-configuration") == seen + 1
    held = s.sso(tenant)
    assert held["keys"] == provider.issuer + "/keys" and "keys-moved" in held["differs"]
    (alarm,) = [f for f in s.findings(tenant) if f["kind"] == store.SSO_CHANGED and "keys-moved" in f["detail"]]
    assert alarm["alarm"] == 1
    assert console.sso_tick(tenant, web.now()) is False   # once a day
    got["store"].close()


def test_in_a_provider_s_installation_a_private_address_is_taken_only_by_its_operator_s_allowance(url, clock,
                                                                                                capsys):
    from test_server_provider import provider_installation
    got = provider_installation(url, clock, capsys)
    s, op, key, application = got["store"], got["op"], got["key"], got["app"]
    alpha = s.tenant_named("Alpha organisation")
    private = "https://{}:8443/realm".format(".".join(["10", "20", "30", "40"]))   # built from parts (A-4)
    assert application.console.sso_private_ok(alpha) is False
    with pytest.raises(sso.SettingRefused) as refused:
        sso.issuer_judged(private, application.console.sso_private_ok(alpha))
    assert refused.value.args[0] == words.output_refused_address(words.OUTPUT_PRIVATE_NOT_ALLOWED)
    done = act(op, clock, "/provider", key, act="sso_private", tenant=alpha, allowed="on")
    assert notice(done) == words.SSO_PRIVATE_SET and application.console.sso_private_ok(alpha) is True
    assert s.record(alpha, newest=True, limit=1)[0]["what"] == words.record_sso_private(True, "op-one")
    assert sso.issuer_judged(private, application.console.sso_private_ok(alpha)) == private   # judged; never called
    s.close()
