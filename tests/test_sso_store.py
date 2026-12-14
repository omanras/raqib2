"""ADR-0022 decisions 3, 6, 11, 12, 15, 19, 20 and 21, in the store: the thirteenth form moved to by the move alone and
the same as one made fresh; the secret asked again; break-glass held in one write; the accounts' ways and bindings;
starts bounded, swept and taken once; fresh marks spent once and only for their act; the copy carries single sign-on
off and no start. On SQLite and on each database the tests are given."""

import pytest
import server_fixtures as fx
from raqib2.server import copy, store, words

ISSUER = "https://sign-in.example/realm"
FOUND = {"authorization": ISSUER + "/authorize", "token": ISSUER + "/token", "keys": ISSUER + "/keys",
         "iss_sent": True, "auth": "client_secret_basic"}


def setting(**given):
    out = {"issuer": ISSUER, "client_id": "console", "secret": fx.SEALED_KEY, "trust": None,
           "name_claim": "preferred_username", "group_claim": None, "scopes": "openid", "enabled": False,
           "roles": [], "found": dict(FOUND)}
    out.update(given)
    return out


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def organisation(s, name="Alpha organisation"):
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, name, fx.at(0))
    return tenant


def admin(s, tenant, name, factor=True, role="administrator"):
    s.account_add(tenant, name, role, fx.KDF, fx.SALT, fx.SECRET, fx.at(1), ("maker", "made " + name))
    if factor:
        s.factor_begin(tenant, name, fx.SEALED_KEY, fx.at(1))
        s.factor_confirm(tenant, name, 1, [store.digest_of("spare%d" % n) for n in range(store.SPARE_CODES)],
                         fx.at(2), (name, "factor on"))


def alarms(s, tenant):
    return [f for f in s.findings(tenant) if f["kind"] == store.SSO_CHANGED]


def schema(url_):
    engine = store._engine(url_)
    try:
        seen = store.inspect(engine)
        typed = url_.startswith("sqlite")   # A-15: by columns on every database; a type's name by its own product
        return {t: (sorted((c["name"], str(c["type"]) if typed else type(c["type"]).__name__, c["nullable"])
                           for c in seen.get_columns(t)),
                    seen.get_pk_constraint(t)["constrained_columns"],
                    sorted((i["name"], tuple(i["column_names"])) for i in seen.get_indexes(t)))
                for t in seen.get_table_names()}
    finally:
        engine.dispose()


def test_the_thirteenth_form_is_reached_by_the_move_alone_and_is_the_same_as_one_made_fresh(url, tmp_path):
    with store.open(url) as s:
        filled = fx.fill(s, tmp_path)
        before = fx.everything(s, filled["tenant"])
    fresh_url = fx.sqlite_url(tmp_path, "fresh.db")
    store.make(fresh_url).close()
    fresh_here = schema(url) if not url.startswith("sqlite") else None   # made fresh at thirteen on this product
    fx.older(url, 12)
    with store.open(url) as s:   # ADR-0023: the customer whose store is older is not served
        assert set(s.not_served().values()) == {"older"}
    assert fx.form_of(url) == 12
    said = fx.moved(url)
    assert said == [(12, 13, None)] and fx.form_of(url) == store.VERSION == 13
    assert "single sign-on" in store.STEP_SAID[12] and "ADR-0022" in store.STEP_SAID[12]
    assert schema(url) == (schema(fresh_url) if url.startswith("sqlite") else fresh_here)
    with store.open(url) as s:
        after = fx.everything(s, filled["tenant"])
        assert {k: v for k, v in after.items() if k not in ("counts", "rows")} == {
            k: v for k, v in before.items() if k not in ("counts", "rows")}
        assert s.sso(filled["tenant"]) is None and s.account_way(filled["tenant"], filled["who"])["way"] == "local"


def test_set_first_with_its_secret_and_a_change_of_where_the_secret_goes_asks_it_again(url):
    with store.open(url) as s:
        t = organisation(s)
        with pytest.raises(store.StoreError):
            s.sso_set(t, setting(secret=None), fx.at(3), ("admin", "set"))
        with pytest.raises(store.StoreError):
            s.sso_set(t, setting(found=None), fx.at(3), ("admin", "set"))
        held = s.sso_set(t, setting(roles=[("a group", "analyst")]), fx.at(3), ("admin", "set one"))
        assert held["secret"] == fx.SEALED_KEY and held["roles"] == [("a group", "analyst")] and held["enabled"] == 0
        record = len(s.record(t))
        for change in (dict(issuer=ISSUER + "/other"), dict(found=dict(FOUND, token=ISSUER + "/t2")),
                       dict(found=dict(FOUND, keys=ISSUER + "/k2")), dict(trust=fx_trust())):
            with pytest.raises(store.SecretNeeded):
                s.sso_set(t, setting(secret=None, **change), fx.at(4), ("admin", "changed"))
        assert s.sso(t) == held and len(s.record(t)) == record   # nothing changed, nothing written
        same = s.sso_set(t, setting(secret=None, client_id="console-2", group_claim="groups", roles=None),
                         fx.at(5), ("admin", "claims"))
        assert same["secret"] == fx.SEALED_KEY and same["client_id"] == "console-2" and same["roles"] == [
            ("a group", "analyst")]
        moved = s.sso_set(t, setting(secret=fx.SEALED_OTHER, issuer=ISSUER + "/other"), fx.at(6), ("admin", "moved"))
        assert moved["secret"] == fx.SEALED_OTHER and moved["secret_at"] == fx.at(6)


def fx_trust():
    return store.TRUST_BEGIN + "\nAAAA\n-----END CERTIFICATE-----\n"


def test_on_only_with_a_break_glass_administrator_and_no_act_leaves_none_while_on(url):
    with store.open(url) as s:
        t = organisation(s)
        s.sso_set(t, setting(), fx.at(3), ("admin", "set"))
        with pytest.raises(store.BreakGlass):
            s.sso_set(t, setting(enabled=True), fx.at(4), ("admin", "on"))
        assert s.sso(t)["enabled"] == 0 and alarms(s, t) == []
        admin(s, t, "keeper", factor=False)
        with pytest.raises(store.StoreError):   # a break-glass account has a confirmed second factor
            s.account_way_set(t, "keeper", "break-glass", fx.at(4), ("admin", "mark"))
        admin(s, t, "glass")
        admin(s, t, "plain-analyst", role="analyst")
        with pytest.raises(store.StoreError):   # and is an administrator
            s.account_way_set(t, "plain-analyst", "break-glass", fx.at(4), ("admin", "mark"))
        assert s.account_way_set(t, "glass", "break-glass", fx.at(4), ("admin", "mark")) is True
        said = (lambda ch: "on" if ch["on"] else "issuer was %s" % ch["issuer"] if ch["issuer"] else "changed %s %s" % (
            ch["changed"], ch["roles"]))
        on = s.sso_set(t, setting(enabled=True), fx.at(5), ("admin", "on"), alarm=said)
        assert on["enabled"] == 1 and on["break_glass"] == 1
        (one,) = alarms(s, t)
        assert one["detail"] == "on" and one["alarm"] == 1
        # ADR-0023 A-21 (G-2): turned off on the page is a change of who gets in too - a finding with an alarm
        s.sso_set(t, setting(enabled=False, secret=None), fx.at(5), ("admin", "off"),
                  alarm=lambda ch: words.sso_alarm(ch, ISSUER))
        off = alarms(s, t)[-1]
        assert off["alarm"] == 1 and "single sign-on turned off" in off["detail"]
        s.sso_set(t, setting(enabled=True, secret=None), fx.at(5), ("admin", "on again"), alarm=said)
        record = len(s.record(t))
        for act in (lambda: s.account_way_set(t, "glass", "local", fx.at(6), ("admin", "unmark")),
                    lambda: s.factor_off(t, "glass", fx.at(6), ("admin", "reset")),
                    lambda: s.account_role_set(t, "glass", "analyst", fx.at(6), ("admin", "lowered"))):
            with pytest.raises(store.BreakGlass):
                act()
        assert s.account_way(t, "glass")["way"] == "break-glass" and s.account(t, "glass")["factor_key"]
        assert s.account(t, "glass")["role"] == "administrator" and len(s.record(t)) == record
        for n in range(2):
            admin(s, t, "glass-%d" % n)
            s.account_way_set(t, "glass-%d" % n, "break-glass", fx.at(7), ("admin", "mark"))
        admin(s, t, "glass-3")
        with pytest.raises(store.BreakGlass):   # at most three
            s.account_way_set(t, "glass-3", "break-glass", fx.at(7), ("admin", "mark"))
        assert s.factor_off(t, "glass", fx.at(8), ("admin", "reset")) is True   # others remain: taken
        assert s.account_way(t, "glass")["way"] == "local"   # A-2: the mark goes with the factor, in the same write
        assert s.account_role_set(t, "glass-0", "analyst", fx.at(8), ("admin", "lowered")) == "administrator"
        assert s.account_way(t, "glass-0")["way"] == "local" and s.sso(t)["break_glass"] == 1   # and with the role
        assert s.account_break_glass(t, "glass-1") is True and s.account_break_glass(t, "glass") is False
        s.sso_set(t, setting(enabled=True, secret=fx.SEALED_OTHER, issuer=ISSUER + "/moved"), fx.at(9),
                  ("admin", "moved"), alarm=said)
        s.sso_set(t, setting(enabled=True, secret=None, issuer=ISSUER + "/moved", client_id="console-3",
                             roles=[("v", "administrator")]), fx.at(9), ("admin", "who"), alarm=said)
        assert [a["detail"] for a in alarms(s, t)] == ["on", off["detail"], "on", "issuer was %s" % ISSUER,
                                                       "changed ['client id'] (['v'], [], [])"]   # A-13, A-21
        off = s.sso_set(t, setting(enabled=False, secret=None, issuer=ISSUER + "/moved", client_id="console-3",
                                   roles=None), fx.at(10), ("a", "off"), alarm=said)
        assert off["enabled"] == 0 and len(alarms(s, t)) == 6   # ADR-0023 A-21: turning off is an alarm too


def test_an_account_by_the_provider_is_made_first_bound_once_and_never_inherited(url):
    with store.open(url) as s:
        t = organisation(s)
        s.account_add_provider(t, "person", "analyst", "person@sign-in.example", fx.KDF, fx.SALT, fx.SECRET,
                               fx.at(3), ("admin", "made"))
        with pytest.raises(store.StoreError):   # one account of a provider's name
            s.account_add_provider(t, "other", "analyst", "person@sign-in.example", fx.KDF, fx.SALT, fx.SECRET,
                                   fx.at(3), ("admin", "made"))
        assert s.account_by_provider_name(t, "person@sign-in.example") == {"name": "person", "iss": None, "sub": None}
        with pytest.raises(store.StoreError):   # never break-glass
            s.account_way_set(t, "person", "break-glass", fx.at(4), ("admin", "mark"))
        s.account_bind(t, "person", ISSUER, "sub-1", fx.at(4), ("person", "bound"))
        assert s.account_by_subject(t, ISSUER, "sub-1") == "person" and s.account_by_subject(t, ISSUER, "sub-2") is None
        assert s.account_way(t, "person")["sub"] == "sub-1"
        with pytest.raises(store.StoreError):   # for good
            s.account_bind(t, "person", ISSUER, "sub-2", fx.at(5), ("person", "bound"))
        s.account_add_provider(t, "second", "analyst", "second@sign-in.example", fx.KDF, fx.SALT, fx.SECRET,
                               fx.at(3), ("admin", "made"))
        with pytest.raises(store.StoreError):   # a subject binds one account
            s.account_bind(t, "second", ISSUER, "sub-1", fx.at(5), ("second", "bound"))
        assert s.account_role_set(t, "person", "auditor", fx.at(6), ("provider", "role")) == "analyst"
        assert s.account_role_set(t, "person", "auditor", fx.at(6), ("provider", "role")) is None
        assert s.account_ways(t, ["person", "second", "nobody"])["person"]["way"] == "provider"


def test_starts_are_digests_bounded_swept_after_ten_minutes_and_taken_once(url, monkeypatch):
    with store.open(url) as s:
        t = organisation(s)
        s.sso_pending_add(t, "a1" * 32, "sign-in", "a2" * 32, "a3" * 32, fx.at(0, 10))
        assert s.sso_pending_take(t, "a1" * 32, fx.at(1, 20)) is None   # past ten minutes: refused (and gone)
        s.sso_pending_add(t, "b1" * 32, "sign-in", "b2" * 32, "b3" * 32, fx.at(0, 10))
        got = s.sso_pending_take(t, "b1" * 32, fx.at(59, 19))
        assert got["state"] == "b2" * 32 and got["nonce"] == "b3" * 32 and got["purpose"] == "sign-in"
        assert s.sso_pending_take(t, "b1" * 32, fx.at(59, 19)) is None   # once
        monkeypatch.setattr(store, "SSO_PENDING_MOST", 3)
        for n in range(3):
            s.sso_pending_add(t, "%064x" % n, "sign-in", "c2" * 32, "c3" * 32, fx.at(n, 30))
        with pytest.raises(store.Bound):
            s.sso_pending_add(t, "%064x" % 9, "sign-in", "c2" * 32, "c3" * 32, fx.at(5, 30))
        s.sso_pending_add(t, "%064x" % 9, "sign-in", "c2" * 32, "c3" * 32, fx.at(1, 40))   # the oldest swept first
        assert s.sso_swept(t, fx.at(0, 59)) == 3
        with pytest.raises(store.StoreError):
            s.sso_pending_add(t, "d1" * 32, "fresh", "d2" * 32, "d3" * 32, fx.at(0, 50))   # a fresh one names its act


def test_a_fresh_mark_is_spent_once_and_only_for_its_act_and_ends(url):
    with store.open(url) as s:
        t = organisation(s)
        admin(s, t, "person", factor=False)
        session = "e1" * 32
        s.session_add(t, session, "person", "form-value", fx.at(0, 10), fx.at(0), fx.at(0))
        s.sso_fresh_add(t, session, "accounts", fx.at(0, 10), ("person", "fresh"))
        assert s.sso_fresh_spend(t, session, "output", fx.at(1, 10)) is False   # only for its act
        assert s.sso_fresh_spend(t, session, "accounts", fx.at(1, 10)) is True
        assert s.sso_fresh_spend(t, session, "accounts", fx.at(2, 10)) is False   # once
        s.sso_fresh_add(t, session, "accounts", fx.at(0, 20), ("person", "fresh"))
        assert s.sso_fresh_spend(t, session, "accounts", fx.at(1, 25)) is False   # past five minutes
        with pytest.raises(store.Unknown):
            s.sso_fresh_add(t, "e2" * 32, "accounts", fx.at(0, 20), ("person", "fresh"))
        s.sso_fresh_add(t, session, "accounts", fx.at(0, 30), ("person", "fresh"))
        assert s.sessions_end(t, "person", fx.at(0, 31), ("admin", "ended")) == 1   # ending sessions ends marks
        assert s.sso_fresh_spend(t, session, "accounts", fx.at(1, 31)) is False


def test_a_copy_carries_the_setting_its_secret_sealed_the_table_and_the_ways_and_arrives_off(url, tmp_path):
    source_url, target_url = url, fx.sqlite_url(tmp_path, "target.db")   # A-15: from each database given
    with store.make(source_url) as s:
        t = organisation(s)
        admin(s, t, "glass")
        s.account_way_set(t, "glass", "break-glass", fx.at(3), ("admin", "mark"))
        s.account_add_provider(t, "person", "analyst", "person@sign-in.example", fx.KDF, fx.SALT, fx.SECRET,
                               fx.at(3), ("admin", "made"))
        s.account_bind(t, "person", ISSUER, "sub-1", fx.at(4), ("person", "bound"))
        s.sso_set(t, setting(enabled=True, roles=[("v", "auditor")]), fx.at(5), ("admin", "on"))
        s.sso_private_set(t, True, fx.at(5), ("op@provider", "allowed"))
        s.sso_pending_add(t, "a1" * 32, "sign-in", "a2" * 32, "a3" * 32, fx.at(6))
        held = s.sso(t)
    lines = []
    assert copy.copy(source_url, target_url, say=lines.append) == copy.AGREE, lines
    assert any("single sign-on" in line and "arrives off" in line for line in lines)
    with store.open(target_url) as s:
        got = s.sso(t)
        assert got["enabled"] == 0 and got["confirmed"] is None and got["secret"] == held["secret"]
        assert {k: v for k, v in got.items() if k not in ("enabled", "confirmed")} == {
            k: v for k, v in held.items() if k not in ("enabled", "confirmed")}
        assert s.sso_private(t) is True and s.account_by_subject(t, ISSUER, "sub-1") == "person"
        assert s.account_way(t, "glass")["way"] == "break-glass"
        assert s.sso_pending_take(t, "a1" * 32, fx.at(7)) is None   # no start carried
        with pytest.raises(store.StoreError):   # turned on again only with its addresses confirmed anew
            s.sso_set(t, setting(enabled=True, secret=None, found=None), fx.at(8), ("glass", "on"))
        assert s.sso_set(t, setting(enabled=True, secret=None), fx.at(8), ("glass", "on"))["enabled"] == 1
