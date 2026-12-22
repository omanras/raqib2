"""ADR-0024 Amendment B (P12.2): a sign-in refused writes on no account - the role of the provider's claims, the ending
of sessions and a first binding are written only where the tie still stands (B-1); an operator's session's making reads
again the digest its sign-in checked, and a pending session ended before its code is answered in the one words (B-2);
whether that way of signing in is still allowed, read again in the making's own write (B-3); the words of an act the
store failed at (B-4); no break-glass alarm for a sign-in refused at the making (B-5). In process under starlette's
test client, on SQLite and on each database RAQIB2_TEST_DATABASES names; no two acts truly at once are measured here:
each change is made at one point between a sign-in's reads and its write."""

import os
import secrets

import pytest
import server_fixtures as fx
from raqib2.server import store, web, words
from test_accounts_full import console, kept
from test_accounts_p112 import between, made_again
from test_server_provider import act, code_now, give_code, provider_installation, turn_on, typed
from test_server_web import PASSWORD, client, clock, escaped, form_of  # noqa: F401
from test_server_web import fast_digests  # noqa: F401
from test_server_web import sign_in, url  # noqa: F401
from test_sso_console import back, fresh, installation, lifted, local, notice, person, provider, signed  # noqa: F401
from test_sso_console import started

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOTP = "JBSWY3DPEHPK3PXP"   # a second factor's key known to the test (RFC 4648's own example of base32)
ROLES = dict(roles="administrator raqib-admins\nanalyst raqib-analysts", group_claim="groups")


@pytest.fixture(autouse=True)
def refusals(monkeypatch):
    """Refusals on purpose from the test client's one source: its free tries raised."""
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 60)


def recorded(s, tenant):
    return [r["what"] for r in s.record(tenant, limit=store.BATCH_MOST)]


def after_read(monkeypatch, s, method, change):
    """change() run once, just after the store's read of that name answered (the sign-in's own), before its making."""
    real, done = getattr(s, method), []

    def read(*args, **kwargs):
        got = real(*args, **kwargs)
        if not done:
            done.append(True)
            change()
        return got
    monkeypatch.setattr(s, method, read)
    return done


def factor_put(s, application, tenant, name):
    """The account's second factor on, its key known to the test."""
    s.factor_begin(tenant, name, application.console.seal_as([tenant, name], TOTP), web.now())
    s.factor_confirm(tenant, name, 1, [store.digest_of("%s %d" % (name, n)) for n in range(10)], web.now(),
                     (name, words.RECORD_FACTOR_ON))


def sso_changed(url_, tenant, **values):
    """The organisation's single sign-on changed in its row alone: what a making reads again, and nothing beside."""
    fx.tamper(url_, lambda st: st.update(st.SSO).where(st.SSO.c.tenant == tenant).values(**values))


# --- B-1: nothing is written on an account before the tie is read again ------------------------------------------------

@pytest.mark.parametrize("groups", [["raqib-admins"], ["nothing-matched"]], ids=["a role", "no role"])
def test_a_refused_sign_in_through_the_provider_writes_on_no_account(url, clock, provider, lifted, monkeypatch,
                                                                     groups):
    """B-1 (S-2): between the account found by its subject and the making, it is removed and its name made again as a
    local one holding a session - the claims' role is not written on it, its session is not ended, no line says so;
    the sign-in is refused in the road's one answer."""
    got = installation(url, clock, provider, **ROLES)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        assert signed(application, provider, groups=["raqib-analysts"])[1].status_code == 200   # bound to its subject

        def again():
            s.account_remove(tenant, "person", web.now(), ("alpha-admin", lambda said: "removed"))
            made_again(s, tenant, "person", who="alpha-admin", role="auditor")
            s.session_add(tenant, "a1" * 32, "person", "form-x", web.now(), web.now(), web.now())
        done = after_read(monkeypatch, s, "account_by_subject", again)
        length = len(recorded(s, tenant))
        c, refused = signed(application, provider, groups=groups)
        assert done and refused.status_code == 403 and notice(refused) == words.SSO_ROAD_REFUSED
        assert s.account(tenant, "person")["role"] == "auditor"
        assert s.session(tenant, "a1" * 32) is not None
        assert recorded(s, tenant)[length:] == ["removed", words.record_account_added("person", "auditor")]
        assert c.get("/fleet").headers["location"] == "/sign-in"
    finally:
        s.close()


@pytest.mark.parametrize("groups", [["raqib-admins"], ["nothing-matched"]], ids=["a role", "no role"])
def test_a_fresh_sign_in_refused_writes_on_no_account(url, clock, provider, lifted, monkeypatch, groups):
    """B-1 on the fresh sign-in's road, which writes a role too: its account removed and its name made again after its
    way was read - the new account's role and session stay, and no mark is made."""
    got = installation(url, clock, provider, **ROLES)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        c, done_ = signed(application, provider, groups=["raqib-analysts"])
        assert done_.status_code == 200

        def again():
            s.account_remove(tenant, "person", web.now(), ("alpha-admin", lambda said: "removed"))
            made_again(s, tenant, "person", who="alpha-admin", role="auditor")
            s.session_add(tenant, "a1" * 32, "person", "form-x", web.now(), web.now(), web.now())
        done = after_read(monkeypatch, s, "account_way", again)
        length = len(recorded(s, tenant))
        refused = fresh(c, provider, "second-factor.begin", groups=groups)
        assert done and refused.status_code == 403 and notice(refused) == words.SSO_ROAD_REFUSED
        assert s.account(tenant, "person")["role"] == "auditor" and s.session(tenant, "a1" * 32) is not None
        assert recorded(s, tenant)[length:] == ["removed", words.record_account_added("person", "auditor")]
    finally:
        s.close()


def test_a_first_sign_in_that_is_given_no_role_binds_nothing_and_the_next_with_one_does(url, clock, provider, lifted):
    """B-1 (a sign-in refused writes on no account): the first binding is written in the making's own write - a first
    sign-in of no role leaves the account not bound, its role as made; the next, of a role, binds it, its role
    changed and its session made, in the record's order as before."""
    got = installation(url, clock, provider, **ROLES)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant, role="auditor")
        length = len(recorded(s, tenant))
        _c, refused = signed(application, provider, groups=["nothing-matched"])
        assert refused.status_code == 403 and notice(refused) == words.SSO_NO_ROLE
        assert s.account_way(tenant, "person")["sub"] is None and s.account(tenant, "person")["role"] == "auditor"
        assert recorded(s, tenant)[length:] == [words.record_no_role("person", False)]
        c, done = signed(application, provider, groups=["raqib-analysts"])
        assert done.status_code == 200 and c.get("/fleet").status_code == 200
        assert s.account_way(tenant, "person")["sub"] is not None and s.account(tenant, "person")["role"] == "analyst"
        assert recorded(s, tenant)[length + 1:] == [
            words.record_sso_bound("person", provider.issuer), words.record_role_changed("person", "auditor", "analyst"),
            words.record_sso_signed_in("person@sign-in.example")]
    finally:
        s.close()


# --- B-2: the operators, and a pending session ended before its code --------------------------------------------------

def operator_put(s, name="op-two", password=PASSWORD):
    salt = secrets.token_hex(web.SALT_BYTES)
    s.operator_add(name, web.kdf(), salt, web.password_digest(password, salt), web.now(), "op-one")


@pytest.mark.parametrize("again", [False, True], ids=["removed", "removed and made again"])
def test_an_operator_removed_between_its_check_and_its_session_is_refused_in_the_one_words(url, clock, capsys,
                                                                                           monkeypatch, again):
    """B-2 (S-3): the operator removed - or removed and its name made again with the same password - after its password
    was checked: the one words, no session, no line of a sign-in, never the fault page."""
    p = provider_installation(url, clock, capsys)
    s, application = p["store"], p["app"]
    try:
        operator_put(s)
        c = client(application)
        page = c.get("/sign-in/local")

        def gone():
            s.operator_remove("op-two", "op-one")
            if again:
                operator_put(s)
        done = between(monkeypatch, gone)
        length = len(s.installation_record(limit=store.BATCH_MOST))
        refused = c.post("/sign-in/local", data={"form": form_of(page), "name": "op-two@provider",
                                                 "password": PASSWORD})
        assert done and refused.status_code == 403 and escaped(words.SIGN_IN_REFUSED) in refused.text
        assert c.get("/provider").headers["location"] == "/sign-in"
        assert len(s.installation_record(limit=store.BATCH_MOST)) == length
        if again:
            assert typed(client(application), "op-two@provider").status_code == 303   # a sign-in after it is good
    finally:
        s.close()


ENDED = {"password": lambda s, t: s.account_password_set(t, "admin-one", fx.KDF, fx.SALT, fx.SECRET, "b0" * 32,
                                                         web.now(), ("admin-one", lambda n: "a password changed")),
         "role": lambda s, t: s.account_role_set(t, "admin-one", "analyst", web.now(),
                                                 ("other", lambda before, n: "a role changed"), by_hand=True),
         "removal": lambda s, t: s.account_remove(t, "admin-one", web.now(), ("other", lambda said: "removed"))}


@pytest.mark.parametrize("when_", ["before the code is posted", "while the code is judged"])
@pytest.mark.parametrize("how", sorted(ENDED))
def test_a_pending_session_ended_before_its_code_is_answered_in_the_one_words(url, clock, monkeypatch, how, when_):
    """B-2: a password changed, a role changed, an account removed - each ends the pending session: its code, right as
    it is, is answered in the one words of a refused sign-in; no session, no line of a sign-in, never the fault page."""
    got = console(url)
    s, alpha, admin, application = got["store"], got["alpha"], got["admin"], got["app"]
    try:
        key, _spare = turn_on(admin, clock)
        made_again(s, alpha, "other", role="administrator")
        c = client(application)
        assert sign_in(c, "Alpha organisation", "admin-one").headers["location"] == "/sign-in/code"
        page = c.get("/sign-in/code")
        done = []

        def ended():
            done.append(True)
            ENDED[how](s, alpha)
        if when_ == "before the code is posted":
            ended()
        else:
            real = web.Console.code_taken
            monkeypatch.setattr(web.Console, "code_taken", lambda self, *a: (real(self, *a), ended())[0])
        length = len(recorded(s, alpha))
        refused = c.post("/sign-in/code", data={"form": form_of(page), "code": code_now(key)})
        assert done and refused.status_code == 403 and escaped(words.SIGN_IN_REFUSED) in refused.text
        assert c.get("/fleet").headers["location"] == "/sign-in"
        assert words.RECORD_SIGNED_IN not in recorded(s, alpha)[length:]
    finally:
        s.close()


def test_an_operator_s_pending_session_ended_before_its_code_is_answered_in_the_one_words(url, clock, capsys,
                                                                                          monkeypatch):
    p = provider_installation(url, clock, capsys)
    s, application, key = p["store"], p["app"], p["key"]
    try:
        operator_put(s)
        c = client(application)
        assert typed(c, "op-one@provider").headers["location"] == "/sign-in/code"
        page = c.get("/sign-in/code")
        real = web.Console.code_taken
        monkeypatch.setattr(web.Console, "code_taken", lambda self, *a: (
            real(self, *a), s.operator_remove("op-one", "op-two"))[0])
        length = len(s.installation_record(limit=store.BATCH_MOST))
        refused = c.post("/sign-in/code", data={"form": form_of(page), "code": code_now(key)})
        assert refused.status_code == 403 and escaped(words.SIGN_IN_REFUSED) in refused.text
        assert c.get("/provider").headers["location"] == "/sign-in"
        assert len(s.installation_record(limit=store.BATCH_MOST)) == length
    finally:
        s.close()


# --- B-3: whether that way of signing in is still allowed, read again in the making --------------------------------------

def test_a_password_checked_before_single_sign_on_is_turned_on_seats_no_one_but_break_glass(url, clock, provider,
                                                                                            lifted, monkeypatch):
    """B-3 (Q-32): single sign-on turned on between a password's check and its session: a local account that is no
    break-glass one is refused in the one words; the break-glass administrator is taken to its code, with the line and
    the alarm of a break-glass sign-in while it is on, read in the making."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        made_again(s, tenant, "local-one", who="alpha-admin")
        sso_changed(url, tenant, enabled=0)
        assert local(client(application, https=True), "local-one@alpha-organisation", PASSWORD).status_code == 303
        done = between(monkeypatch, lambda: sso_changed(url, tenant, enabled=1))
        c = client(application, https=True)
        length = len(recorded(s, tenant))
        refused = local(c, "local-one@alpha-organisation", PASSWORD)
        assert done and refused.status_code == 403 and notice(refused) == words.SIGN_IN_REFUSED
        assert c.get("/fleet").headers["location"] == "/sign-in" and recorded(s, tenant)[length:] == []
        monkeypatch.undo()
        monkeypatch.setattr(web, "FREE_ATTEMPTS", 60)
        monkeypatch.setattr(web, "now", clock)
        sso_changed(url, tenant, enabled=0)
        between(monkeypatch, lambda: sso_changed(url, tenant, enabled=1))
        glass = local(client(application, https=True), "alpha-admin@alpha-organisation", PASSWORD)
        assert glass.headers["location"] == "/sign-in/code"
        assert recorded(s, tenant)[length:] == [words.sso_local_alarm("alpha-admin")]
        assert [f["detail"] for f in s.findings(tenant, limit=store.BATCH_MOST) if f["kind"] == store.SSO_LOCAL] == [
            words.sso_local_alarm("alpha-admin")]
    finally:
        s.close()


def test_a_password_checked_before_its_break_glass_mark_was_taken_or_a_factor_turned_on_seats_no_one(
        url, clock, provider, lifted, monkeypatch):
    """B-3: while single sign-on is on, the break-glass mark taken away between the check and the session (another
    break-glass administrator left); and, single sign-on off, a second factor turned on between them, so that the
    session made would have been whole without its code: each refused in the one words."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        made_again(s, tenant, "glass-two", who="alpha-admin", role="administrator")
        factor_put(s, application, tenant, "glass-two")
        s.account_way_set(tenant, "glass-two", "break-glass", web.now(), ("alpha-admin", "marked"))
        with monkeypatch.context() as m:
            done = between(m, lambda: s.account_way_set(tenant, "glass-two", "local", web.now(), (
                "alpha-admin", "unmarked")))
            refused = local(client(application, https=True), "glass-two@alpha-organisation", PASSWORD)
        assert done and refused.status_code == 403 and notice(refused) == words.SIGN_IN_REFUSED
        assert not [f for f in s.findings(tenant, limit=store.BATCH_MOST) if f["kind"] == store.SSO_LOCAL]
        sso_changed(url, tenant, enabled=0)
        made_again(s, tenant, "local-one", who="alpha-admin")
        with monkeypatch.context() as m:
            done = between(m, lambda: factor_put(s, application, tenant, "local-one"))
            c = client(application, https=True)
            refused = local(c, "local-one@alpha-organisation", PASSWORD)
        assert done and refused.status_code == 403 and notice(refused) == words.SIGN_IN_REFUSED
        assert c.get("/fleet").headers["location"] == "/sign-in"
        assert local(c, "local-one@alpha-organisation", PASSWORD).headers["location"] == "/sign-in/code"
    finally:
        s.close()


def test_a_break_glass_mark_taken_between_the_password_and_the_code_seats_no_one(url, clock, provider, lifted):
    """B-3, the making's other half: the pending session is made whole only where its way is still allowed."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        made_again(s, tenant, "glass-two", who="alpha-admin", role="administrator")
        factor_put(s, application, tenant, "glass-two")
        s.account_way_set(tenant, "glass-two", "break-glass", web.now(), ("alpha-admin", "marked"))
        c = client(application, https=True)
        assert local(c, "glass-two@alpha-organisation", PASSWORD).headers["location"] == "/sign-in/code"
        s.account_way_set(tenant, "glass-two", "local", web.now(), ("alpha-admin", "unmarked"))
        refused = give_code(c, code_now(TOTP))
        assert refused.status_code == 403 and escaped(words.SIGN_IN_REFUSED) in refused.text
        assert c.get("/fleet").headers["location"] == "/sign-in"
    finally:
        s.close()


@pytest.mark.parametrize("how", ["turned off", "another issuer", "a factor turned on"])
def test_a_return_of_the_provider_whose_way_is_no_longer_allowed_seats_no_one(url, clock, provider, lifted,
                                                                              monkeypatch, how):
    """B-3 on the provider's road: single sign-on turned off, its issuer another, or a second factor turned on for the
    account, between the return's reads and the session - refused in the road's one answer, no session."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        assert signed(application, provider)[1].status_code == 200
        change = {"turned off": lambda: sso_changed(url, tenant, enabled=0),
                  "another issuer": lambda: sso_changed(url, tenant, issuer="https://another-sign-in.example"),
                  "a factor turned on": lambda: factor_put(s, application, tenant, "person")}[how]
        c, query = started(application)
        answer, length = provider.give(query, preferred_username="person@sign-in.example"), len(recorded(s, tenant))
        done = after_read(monkeypatch, s, "account", change)   # its last read before the making
        refused = back(c, answer)
        assert done and refused.status_code == 403 and notice(refused) == words.SSO_ROAD_REFUSED
        assert c.get("/fleet").headers["location"] == "/sign-in"
        assert words.record_sso_signed_in("person@sign-in.example") not in recorded(s, tenant)[length:]
    finally:
        s.close()


# --- B-4: the words where the store itself failed ----------------------------------------------------------------------

def test_the_words_of_an_act_the_store_failed_at_do_not_say_that_nothing_was_changed(url, clock, monkeypatch):
    """B-4 (Q-33): an act taken whose answer was lost (the store failed after its write) - the words say the store
    failed, and where to see whether it was done, which the page then shows; a refusal still says nothing was
    changed."""
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        said = " ".join(words.ACCOUNT_ACT_FAILED.split())
        assert "nothing was changed" not in said and "store failed" in said
        assert "accounts' page" in said and "record" in said
        real = s.account_role_set

        def lost(*args, **kwargs):
            real(*args, **kwargs)
            raise store.Conflict("the database did not take the write now (OperationalError)")
        with monkeypatch.context() as m:
            m.setattr(s, "account_role_set", lost)
            answered = act(admin, clock, "/accounts", act="role", name="person", role="auditor")
        assert answered.status_code == 400 and escaped(words.ACCOUNT_ACT_FAILED) in answered.text
        assert "nothing was changed" not in answered.text and s.account(alpha, "person")["role"] == "auditor"
        before = kept(s, alpha)
        refused = act(admin, clock, "/accounts", act="role", name="person", role="owner")
        assert refused.status_code == 400 and escaped(words.ROLE_WRONG) in refused.text and kept(s, alpha) == before
        for refusal in (words.LAST_ADMINISTRATOR, words.ACCOUNT_NOT_HELD, words.BREAK_GLASS_REFUSED):
            assert "nothing was changed" in " ".join(refusal.split()), refusal
    finally:
        s.close()


# --- B-5: tests alone, and README's words -------------------------------------------------------------------------------

def test_no_break_glass_alarm_is_written_for_a_sign_in_refused_at_its_session_s_making(url, clock, provider, lifted,
                                                                                       monkeypatch):
    """B-5 (T-8): single sign-on on, the break-glass administrator's password changed between its check and its
    session: refused, no line and no finding of a break-glass sign-in; the new password's sign-in has both."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        real = web.password_digest

        def changed():
            salt = secrets.token_hex(web.SALT_BYTES)
            s.account_password_set(tenant, "alpha-admin", web.kdf(), salt, real("another password of the tests", salt),
                                   "a0" * 32, web.now(), ("alpha-admin", lambda n: "a password changed"))
        with monkeypatch.context() as m:
            done = between(m, changed)
            refused = local(client(application, https=True), "alpha-admin@alpha-organisation", PASSWORD)
        glass = lambda: ([w for w in recorded(s, tenant) if w == words.sso_local_alarm("alpha-admin")],  # noqa: E731
                         [f for f in s.findings(tenant, limit=store.BATCH_MOST) if f["kind"] == store.SSO_LOCAL])
        assert done and refused.status_code == 403 and glass() == ([], [])
        seated = local(client(application, https=True), "alpha-admin@alpha-organisation",
                       "another password of the tests")
        assert seated.headers["location"] == "/sign-in/code" and [len(x) for x in glass()] == [1, 1]
    finally:
        s.close()


def test_readme_says_the_operators_are_within_the_reading_again_and_what_is_read():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        readme = " ".join(handle.read().split())
    for said in ("an operator's as an account's", "a sign-in refused writes on no account",
                 "whether that way of signing in is still allowed",
                 "the accounts' page and the record show whether it was"):
        assert said in readme, said
