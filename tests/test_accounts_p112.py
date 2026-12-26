"""ADR-0024 Amendment A (P11.2): the leavings of the review of P11.1. A sign-in seats no one where what it rested on
changed before its session was made (A-6); the administrator that must be left holds a password (A-4); the posted
name's form judged before the store is called and the store's errors answered in words (A-1); the refusals that read
nothing of the store judged before the guard - no password counted, no code spent, no fresh mark used (A-2); a refused
removal or lowering leaves the session aimed at and its mark (A-3); the provider's road held by the break-glass rule
(A-5); the removal's line names each reading token it ended (A-7); the words of a role of the provider (A-8); a customer
turned not served on the store's own road, for the three acts (A-9). In process under starlette's test client, on
SQLite and on each database RAQIB2_TEST_DATABASES names; no real browser, no real identity provider, no real server
and no two acts truly at once are measured here."""

import logging
import os
import secrets

import pytest
import server_fixtures as fx
from raqib2.server import store, web, words
from test_accounts_full import NEW, WRONG, console, factor_on, kept, removed, seated
from test_server_provider import act, code_now, give_code, provider_installation, turn_on
from test_server_web import FACTOR_KEY, PASSWORD, add_account, client, clock, escaped, form_of  # noqa: F401
from test_server_web import fast_digests  # noqa: F401
from test_server_web import sign_in, url  # noqa: F401
from test_sso_console import installation, lifted, notice, person, provider, signed  # noqa: F401
from test_sso_store import setting

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOTP = "JBSWY3DPEHPK3PXP"   # a second factor's key known to the test (RFC 4648's own example of base32)


@pytest.fixture(autouse=True)
def refusals(monkeypatch):
    """Refusals on purpose from the test client's one source: its free tries raised (a test lowers them again)."""
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 60)


def made_again(s, tenant, name, who="admin-one", role="analyst", password=PASSWORD):
    """An account made as the accounts page makes one: a new salt of its own."""
    salt = secrets.token_hex(web.SALT_BYTES)
    s.account_add(tenant, name, role, web.kdf(), salt, web.password_digest(password, salt), web.now(),
                  (who, words.record_account_added(name, role)))


def between(monkeypatch, change):
    """change() run once, after a sign-in's password was checked and before its session is made: within the one
    digest the sign-in computes (web.password_digest), after it is computed."""
    real, done = web.password_digest, []

    def digest(password, salt, kind=None):
        got = real(password, salt, kind)
        if not done:
            done.append(True)
            change()
        return got
    monkeypatch.setattr(web, "password_digest", digest)
    return done


def journal(caplog, name="raqib2.server.web"):
    return [r.getMessage() for r in caplog.records if r.name == name]


# --- A-6: a sign-in rests on what it checked ---------------------------------------------------------------------------

def test_a_sign_in_whose_password_changed_after_its_check_seats_no_one(url, clock, monkeypatch):
    """A-6, the password's road: the password changes between the sign-in's check and its session - refused in the one
    words, no session, no line of a sign-in; the new password signs in."""
    got = console(url)
    s, alpha, application = got["store"], got["alpha"], got["app"]
    try:
        real = web.password_digest

        def changed():
            salt = secrets.token_hex(web.SALT_BYTES)
            s.account_password_set(alpha, "person", web.kdf(), salt, real(NEW, salt), "a0" * 32, web.now(),
                                   ("person", lambda ended: words.record_password_changed("person", ended)))
        done = between(monkeypatch, changed)
        length = len(s.record(alpha))
        c = client(application)
        refused = sign_in(c, "Alpha organisation", "person")
        assert done and refused.status_code == 403 and escaped(words.SIGN_IN_REFUSED) in refused.text
        assert c.get("/fleet").headers["location"] == "/sign-in"
        assert [r["what"] for r in s.record(alpha)[length:]] == [words.record_password_changed("person", 0)]
        assert sign_in(client(application), "Alpha organisation", "person", NEW).status_code == 303
    finally:
        s.close()


def test_a_sign_in_whose_account_was_removed_and_made_again_after_its_check_seats_no_one(url, clock, monkeypatch):
    """A-6: the account removed and its name made again (the same password, a new salt) between the check and the
    session - the old sign-in seats no one in the new account; a sign-in after it does."""
    got = console(url)
    s, alpha, application = got["store"], got["alpha"], got["app"]
    try:
        def again():
            s.account_remove(alpha, "person", web.now(), ("admin-one", lambda said: "removed"))
            made_again(s, alpha, "person")
        done = between(monkeypatch, again)
        c = client(application)
        refused = sign_in(c, "Alpha organisation", "person")
        assert done and refused.status_code == 403 and escaped(words.SIGN_IN_REFUSED) in refused.text
        assert c.get("/fleet").headers["location"] == "/sign-in"
        assert words.RECORD_SIGNED_IN not in [r["what"] for r in s.record(alpha)[-2:]]
        assert sign_in(client(application), "Alpha organisation", "person").status_code == 303
    finally:
        s.close()


def test_a_sign_in_through_the_provider_whose_account_was_removed_and_made_again_seats_no_one(
        url, clock, provider, lifted, monkeypatch):
    """A-6, the provider's road: between the account found by its subject and the session, the account is removed and
    its name made again as a local one - the tie the sign-in rested on no longer stands: refused in the road's one
    answer, no session."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        first, back = signed(application, provider)
        assert back.status_code == 200 and first.get("/fleet").status_code == 200   # bound to its subject now
        real, done = s.account_by_subject, []

        def found(t, iss, sub):
            name = real(t, iss, sub)
            if not done and name == "person":
                done.append(True)
                s.account_remove(tenant, "person", web.now(), ("alpha-admin", lambda said: "removed"))
                made_again(s, tenant, "person", who="alpha-admin")
            return name
        monkeypatch.setattr(s, "account_by_subject", found)
        c, refused = signed(application, provider)
        assert done and refused.status_code == 403 and notice(refused) == words.SSO_ROAD_REFUSED
        assert c.get("/fleet").headers["location"] == "/sign-in"
        assert first.get("/fleet").headers["location"] == "/sign-in"   # ended by the removal
        assert s.account_way(tenant, "person")["way"] == "local" and s.account(tenant, "person") is not None
    finally:
        s.close()


# --- A-4: the administrator left holds a password ----------------------------------------------------------------------

def test_the_administrator_left_holds_a_password_at_the_store(url):
    """A-4: an administrator of the provider alone left would let no one sign in while single sign-on is off: the
    removal and the lowering of the last administrator that holds a password are refused, nothing written; the
    provider's administrator may go while one that holds a password is left."""
    s = store.make(url)
    try:
        t = store.new_tenant_id()
        s.tenant_add(t, "Alpha organisation", fx.at(0))
        s.account_add(t, "admin", "administrator", fx.KDF, fx.SALT, fx.SECRET, fx.at(1), ("maker", "made admin"))
        s.account_add_provider(t, "boss", "administrator", "boss@sign-in.example", fx.KDF, fx.SALT, fx.SECRET,
                               fx.at(1), ("maker", "made boss"))
        length = len(s.record(t))
        with pytest.raises(store.LastAdministrator):
            s.account_remove(t, "admin", fx.at(2), ("op@provider", lambda said: "removed"))
        with pytest.raises(store.LastAdministrator):
            s.account_role_set(t, "admin", "analyst", fx.at(2), ("op@provider", lambda r, n: "role"), by_hand=True)
        assert len(s.record(t)) == length and s.account(t, "admin")["role"] == "administrator"
        assert s.account(t, "boss") is not None
        assert s.account_remove(t, "boss", fx.at(3), ("admin", lambda said: "removed"))["way"] == "provider"
        s.account_add(t, "other", "administrator", fx.KDF, fx.SALT, fx.SECRET, fx.at(4), ("maker", "made other"))
        assert s.account_role_set(t, "admin", "auditor", fx.at(5), ("other", lambda r, n: "role"),
                                  by_hand=True) == "administrator"
    finally:
        s.close()


def test_an_operator_entered_cannot_leave_the_organisation_with_administrators_of_the_provider_alone(
        url, clock, capsys):
    """A-4 at the page: an operator entered as administrator, the organisation holding one administrator of its own
    and one of the provider (single sign-on off) - removing or lowering its own is refused in the words of the last
    administrator, nothing written."""
    p = provider_installation(url, clock, capsys)
    s, op, key = p["store"], p["op"], p["key"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        person(s, alpha, name="boss", role="administrator", provider_name="boss@sign-in.example")
        inside = act(op, clock, "/provider", key, act="enter", role="administrator", tenant=alpha,
                     reason="the customer's ticket 8")
        assert inside.headers["location"] == "/overview"
        before = kept(s, alpha)
        for data in (dict(act="role", name="alpha-admin", role="analyst"),
                     dict(act="remove", name="alpha-admin", again_name="alpha-admin")):
            refused = act(op, clock, "/accounts", key, **data)
            assert refused.status_code == 400 and escaped(words.LAST_ADMINISTRATOR) in refused.text, data
            assert kept(s, alpha) == before, data
    finally:
        s.close()


# --- A-1: the name's form, and the store's errors in words -------------------------------------------------------------

def test_a_name_of_no_form_is_answered_in_words_and_the_store_is_never_called(url, clock, monkeypatch):
    """A-1 (S-1, T-2): an empty name, and one longer than a name may be (by characters, and by bytes of UTF-8 within
    the characters' bound) - answered in words, before the guard, the store's act never called."""
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        called = []
        for method in ("account_role_set", "account_remove"):
            monkeypatch.setattr(s, method, lambda *args, **kwargs: called.append(args))
        before = kept(s, alpha)
        for name in ("", "x" * 201, "\u0645" * 101):
            for data in (dict(act="role", name=name, role="auditor"),
                         dict(act="remove", name=name, again_name=name)):
                refused = act(admin, clock, "/accounts", **dict(data, mine=WRONG))
                assert refused.status_code == 400 and escaped(words.ACCOUNT_NAME_FORM) in refused.text, data
        assert called == [] and kept(s, alpha) == before
    finally:
        s.close()


def test_an_error_of_the_store_s_write_on_the_two_acts_is_answered_in_words_never_the_fault_page(
        url, clock, monkeypatch, caplog):
    """A-1: the store's write fails (the database failed; another wrote at the same moment) - answered in words, 400,
    nothing written; the journal says its kind and names no customer."""
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        before = kept(s, alpha)
        caplog.set_level(logging.ERROR, logger="raqib2.server.web")
        for failure in (store.StoreError("the database failed (OperationalError)"),
                        store.Conflict("the database did not take the write now")):
            def failing(*args, **kwargs):
                raise failure
            for method in ("account_role_set", "account_remove"):
                monkeypatch.setattr(s, method, failing)
            for data in (dict(act="role", name="person", role="auditor"),
                         dict(act="remove", name="person", again_name="person")):
                answered = act(admin, clock, "/accounts", **data)
                assert answered.status_code == 400 and escaped(words.ACCOUNT_ACT_FAILED) in answered.text, data
        assert kept(s, alpha) == before
        lines = journal(caplog)
        for kind in ("StoreError", "Conflict"):
            assert words.LOG_ACCOUNT_ACT_FAILED % kind in lines, lines
        assert not any(alpha in line or "person" in line for line in lines)
    finally:
        s.close()


# --- A-2: what a refusal may write --------------------------------------------------------------------------------------

def test_the_refusals_that_read_nothing_of_the_store_count_no_password_and_spend_no_code(url, clock, monkeypatch):
    """A-2 (S-2, T-3): the account that asks, the name typed again not the same, a role that is none of the three and
    a name of no form are judged before the guard - a wrong password is never judged nor counted (no wait, however
    many), and a spare code given to them is not spent; a refusal that reads the store stays behind the guard."""
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        _key, spare = turn_on(admin, clock)
        monkeypatch.setattr(web, "FREE_ATTEMPTS", 2)
        before = kept(s, alpha)
        for data, said in ((dict(act="role", name="admin-one", role="analyst"), words.ROLE_SELF),
                           (dict(act="role", name="person", role="owner"), words.ROLE_WRONG),
                           (dict(act="role", name="", role="auditor"), words.ACCOUNT_NAME_FORM),
                           (dict(act="remove", name="admin-one", again_name="admin-one"), words.REMOVE_SELF),
                           (dict(act="remove", name="person", again_name="Person"), words.REMOVE_NAME_DIFFERS)):
            for _ in range(3):   # beyond the free tries
                page = admin.get("/accounts")
                refused = admin.post("/accounts", data=dict(data, form=form_of(page), mine=WRONG, code=spare[0]))
                assert refused.status_code == 400 and escaped(said) in refused.text, data
        assert kept(s, alpha) == before   # the spare codes as they were
        page = admin.get("/accounts")
        behind = admin.post("/accounts", data=dict(act="remove", name="not-held", again_name="not-held",
                                                   form=form_of(page), mine=WRONG, code=spare[1]))
        assert behind.status_code == 403 and escaped(words.OWN_PASSWORD_WRONG) in behind.text   # the guard first
        clock.t += 60
        page = admin.get("/accounts")
        done = admin.post("/accounts", data=dict(act="role", name="person", role="auditor", form=form_of(page),
                                                 mine=PASSWORD, code=spare[0]))
        assert done.status_code == 200 and escaped(words.ROLE_CHANGED) in done.text   # the spare code still good
    finally:
        s.close()


def test_the_refusals_that_read_nothing_of_the_store_use_no_fresh_mark(url, clock, provider, lifted):
    """A-2: a person by the provider, an administrator, its fresh marks for the two acts made - refused as the account
    that asks, neither mark is used."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant, name="boss", role="administrator", provider_name="boss@sign-in.example")
        s.factor_begin(tenant, "boss", application.console.seal_as([tenant, "boss"], TOTP), web.now())
        s.factor_confirm(tenant, "boss", 1, [store.digest_of("s%d" % n) for n in range(10)], web.now(), ("x", "y"))
        c, back = signed(application, provider, sub="boss-subject-0001", preferred_username="boss@sign-in.example")
        assert back.status_code == 200
        assert give_code(c, code_now(TOTP)).headers["location"] == "/overview"
        clock.t += web.STEP
        digest = store.digest_of(c.cookies.get("__Host-" + web.SESSION_COOKIE).partition(".")[2])
        for mark in ("accounts.role", "accounts.remove"):
            s.sso_fresh_add(tenant, digest, mark, web.now(), ("boss", "a fresh sign-in"))
        for data, said in ((dict(act="role", name="boss", role="analyst"), words.ROLE_SELF),
                           (dict(act="remove", name="boss", again_name="boss"), words.REMOVE_SELF)):
            page = c.get("/accounts")
            refused = c.post("/accounts", data=dict(data, form=form_of(page), code=code_now(TOTP)))
            assert refused.status_code == 400 and escaped(said) in refused.text, data
        for mark in ("accounts.role", "accounts.remove"):
            assert s.sso_fresh_spend(tenant, digest, mark, web.now()) is True, mark
    finally:
        s.close()


# --- A-3: a refused removal or lowering leaves the session aimed at and its mark ----------------------------------------

def test_a_refused_removal_or_lowering_leaves_the_session_aimed_at_and_its_fresh_mark(url):
    """A-3 (T-1): the last administrator, and the last break-glass administrator while single sign-on is on, each
    holding a live session with its fresh mark - a removal and a lowering refused leave both as they were."""
    s = store.make(url)
    try:
        t, u = store.new_tenant_id(), store.new_tenant_id()
        for n, tenant in enumerate((t, u)):
            s.tenant_add(tenant, "Organisation %d" % n, fx.at(0))
        for tenant, held in ((t, (("admin", "administrator"), ("admin-two", "administrator"))),
                             (u, (("admin", "administrator"), ("person", "analyst")))):
            for name, role in held:
                s.account_add(tenant, name, role, fx.KDF, fx.SALT, fx.SECRET, fx.at(1), ("maker", "made " + name))
        factor_on(s, t, "admin-two")
        s.account_way_set(t, "admin-two", "break-glass", web.now(), ("admin", "marked"))
        s.sso_set(t, setting(enabled=True), fx.at(2), ("admin", "on"))
        aimed = ((t, "admin-two", "f1" * 32, store.BreakGlass), (u, "admin", "f2" * 32, store.LastAdministrator))
        for tenant, name, session, _refusal in aimed:
            s.session_add(tenant, session, name, "form-x", fx.at(3), fx.at(0), fx.at(0))
            s.sso_fresh_add(tenant, session, "accounts.add", fx.at(3), (name, "a fresh sign-in"))
        for tenant, name, session, refusal in aimed:
            held, length = s.session(tenant, session), len(s.record(tenant))
            with pytest.raises(refusal):
                s.account_remove(tenant, name, fx.at(4), ("op@provider", lambda said: "removed"))
            with pytest.raises(refusal):
                s.account_role_set(tenant, name, "analyst", fx.at(4), ("op@provider", lambda r, n: "role"),
                                   by_hand=True)
            assert s.session(tenant, session) == held and len(s.record(tenant)) == length
            assert s.sso_fresh_spend(tenant, session, "accounts.add", fx.at(5)) is True   # the mark was left
    finally:
        s.close()


# --- A-5: the provider's road held by ADR-0022's own rule ----------------------------------------------------------------

def test_a_sign_in_through_the_provider_never_lowers_the_one_administrator_left(url, clock, provider, lifted):
    """A-5 (Q-11): with its break-glass administrator held, a sign-in that lowers the provider's one administrator is
    taken (one that holds a password is left). Where no break-glass administrator is left - a state no act leaves,
    made here by hand - and the one administrator left comes by the provider, the sign-in that would lower it is
    refused and its role kept."""
    got = installation(url, clock, provider, roles="administrator raqib-admins\nanalyst raqib-analysts",
                       group_claim="groups")
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant, name="boss", role="administrator", provider_name="boss@sign-in.example")
        claims = dict(sub="boss-subject-0002", preferred_username="boss@sign-in.example", groups=["raqib-analysts"])
        _c, done = signed(application, provider, **claims)
        assert done.status_code == 200 and s.account(tenant, "boss")["role"] == "analyst"
        assert s.account_break_glass(tenant, "alpha-admin")
        s.account_role_set(tenant, "boss", "administrator", web.now(), ("alpha-admin", "raised"))
        fx.tamper(url, lambda st: st.delete(st.ACCOUNT_WAYS).where(
            st.ACCOUNT_WAYS.c.tenant == tenant, st.ACCOUNT_WAYS.c.account_key == st.name_key("alpha-admin")))
        fx.tamper(url, lambda st: st.update(st.ACCOUNTS).where(
            st.ACCOUNTS.c.tenant == tenant, st.ACCOUNTS.c.key == st.name_key("alpha-admin")).values(role="analyst"))
        c, refused = signed(application, provider, **claims)
        assert refused.status_code == 403 and notice(refused) == words.SSO_NO_ROLE
        assert s.account(tenant, "boss")["role"] == "administrator"
        assert c.get("/fleet").headers["location"] == "/sign-in"
    finally:
        s.close()


# --- A-7: the removal's line names each reading token it ended ----------------------------------------------------------

def test_the_removal_s_line_names_each_reading_token_it_ended_by_its_name_and_never_its_value(url, clock):
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        t = web.now()
        for n, maker in enumerate(("person", "person", "admin-one")):
            s.read_token_add(alpha, "%032x" % (n + 1), store.digest_of("reader %d" % n), "reader %d" % n, maker, t,
                             web.written(web.seconds(t) + 86400), ["alarms"], None, (maker, "a reading token made"))
        done = act(admin, clock, "/accounts", act="remove", name="person", again_name="person", reading="on",
                   reading_box="on")
        said = removed(reading=2)
        assert done.status_code == 200 and escaped(words.removed_said(said)) in done.text
        line = s.record(alpha)[-1]
        ended = [("reader 0", "%032x" % 1), ("reader 1", "%032x" % 2)]
        assert line["what"] == words.record_account_removed("person", dict(said, ended=ended))
        for name, id_ in ended:
            assert "%s (id %s)" % (name, id_) in line["what"]
        assert "reader 2" not in line["what"]
        assert not any(store.digest_of("reader %d" % n) in line["line"] for n in range(3))
    finally:
        s.close()


# --- A-8: the words of a role of the provider ----------------------------------------------------------------------------

def test_the_words_of_a_role_refused_for_an_account_of_the_provider_say_both_cases():
    flat = " ".join(words.ROLE_BY_PROVIDER.split())
    for said in ("where a roles claim is named", "follows the role table at each of its sign-ins",
                 "where none is named", "remove the account and make it again"):
        assert said in flat, said
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        text = handle.read()
    part = text[text.index("## The accounts in full (ADR-0024"):]
    part = " ".join(part[:part.index("\n## ", 1)].split())
    for said in ("where a roles claim is named", "where none is named", "remove the account and make it again",
                 "a removal while that account's own act is in flight", "holds a password"):
        assert said in part, said


# --- A-9: decision 10 on the store's own road of a customer not served ---------------------------------------------------

def test_a_customer_turned_not_served_after_the_guard_is_served_none_of_the_three_acts(url, clock, monkeypatch):
    """A-9 (T-4): the customer's store turned not served by the store's own road (as a failed opening turns it) just
    after the guard - each of the three acts answered 503 in the not-served page's words, nothing written."""
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        real = web.Console.guarded

        def guarded(self, request, seat, form):
            refused = real(self, request, seat, form)
            if refused is None:
                s._not_serve(alpha, "older")
            return refused
        monkeypatch.setattr(web.Console, "guarded", guarded)
        before = kept(s, alpha)
        for path, data in (("/accounts", dict(act="role", name="person", role="auditor")),
                           ("/accounts", dict(act="remove", name="person", again_name="person")),
                           ("/password", dict(password=NEW, again=NEW))):
            answered = act(admin, clock, path, **data)
            assert answered.status_code == 503 and escaped(words.ERRORS[503]) in answered.text, data
            s.recheck()   # looked at again: served again
            assert s.served(alpha) is None
        assert kept(s, alpha) == before
    finally:
        s.close()
