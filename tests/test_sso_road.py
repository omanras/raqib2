"""ADR-0022 decisions 4, 7 and 8: the outbound road - discovery, the keys and the token endpoint, each one bounded call
over TLS (GET or POST), judged at each call, no redirect followed - against the tests' stand-in provider on the
loopback, its certificate made for the test and trusted through the setting's own trust. The loopback's refusal is
lifted here for the stand-in alone (as tests/test_output.py does), and a test holds that it is refused otherwise.
No real provider is measured."""

import ipaddress
import socket
import time

import pytest
import server_fixtures as fx
import sso_stand as stand
from raqib2.server import output, sso, words

HUNG = 120   # ADR-0023 S-1: seconds after which a wait for an event that never came fails its test, and nothing else

T = "a" * 32
PRIVATE_V4 = str(ipaddress.IPv4Address((10 << 24) | (20 << 16) | (30 << 8) | 40))   # by its number (A-4)


@pytest.fixture
def lifted(monkeypatch):
    """The tests' own loopback taken for the stand-in alone."""
    monkeypatch.setattr(output, "REFUSED_ALWAYS", output.REFUSED_ALWAYS[1:])
    monkeypatch.setattr(output, "own_address", lambda address: False)


@pytest.fixture
def provider(tmp_path):
    p = stand.Provider(tmp_path)
    yield p
    p.close()


def trust(p):
    return output.trust_judged(p.trust)


def test_discovery_is_fetched_once_judged_and_what_is_kept_is_the_addresses_found(provider, lifted):
    road = sso.Road()
    found = road.discover(T, provider.issuer, trust(provider), False)
    assert found == {"issuer": provider.issuer, "authorization": provider.issuer + "/authorize",
                     "token": provider.issuer + "/token", "keys": provider.issuer + "/keys", "auth": "client_secret_basic",
                     "iss_sent": True}
    assert provider.count("/realm/.well-known/openid-configuration") == 1
    assert sso.discovery_of(provider.issuer + "/") == sso.discovery_of(provider.issuer)
    for change, said in ((dict(issuer=provider.issuer + "/"), words.SSO_FOUND_ISSUER),
                         (dict(id_token_signing_alg_values_supported=["RS512", "HS256"]), words.SSO_FOUND_ALGORITHMS),
                         (dict(code_challenge_methods_supported=["plain"]), words.SSO_FOUND_PKCE),
                         (dict(token_endpoint_auth_methods_supported=["private_key_jwt"]), words.SSO_FOUND_AUTH),
                         (dict(token_endpoint="http://127.0.0.1:1/token"), words.sso_found_wrong("token_endpoint")),
                         (dict(jwks_uri=None), words.sso_found_missing("jwks_uri")),
                         (dict(authorization_endpoint="https://" + "user@sign-in.example/a"),
                          words.sso_found_wrong("authorization_endpoint"))):
        document = dict(provider.document, **change)
        with pytest.raises(sso.SettingRefused) as got:
            sso.found_of({k: v for k, v in document.items() if v is not None}, provider.issuer, False)
        assert got.value.args[0] == said, change
    only_post = dict(provider.document, token_endpoint_auth_methods_supported=["client_secret_post"])
    assert sso.found_of(only_post, provider.issuer, False)["auth"] == "client_secret_post"
    unsaid = {k: v for k, v in provider.document.items() if k != "authorization_response_iss_parameter_supported"}
    assert sso.found_of(unsaid, provider.issuer, False)["iss_sent"] is False


def test_the_loopback_link_local_and_the_server_s_own_are_refused_and_a_private_one_without_its_allowance(provider):
    road = sso.Road()
    with pytest.raises(sso.CallFailed) as got:   # nothing lifted: the stand-in's own loopback is refused
        road.discover(T, provider.issuer, trust(provider), True)
    assert got.value.kind == "address refused" and provider.seen == []
    link_v4 = str(ipaddress.IPv4Address((169 << 24) | (254 << 16) | (1 << 8) | 1))   # link-local, by its number
    link_v6 = str(ipaddress.IPv6Address((0xFE80 << 112) | 1))
    for text in ("https://{}/x".format(link_v4), "https://[{}]/x".format(link_v6), "https://0.0.0.0/x",
                 "https://127.0.0.1/x"):
        with pytest.raises(sso.SettingRefused):
            sso.address_judged(text, True, "wrong")
    private = "https://{}:8443/realm".format(PRIVATE_V4)
    with pytest.raises(sso.SettingRefused):
        sso.issuer_judged(private, False)
    assert sso.issuer_judged(private, True) == private
    own = sso.Road(resolver=lambda host, port, seconds: ["192.0.2.7"])
    original = output.own_address
    try:
        output.own_address = lambda address: address == "192.0.2.7"   # the server's own answers for it
        with pytest.raises(sso.CallFailed) as got:
            own.call(T, "https://sign-in.example/x", 100, None, True)
        assert got.value.kind == "address refused" and words.OUTPUT_OWN_ADDRESS in got.value.said
    finally:
        output.own_address = original
    named = sso.Road(resolver=lambda host, port, seconds: [PRIVATE_V4], transport=lambda *a, **k: pytest.fail("called"))
    with pytest.raises(sso.CallFailed) as got:   # a name that answers with a private address, no allowance
        named.call(T, "https://sign-in.example/x", 100, None, False)
    assert got.value.kind == "address refused"


def test_the_address_s_form_is_https_alone_plain_and_bounded():
    good = {"https://sign-in.example/realm": ("sign-in.example", 443, "/realm"),
            "https://sign-in.example:8443/a/b?p=1&q=two": ("sign-in.example", 8443, "/a/b?p=1&q=two"),
            "https://[2001:db8::1]/t": ("[2001:db8::1]", 443, "/t"), "https://sign-in.example": ("sign-in.example",
                                                                                                443, "/")}
    for text, parts in good.items():
        assert sso.address_parts(text) == parts, text
    for text in ("http://sign-in.example/", "https://" + "user@sign-in.example/", "https://sign-in.example/#f",
                 "https://sign-in.example/a b", "https://sign-in.example:0/", "https://sign-in.example:70000/",
                 "https://-bad.example/", "https://sign-in.example/" + "a" * 1000, "https://sign-in.example/\u00e9",
                 "HTTPS://sign-in.example/", "https://sign-in.example\\x/", "https://[2001:db8::zz]/", None):
        assert sso.address_parts(text) is None, text
    with pytest.raises(sso.SettingRefused):
        sso.issuer_judged("https://sign-in.example/realm?x=1", True)


def test_a_redirect_is_not_followed_an_answer_past_its_bound_is_refused_and_errors_are_of_the_fixed_list(
        provider, lifted):
    road = sso.Road()
    found = provider.issuer + "/.well-known/openid-configuration"
    provider.answers["/realm/.well-known/openid-configuration"] = (302, b"{}", {"Location": provider.issuer + "/keys"})
    with pytest.raises(sso.CallFailed) as got:
        road.discover(T, provider.issuer, trust(provider), False)
    assert (got.value.kind, got.value.status) == ("refused by status", 302)
    assert [s["path"] for s in provider.seen] == ["/realm/.well-known/openid-configuration"]   # nothing at /keys
    provider.answers["/realm/.well-known/openid-configuration"] = (200, b"x" * (sso.DISCOVERY_MOST + 1), {})
    with pytest.raises(sso.CallFailed) as got:
        road.call(T, found, sso.DISCOVERY_MOST, trust(provider), False)
    assert got.value.kind == "too large"
    provider.answers["/realm/.well-known/openid-configuration"] = (200, b"not json", {})
    with pytest.raises(sso.CallFailed) as got:
        road.call(T, found, sso.DISCOVERY_MOST, trust(provider), False)
    assert got.value.kind == "not JSON"
    with pytest.raises(sso.CallFailed) as got:   # the system's store does not hold the test's authority
        road.call(T, found, sso.DISCOVERY_MOST, None, False)
    assert got.value.kind == "TLS not trusted"
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    listener.close()
    with pytest.raises(sso.CallFailed) as got:
        road.call(T, "https://127.0.0.1:%d/x" % port, 100, trust(provider), False)
    assert got.value.kind == "no connection"
    assert set(sso.CALL_ERRORS) == set(words.SSO_CALL_SAID)
    assert "x" * 20 not in got.value.words() and "refused by status (302)" in sso.CallFailed(
        "refused by status", 302).words()


def test_a_silent_stand_in_ends_at_the_deadline_and_holds_no_other_organisation_s_call(provider, lifted, monkeypatch):
    """ADR-0023 T-1: the deadline is of the test's own clock, ten minutes of it: a second before it the call is held
    still; at it, it ends. Meanwhile another organisation's call is answered, and took no time of that clock."""
    monkeypatch.setattr(sso, "CALL_SECONDS", 600)
    clock = fx.own_waits(monkeypatch, fx.OwnClock(), sso, output)
    monkeypatch.setattr(provider.release, "wait", lambda _seconds, wait=provider.release.wait: wait(3 * HUNG))
    provider.silent.add("/realm/keys")   # S-1: silent until it is let go, at the test's end: the call's bound ends it
    road, beside = sso.Road(), []

    def reached():
        if provider.count("/realm/keys") and not beside:
            beside.append(road.discover("b" * 32, provider.issuer, trust(provider), False)["issuer"])
            assert clock.at == 0
        return beside
    kind, got = fx.at_its_bound(clock, 600, lambda: road.keys_for(T, provider.issuer + "/keys", trust(provider), False),
                                reached, "the call at the silent provider")
    assert kind == "raised" and isinstance(got, sso.CallFailed) and got.kind == "timed out", got
    assert beside == [provider.issuer]


def test_two_calls_at_once_per_organisation_eight_in_the_installation_and_the_rest_refused_in_fixed_words(
        monkeypatch):
    import threading
    gate = threading.Event()
    entered = []

    def held(*args, **kwargs):
        entered.append(1)
        assert gate.wait(HUNG)
        return 200, b"{}"

    road = sso.Road(transport=held, resolver=lambda host, port, seconds: ["192.0.2.9"])
    monkeypatch.setattr(sso, "WAIT_TURN", 0.2)
    runs = [threading.Thread(target=road.call, args=(T, "https://sign-in.example/x", 10, None, False))
            for _ in range(2)]
    for t in runs:
        t.start()
    while len(entered) < 2:
        time.sleep(0.01)
    with pytest.raises(sso.CallFailed) as got:
        road.call(T, "https://sign-in.example/x", 10, None, False)
    assert got.value.kind == "busy"
    others = [threading.Thread(target=road.call, args=("%032x" % n, "https://sign-in.example/x", 10, None, False))
              for n in range(1, 7)]
    for t in others:
        t.start()
    while len(entered) < 8:
        time.sleep(0.01)
    with pytest.raises(sso.CallFailed) as got:   # the installation's eight are taken: refused after its wait
        road.call("f" * 32, "https://sign-in.example/x", 10, None, False)
    assert got.value.kind == "busy"
    gate.set()
    for t in runs + others:
        t.join(HUNG)


def test_the_keys_are_kept_an_hour_and_two_hundred_unknown_key_ids_make_at_most_one_call(provider, lifted):
    clock = [1000.0]
    road = sso.Road(clock=lambda: clock[0])
    address = provider.issuer + "/keys"
    first = road.keys_for(T, address, trust(provider), False)
    assert set(first) == {"rsa-one", "ec-one"} and provider.count("/realm/keys") == 1
    for n in range(200):   # a stream of tokens with key ids not known: within five minutes, none fetches again
        clock[0] += 0.3
        road.keys_for(T, address, trust(provider), False, kid="unknown-%d" % n)
    assert provider.count("/realm/keys") == 1
    clock[0] += sso.KEYS_AGAIN   # past five minutes: one call more
    road.keys_for(T, address, trust(provider), False, kid="unknown-x")
    road.keys_for(T, address, trust(provider), False, kid="unknown-y")
    assert provider.count("/realm/keys") == 2
    clock[0] += sso.KEYS_KEPT   # past the hour: fetched again
    road.keys_for(T, address, trust(provider), False)
    assert provider.count("/realm/keys") == 3
    provider.keys_document = {"keys": [stand.jwk_of(stand.rsa_key(), "turned-over")]}   # keys turned over
    clock[0] += sso.KEYS_AGAIN + 1
    assert set(road.keys_for(T, address, trust(provider), False, kid="turned-over")) == {"turned-over"}
    road.forget(T)
    assert T not in road.keys


def test_a_header_naming_where_to_fetch_makes_no_call(provider, lifted):
    road = sso.Road()
    for name in ("jku", "x5u"):
        token = stand.signed(provider.rsa, {"alg": "RS256", "kid": "rsa-one", name: provider.issuer + "/keys"},
                             stand.claims_of(provider.issuer, "n", time.time()))
        with pytest.raises(sso.Refused):
            sso.header_of(token)
    assert provider.seen == [] and road.keys == {}


def test_the_token_endpoint_is_posted_the_code_the_verifier_and_the_secret_and_its_answer_bounded(provider, lifted):
    road = sso.Road()
    found = road.discover(T, provider.issuer, trust(provider), False)
    setting = dict(found, client_id=stand.CLIENT, trust=trust(provider))
    verifier = sso.random_value()
    got = provider.give({"nonce": "n-1", "code_challenge": sso.challenge_of(verifier), "state": "s",
                         "redirect_uri": "https://console.example/sign-in/oidc/back"})
    token = road.token(T, setting, stand.SECRET, got["code"], verifier, "https://console.example/sign-in/oidc/back",
                       False)
    assert sso.header_of(token)[0]["kid"] == "rsa-one"
    posted = [s for s in provider.seen if s["path"] == "/realm/token"][0]
    assert posted["method"] == "POST" and posted["authorization"].startswith("Basic ")
    assert stand.SECRET.encode() not in posted["body"]
    with pytest.raises(sso.CallFailed) as again:   # a code is taken once
        road.token(T, setting, stand.SECRET, got["code"], verifier, "https://console.example/sign-in/oidc/back",
                   False)
    assert (again.value.kind, again.value.status) == ("refused by status", 400)
    provider.answers["/realm/token"] = (200, b'{"id_token": "' + b"x" * sso.TOKEN_ANSWER_MOST + b'"}', {})
    with pytest.raises(sso.CallFailed) as big:
        road.token(T, setting, stand.SECRET, "c", verifier, "https://console.example/sign-in/oidc/back", False)
    assert big.value.kind == "too large"


def test_the_role_table_the_claims_and_the_scopes_are_judged():
    rows = sso.roles_judged("administrator Raqib Admins\r\nanalyst  analysts \n\nauditor 0000-group-id\n")
    assert rows == [("Raqib Admins", "administrator"), ("analysts", "analyst"), ("0000-group-id", "auditor")]
    assert sso.roles_text(rows).split("\n")[0] == "administrator Raqib Admins"
    for wrong in ("owner x", "administrator", "administrator a\nanalyst a", "\n".join(
            "auditor v%d" % n for n in range(sso.ROLE_ROWS_MOST + 1)), "auditor a\x07b"):
        with pytest.raises(sso.SettingRefused):
            sso.roles_judged(wrong)
    assert sso.role_matched(["analysts", "Raqib Admins"], rows) == "administrator"
    assert sso.role_matched(["raqib admins"], rows) is None   # compared exactly
    claims = {"groups": ["analysts", 7], "realm_access": {"roles": "Raqib Admins"}, "_claim_names": {"moved": "src1"}}
    assert sso.values_of(claims, "groups") == ["analysts"] and sso.values_of(claims, "realm_access.roles") == [
        "Raqib Admins"]
    assert sso.values_of(claims, "moved") == sso.MOVED and sso.values_of(claims, "absent.x") == []
    assert sso.values_of({"g": ["v"] * 600}, "g") == ["v"] * sso.GROUP_VALUES_MOST
    assert sso.claim_judged("", "preferred_username") == "preferred_username"
    for wrong in ("a.b.c.d", "https://claims.example/groups", "a..b", "x y"):
        with pytest.raises(sso.SettingRefused):
            sso.claim_judged(wrong)
    assert sso.scopes_judged(["email", "other"], "") == "openid email"
    assert sso.scopes_judged(["profile", "email"], "groups") == "openid profile email groups"
    for wrong in ("offline_access", "openid", "two words", "a/b"):
        with pytest.raises(sso.SettingRefused):
            sso.scopes_judged([], wrong)
    assert sso.name_of({"preferred_username": "person@sign-in.example"}, "preferred_username") == (
        "person@sign-in.example")
    assert sso.name_of({"preferred_username": "a\nb"}, "preferred_username") is None
    for wrong in ("short", "with space in it", "x" * 257, "\u00e9" * 10):
        with pytest.raises(sso.SettingRefused) as got:
            sso.secret_judged(wrong)
        assert wrong not in got.value.args[0]
