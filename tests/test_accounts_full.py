"""ADR-0024 (P11.1): the accounts in full - a person's own password changed at /password, an account's role changed by
an administrator, an account removed by an administrator. Decision 12's tests: every refusal with nothing written (the
record's length and the accounts' rows the same), each act's one write (the rows gone or changed, the sessions ended,
the record's line), an operator entered, an account of the provider, the last administrator, a second organisation's
account of the same name untouched by any of the three acts (rule 11), the old password that no longer signs in and the
new one that does, and README's words. In process under starlette's test client, on SQLite and on each database
RAQIB2_TEST_DATABASES names; no real browser, no real identity provider and no real server is measured here."""

import os

import pytest
import server_fixtures as fx
from raqib2.server import store, web, words
from test_server_provider import act, code_now, provider_installation, turn_on
from test_server_web import FACTOR_KEY, PASSWORD, add_account, client, clock, escaped, form_of  # noqa: F401
from test_server_web import fast_digests  # noqa: F401
from test_server_web import sign_in, url  # noqa: F401
from test_sso_console import installation, lifted, notice, person, provider, signed  # noqa: F401
from test_sso_store import setting

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW = "the person's own new password"
WRONG = "not the password at all"


@pytest.fixture(autouse=True)
def refusals(monkeypatch):
    """Refusals on purpose from the test client's one source: its free tries raised, so that each answer holds the
    refusal itself and not the source's wait."""
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 60)


def console(url_):
    """Two organisations of one installation, each holding accounts of the same names (rule 11) - Alpha's two
    administrators and its analyst, Beta's administrator and analyst - and Alpha's first administrator signed in."""
    s = store.make(url_)
    alpha, beta = store.new_tenant_id(), store.new_tenant_id()
    s.tenant_add(alpha, "Alpha organisation", web.now())
    s.tenant_add(beta, "Beta organisation", web.now())
    alpha_held = (("admin-one", "administrator"), ("admin-two", "administrator"), ("person", "analyst"))
    for tenant, held in ((alpha, alpha_held), (beta, (("admin-one", "administrator"), ("person", "analyst")))):
        for name, role in held:
            add_account(s, tenant, name, role)
    application = web.app(s, factor_key=FACTOR_KEY)
    return {"store": s, "alpha": alpha, "beta": beta, "app": application,
            "admin": seated(application, "admin-one")}


def seated(application, name, organisation="Alpha organisation", password=PASSWORD):
    c = client(application)
    assert sign_in(c, organisation, name, password).status_code == 303
    return c


def digest_of_session(c):
    return store.digest_of(c.cookies.get(web.SESSION_COOKIE).partition(".")[2])


def kept(s, tenant):
    """What a refusal leaves as it was: the record's length, and every row of the accounts (but the last step a code
    was taken at, which a guarded act's own code moves), their ways, the enrolment tokens and the reading tokens."""
    accounts = [{k: v for k, v in r.items() if k != "factor_step"} for r in s.copy_rows(tenant, "accounts")]
    return (len(s.record(tenant)), accounts) + tuple(s.copy_rows(tenant, table) for table in (
        "account_ways", "tokens", "read_tokens"))


def factor_on(s, tenant, name):
    """A second factor confirmed at the store, as its page leaves one (a sealed key of the right form)."""
    s.factor_begin(tenant, name, fx.SEALED_KEY, web.now())
    s.factor_confirm(tenant, name, 1, [store.digest_of("spare %d" % n) for n in range(store.SPARE_CODES)], web.now(),
                     (name, words.RECORD_FACTOR_ON))


def removed(role="analyst", way="local", sessions=0, enrolment=0, reading=0, reading_live=0):
    return {"role": role, "way": way, "sessions": sessions, "enrolment": enrolment, "reading": reading,
            "reading_live": reading_live}


# --- decision 3: a role changed ---------------------------------------------------------------------------------------

def test_an_administrator_changes_another_account_s_role_in_one_write_and_its_sessions_end(url, clock):
    got = console(url)
    s, alpha, beta, admin, application = got["store"], got["alpha"], got["beta"], got["admin"], got["app"]
    try:
        one, two = seated(application, "person"), seated(application, "person")
        beta_before = kept(s, beta)
        length = len(s.record(alpha))
        raised = act(admin, clock, "/accounts", act="role", name="person", role="administrator")
        assert raised.status_code == 200 and escaped(words.ROLE_CHANGED) in raised.text
        assert s.account(alpha, "person")["role"] == "administrator"
        lines = s.record(alpha)
        assert len(lines) == length + 1 and (lines[-1]["who"], lines[-1]["what"]) == (
            "admin-one", words.record_role_set("person", "analyst", "administrator", 2))
        for c in (one, two):   # decision 8: a role raised begins at a new sign-in; the session is none at once
            digest = digest_of_session(c)
            assert c.get("/fleet").headers["location"] == "/sign-in" and s.session(alpha, digest) is None
        assert admin.get("/accounts").status_code == 200   # the one that asked is not touched
        again = seated(application, "person")
        assert 'name="act" value="remove"' in again.get("/accounts").text   # an administrator now, with the acts
        length = len(s.record(alpha))
        lowered = act(admin, clock, "/accounts", act="role", name="person", role="auditor")
        assert lowered.status_code == 200 and escaped(words.ROLE_CHANGED) in lowered.text
        assert again.get("/accounts").headers["location"] == "/sign-in"   # a role lowered holds at once
        same = act(admin, clock, "/accounts", act="role", name="person", role="auditor")
        assert same.status_code == 200 and escaped(words.ROLE_SAME) in same.text   # said, and nothing written
        assert [r["what"] for r in s.record(alpha)[length:]] == [words.record_role_set("person", "administrator",
                                                                                       "auditor", 1)]
        assert kept(s, beta) == beta_before and s.account(beta, "person")["role"] == "analyst"   # rule 11
        page = admin.get("/accounts").text   # decision 11: each account's role and way, and the acts
        assert words.ROLES["auditor"] in page and escaped(words.WAYS_SAID["local"]) in page
        assert escaped(words.CHANGE_ROLE) in page and escaped(words.REMOVE_ACCOUNT) in page
    finally:
        s.close()


def test_each_refusal_of_a_role_s_change_is_in_its_own_words_and_writes_nothing(url, clock):
    got = console(url)
    s, alpha, beta, admin, application = got["store"], got["alpha"], got["beta"], got["admin"], got["app"]
    try:
        person(s, alpha, name="by-provider", provider_name="by-provider@sign-in.example")
        before, beta_before = kept(s, alpha), kept(s, beta)
        for data, said, status in (
                (dict(name="admin-one", role="analyst"), words.ROLE_SELF, 400),
                (dict(name="by-provider", role="auditor"), words.ROLE_BY_PROVIDER, 400),
                (dict(name="not-held", role="auditor"), words.ACCOUNT_NOT_HELD, 400),
                (dict(name="person", role="owner"), words.ROLE_WRONG, 400),
                (dict(name="person", role="auditor", mine=WRONG), words.OWN_PASSWORD_WRONG, 403)):
            refused = act(admin, clock, "/accounts", act="role", **data)
            assert refused.status_code == status and escaped(said) in refused.text, data
            assert kept(s, alpha) == before, data
        for role in ("analyst", "auditor"):   # its own entry of CAN: an administrator's alone
            add_account(s, alpha, "the-" + role, role, "admin-one")
            c = seated(application, "the-" + role)
            before = kept(s, alpha)
            page = c.get("/accounts")
            assert 'name="act" value="role"' not in page.text and 'name="act" value="remove"' not in page.text
            for data in (dict(act="role", name="person", role="administrator"),
                         dict(act="remove", name="person", again_name="person")):
                assert c.post("/accounts", data=dict(data, form=form_of(page), mine=PASSWORD)).status_code == 403
            assert kept(s, alpha) == before
        assert kept(s, beta) == beta_before
    finally:
        s.close()


# --- decisions 4 to 7: an account removed -----------------------------------------------------------------------------

def test_an_administrator_removes_another_account_in_one_write_and_its_name_may_be_made_again(url, clock):
    got = console(url)
    s, alpha, beta, admin, application = got["store"], got["alpha"], got["beta"], got["admin"], got["app"]
    try:
        gone = seated(application, "person")
        digest = digest_of_session(gone)
        factor_on(s, alpha, "person")
        t = web.now()
        ends = web.written(web.seconds(t) + 3600)
        tokens = [store.digest_of("person token %d" % n) for n in range(3)]
        for n, token in enumerate(tokens):
            s.token_add(alpha, token, ends, 1, t, ("person" if n < 2 else "admin-one", "an enrolment token made"))
        s.token_withdraw(alpha, tokens[1], t, ("person", "an enrolment token withdrawn"))   # ended before: as it was
        read_ends = web.written(web.seconds(t) + 86400)
        for n, maker in enumerate(("person", "person", "admin-one")):
            s.read_token_add(alpha, "%032x" % (n + 1), store.digest_of("reader %d" % n), "reader %d" % n, maker, t,
                             read_ends, ["alarms"], None, (maker, "a reading token made"))
        number = s.case_make(alpha, "the person's case", t, "person", lambda n: "a case made")
        record, beta_before = s.record(alpha), kept(s, beta)
        done = act(admin, clock, "/accounts", act="remove", name="person", again_name="person", reading="on",
                   reading_box="on")
        said = removed(sessions=1, enrolment=1, reading=2)
        assert done.status_code == 200 and escaped(words.removed_said(said)) in done.text
        assert s.account(alpha, "person") is None and "person" not in [r["name"] for r in s.accounts(alpha)]
        assert store.name_key("person") not in [r["account_key"] for r in s.copy_rows(alpha, "account_ways")]
        lines = s.record(alpha)
        assert lines[:len(record)] == record and len(lines) == len(record) + 1   # never removed, never rewritten
        ended = dict(said, ended=[("reader 0", "%032x" % 1), ("reader 1", "%032x" % 2)])   # ADR-0024 A-7: named
        assert (lines[-1]["who"], lines[-1]["what"]) == ("admin-one", words.record_account_removed("person", ended))
        assert gone.get("/fleet").headers["location"] == "/sign-in" and s.session(alpha, digest) is None
        held = {r["digest"]: r for r in s.copy_rows(alpha, "tokens")}
        assert held[tokens[0]]["withdrawn"] is not None and held[tokens[1]]["withdrawn"] == t
        assert held[tokens[2]]["withdrawn"] is None   # another's: untouched
        reads = {r["id"]: r for r in s.copy_rows(alpha, "read_tokens")}
        for n in (1, 2):
            assert (reads["%032x" % n]["ender"], reads["%032x" % n]["end_how"]) == ("admin-one", store.READ_ENDED)
            assert reads["%032x" % n]["ended"] is not None and reads["%032x" % n]["maker"] == "person"
        assert reads["%032x" % 3]["ended"] is None
        assert s.case(alpha, number)["maker"] == "person"   # what it made stays, its name as text
        assert kept(s, beta) == beta_before and s.account(beta, "person") is not None   # rule 11
        made = act(admin, clock, "/accounts", name="person", role="auditor", password=NEW, again=NEW)
        assert made.status_code == 200 and escaped(words.ACCOUNT_ADDED) in made.text   # decision 7: made again
        anew = s.account(alpha, "person")
        assert anew["factor_key"] is None and anew["salt"] != "0f" * web.SALT_BYTES and anew["role"] == "auditor"
        assert s.account_way(alpha, "person")["way"] == "local" and s.session(alpha, digest) is None
        assert gone.get("/fleet").headers["location"] == "/sign-in"   # the old session is gone, not hidden
        assert [r["what"] for r in s.record(alpha)][-2:] == [words.record_account_removed("person", ended),
                                                             words.record_account_added("person", "auditor")]
        assert seated(application, "person", password=NEW).get("/fleet").status_code == 200
    finally:
        s.close()


def test_the_reading_tokens_it_made_stay_live_where_the_box_is_taken_off_and_both_answers_count_them(url, clock):
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        add_account(s, alpha, "person-two", "analyst", "admin-one")
        t = web.now()
        for n, maker in enumerate(("person", "person", "person-two")):
            s.read_token_add(alpha, "%032x" % (n + 1), store.digest_of("reader %d" % n), "reader %d" % n, maker, t,
                             web.written(web.seconds(t) + 86400), ["alarms"], None, (maker, "a reading token made"))
        done = act(admin, clock, "/accounts", act="remove", name="person", again_name="person", reading_box="on")
        said = removed(reading_live=2)
        assert done.status_code == 200 and escaped(words.removed_said(said)) in done.text
        assert s.record(alpha)[-1]["what"] == words.record_account_removed("person", said)
        assert [r["ended"] for r in s.copy_rows(alpha, "read_tokens")] == [None, None, None]
        done = act(admin, clock, "/accounts", act="remove", name="person-two", again_name="person-two")
        said = removed(reading=1)   # the box's mark not sent: the careful side, ended
        assert escaped(words.removed_said(said)) in done.text
        assert [r["ended"] is None for r in s.copy_rows(alpha, "read_tokens")] == [True, True, False]
    finally:
        s.close()


def test_each_refusal_of_a_removal_is_in_its_own_words_and_writes_nothing(url, clock):
    got = console(url)
    s, alpha, beta, admin = got["store"], got["alpha"], got["beta"], got["admin"]
    try:
        live = seated(got["app"], "person")
        before, beta_before = kept(s, alpha), kept(s, beta)
        for data, said, status in (
                (dict(name="admin-one", again_name="admin-one"), words.REMOVE_SELF, 400),
                (dict(name="person", again_name="Person"), words.REMOVE_NAME_DIFFERS, 400),
                (dict(name="person"), words.REMOVE_NAME_DIFFERS, 400),
                (dict(name="not-held", again_name="not-held"), words.ACCOUNT_NOT_HELD, 400),
                (dict(name="person", again_name="person", mine=WRONG), words.OWN_PASSWORD_WRONG, 403)):
            refused = act(admin, clock, "/accounts", act="remove", **data)
            assert refused.status_code == status and escaped(said) in refused.text, data
            assert kept(s, alpha) == before, data
        assert live.get("/fleet").status_code == 200 and kept(s, beta) == beta_before
    finally:
        s.close()


def test_the_last_break_glass_administrator_is_neither_lowered_nor_removed_while_single_sign_on_is_on(url, clock):
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        factor_on(s, alpha, "admin-two")
        s.account_way_set(alpha, "admin-two", "break-glass", web.now(), ("admin-one", "marked"))
        s.sso_set(alpha, setting(enabled=True), web.now(), ("admin-one", "on"), keep=digest_of_session(admin))
        before = kept(s, alpha)
        for data in (dict(act="role", name="admin-two", role="analyst"),
                     dict(act="remove", name="admin-two", again_name="admin-two")):
            refused = act(admin, clock, "/accounts", **data)
            assert refused.status_code == 400 and escaped(words.BREAK_GLASS_REFUSED) in refused.text, data
            assert kept(s, alpha) == before, data
    finally:
        s.close()


def test_an_operator_entered_as_administrator_acts_under_its_own_name_and_never_leaves_no_administrator(url, clock,
                                                                                                    capsys):
    p = provider_installation(url, clock, capsys)
    s, op, key = p["store"], p["op"], p["key"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        add_account(s, alpha, "alpha-two", "analyst", "alpha-admin")
        inside = act(op, clock, "/provider", key, act="enter", role="administrator", tenant=alpha,
                     reason="the customer's ticket 7")
        assert inside.headers["location"] == "/overview"
        assert 'href="/password"' not in op.get("/fleet").text   # an operator's own password: not in this task
        assert op.get("/password").status_code == 404
        before = kept(s, alpha)
        for data in (dict(act="role", name="alpha-admin", role="analyst"),
                     dict(act="remove", name="alpha-admin", again_name="alpha-admin")):
            refused = act(op, clock, "/accounts", key, **data)
            assert refused.status_code == 400 and escaped(words.LAST_ADMINISTRATOR) in refused.text, data
            assert kept(s, alpha) == before, data
        raised = act(op, clock, "/accounts", key, act="role", name="alpha-two", role="administrator")
        assert raised.status_code == 200 and escaped(words.ROLE_CHANGED) in raised.text
        first = client(p["app"])
        assert fx.signed_in(first, "alpha-admin@alpha-organisation", PASSWORD).status_code == 303
        lowered = act(op, clock, "/accounts", key, act="role", name="alpha-admin", role="auditor")
        assert lowered.status_code == 200   # another administrator is held now
        assert first.get("/fleet").headers["location"] == "/sign-in"
        again = client(p["app"])
        assert fx.signed_in(again, "alpha-admin@alpha-organisation", PASSWORD).status_code == 303
        said = removed(role="auditor", sessions=1)
        gone = act(op, clock, "/accounts", key, act="remove", name="alpha-admin", again_name="alpha-admin")
        assert gone.status_code == 200 and escaped(words.removed_said(said)) in gone.text
        lines = [(r["who"], r["what"]) for r in s.record(alpha)]
        for line in (words.record_role_set("alpha-two", "analyst", "administrator", 0),
                     words.record_role_set("alpha-admin", "administrator", "auditor", 1),
                     words.record_account_removed("alpha-admin", said)):
            assert ("op-one@provider", line) in lines, line
        assert s.account(alpha, "alpha-admin") is None and again.get("/fleet").headers["location"] == "/sign-in"
    finally:
        s.close()


# --- decision 2: one's own password -----------------------------------------------------------------------------------

def test_a_person_changes_its_own_password_every_other_session_ends_and_the_old_one_no_longer_signs_in(url, clock):
    got = console(url)
    s, alpha, beta, application = got["store"], got["alpha"], got["beta"], got["app"]
    try:
        me, other = seated(application, "person"), seated(application, "person")
        for path in ("/fleet", "/accounts", "/record", "/second-factor"):   # decision 11: every page links to it
            assert 'href="/password"' in me.get(path).text, path
        page = me.get("/password")
        assert page.status_code == 200 and escaped(words.PASSWORD_INTRO) in page.text
        assert escaped(words.PASSWORD_ENDS) in page.text   # ADR-0029 C-2: a sentence of its own, in sight
        beta_before, held, length = kept(s, beta), s.account(alpha, "person"), len(s.record(alpha))
        for data, said, status in (
                (dict(mine=WRONG, password=NEW, again=NEW), words.OWN_PASSWORD_WRONG, 403),
                (dict(password=PASSWORD, again=PASSWORD), words.PASSWORD_SAME, 400),
                (dict(password="short", again="short"), words.password_short(web.PASSWORD_LEAST), 400),
                (dict(password=NEW, again=NEW + "."), words.PASSWORDS_DIFFER, 400)):
            refused = act(me, clock, "/password", **data)
            assert refused.status_code == status and escaped(said) in refused.text, data
            assert s.account(alpha, "person") == held and len(s.record(alpha)) == length, data
        assert other.get("/fleet").status_code == 200
        done = act(me, clock, "/password", password=NEW, again=NEW)
        assert done.status_code == 200 and escaped(words.PASSWORD_CHANGED) in done.text
        changed = s.account(alpha, "person")
        assert changed["salt"] != held["salt"] and changed["digest"] != held["digest"] and changed["kdf"] == web.kdf()
        lines = s.record(alpha)
        assert len(lines) == length + 1 and (lines[-1]["who"], lines[-1]["what"]) == (
            "person", words.record_password_changed("person", 1))
        assert PASSWORD not in lines[-1]["line"] and NEW not in lines[-1]["line"]   # never either password
        assert me.get("/fleet").status_code == 200   # the one that asked is kept
        assert other.get("/fleet").headers["location"] == "/sign-in"   # every other is ended
        assert kept(s, beta) == beta_before and s.account(beta, "person")["digest"] == held["digest"]   # rule 11
        assert sign_in(client(application), "Alpha organisation", "person").status_code == 403
        assert sign_in(client(application), "Alpha organisation", "person", NEW).status_code == 303
        assert sign_in(client(application), "Beta organisation", "person").status_code == 303
    finally:
        s.close()



def test_the_password_page_asks_the_code_where_the_second_factor_is_on_and_is_counted_and_slowed_as_a_sign_in(
        url, clock, monkeypatch):
    got = console(url)
    s, alpha, application = got["store"], got["alpha"], got["app"]
    try:
        me = seated(application, "person")
        key, _spare = turn_on(me, clock)
        held, length = s.account(alpha, "person"), len(s.record(alpha))
        refused = act(me, clock, "/password", password=NEW, again=NEW)   # the right password, and no code
        assert refused.status_code == 403 and escaped(words.OWN_PASSWORD_WRONG) in refused.text
        assert s.account(alpha, "person")["digest"] == held["digest"] and len(s.record(alpha)) == length
        done = act(me, clock, "/password", key, password=NEW, again=NEW)
        assert done.status_code == 200 and escaped(words.PASSWORD_CHANGED) in done.text
        monkeypatch.setattr(web, "FREE_ATTEMPTS", 2)
        held, length = s.account(alpha, "person"), len(s.record(alpha))
        page = me.get("/password")   # the clock still: the wait a count asks has not run out

        def post(mine):
            return me.post("/password", data={"form": form_of(page), "mine": mine, "code": code_now(key),
                                              "password": PASSWORD + "!", "again": PASSWORD + "!"}).status_code
        answers = [post(WRONG) for _ in range(3)]
        assert answers[0] == 403 and set(answers) <= {403, 429} and answers[-1] == 429, answers
        assert post(NEW) == 429   # counted under the account's own key, as a sign-in is: the right one waits too
        assert s.account(alpha, "person")["digest"] == held["digest"] and len(s.record(alpha)) == length
    finally:
        s.close()


# --- an account of the provider (decisions 2, 3, 5, 7) ----------------------------------------------------------------

def test_an_account_of_the_provider_holds_no_password_here_its_role_is_the_provider_s_and_removed_it_is_never_made(
        url, clock, provider, lifted):
    got = installation(url, clock, provider)
    s, tenant, application, admin, key = got["store"], got["tenant"], got["app"], got["admin"], got["key"]
    try:
        person(s, tenant)
        c, back = signed(application, provider)
        assert back.status_code == 200 and c.get("/fleet").status_code == 200
        assert 'href="/password"' not in c.get("/fleet").text
        page = c.get("/password")
        assert page.status_code == 200 and escaped(words.PASSWORD_BY_PROVIDER) in page.text
        assert 'name="again"' not in page.text
        before = kept(s, tenant)
        refused = c.post("/password", data={"form": form_of(page), "password": NEW, "again": NEW})
        assert refused.status_code == 400 and escaped(words.PASSWORD_BY_PROVIDER) in refused.text
        assert kept(s, tenant) == before
        role = act(admin, clock, "/accounts", key, act="role", name="person", role="auditor")
        assert role.status_code == 400 and escaped(words.ROLE_BY_PROVIDER) in role.text and kept(s, tenant) == before
        assert "accounts.role" in web.FRESH_ACTS and "accounts.remove" in web.FRESH_ACTS   # guarded by a fresh sign-in
        done = act(admin, clock, "/accounts", key, act="remove", name="person", again_name="person")
        said = removed(way="provider", sessions=1)
        assert done.status_code == 200 and escaped(words.removed_said(said)) in done.text
        assert s.account_by_provider_name(tenant, "person@sign-in.example") is None
        assert s.account_way(tenant, "person")["way"] == "local"   # its way and its tie to the provider: no row
        assert c.get("/fleet").headers["location"] == "/sign-in"
        _c, nobody = signed(application, provider)   # decision 7: refused as one never made
        assert nobody.status_code == 403 and notice(nobody) == words.SSO_NO_ACCOUNT
    finally:
        s.close()


# --- decisions 3, 5, 8: the store's acts ------------------------------------------------------------------------------

def test_the_store_reads_the_account_under_the_lock_and_writes_each_act_all_or_nothing(url):
    s = store.make(url)
    try:
        t = store.new_tenant_id()
        s.tenant_add(t, "Alpha organisation", fx.at(0))
        for name, role in (("admin", "administrator"), ("person", "analyst")):
            s.account_add(t, name, role, fx.KDF, fx.SALT, fx.SECRET, fx.at(1), ("maker", "made " + name))
        for n in range(2):
            s.session_add(t, "a%d" % n * 32, "person", "form-%d" % n, fx.at(2), fx.at(0), fx.at(0))
        role = ("admin", lambda before, ended: "role from %s, %d ended" % (before, ended))
        length = len(s.record(t))
        with pytest.raises(store.LastAdministrator):
            s.account_role_set(t, "admin", "analyst", fx.at(3), ("op@provider", role[1]), by_hand=True)
        with pytest.raises(store.LastAdministrator):
            s.account_remove(t, "admin", fx.at(3), ("op@provider", lambda said: "removed"))
        for call in (lambda: s.account_remove(t, "nobody", fx.at(3), ("admin", lambda said: "removed")),
                     lambda: s.account_role_set(t, "nobody", "auditor", fx.at(3), role, by_hand=True),
                     lambda: s.account_password_set(t, "nobody", fx.KDF, "cd" * 16, "ef" * 32, "a0" * 32, fx.at(3),
                                                    ("nobody", lambda ended: "changed"))):
            with pytest.raises(store.Unknown):
                call()
        assert len(s.record(t)) == length and s.account(t, "admin")["role"] == "administrator"
        assert s.account_role_set(t, "person", "auditor", fx.at(4), role, by_hand=True) == "analyst"
        assert s.session(t, "a0" * 32) is None and s.session(t, "a1" * 32) is None
        assert s.record(t)[-1]["what"] == "role from analyst, 2 ended"
        assert s.account_role_set(t, "person", "auditor", fx.at(4), role, by_hand=True) is None
        assert len(s.record(t)) == length + 1   # the same role: nothing written
        for n in range(2, 4):
            s.session_add(t, "a%d" % n * 32, "person", "form-%d" % n, fx.at(5), fx.at(0), fx.at(0))
        assert s.account_password_set(t, "person", fx.KDF, "cd" * 16, "ef" * 32, "a2" * 32, fx.at(5),
                                      ("person", lambda ended: "own password, %d ended" % ended)) == 1
        assert s.session(t, "a2" * 32) is not None and s.session(t, "a3" * 32) is None
        assert (s.account(t, "person")["salt"], s.account(t, "person")["digest"]) == ("cd" * 16, "ef" * 32)
        assert s.account_remove(t, "person", fx.at(6), ("admin", lambda said: "removed %(sessions)d" % said)) == (
            removed(role="auditor", sessions=1))
        assert s.record(t)[-1]["what"] == "removed 1" and s.session(t, "a2" * 32) is None
        s.account_add_provider(t, "p", "analyst", "p@sign-in.example", fx.KDF, fx.SALT, fx.SECRET, fx.at(7),
                               ("admin", "made"))
        length = len(s.record(t))
        with pytest.raises(store.ByProvider):
            s.account_role_set(t, "p", "auditor", fx.at(8), role, by_hand=True)
        with pytest.raises(store.ByProvider):
            s.account_password_set(t, "p", fx.KDF, "cd" * 16, "ef" * 32, "a0" * 32, fx.at(8), ("p", lambda n: "x"))
        assert len(s.record(t)) == length
        assert s.account_role_set(t, "p", "auditor", fx.at(8), ("sign-in", "by the claim")) == "analyst"   # as built
    finally:
        s.close()


def test_the_sessions_an_act_ends_take_their_fresh_marks_and_starts_with_them_and_the_one_kept_keeps_its_own(url):
    s = store.make(url)
    try:
        t = store.new_tenant_id()
        s.tenant_add(t, "Alpha organisation", fx.at(0))
        for name, role in (("admin", "administrator"), ("person", "analyst")):
            s.account_add(t, name, role, fx.KDF, fx.SALT, fx.SECRET, fx.at(1), ("maker", "made " + name))
        mine, other = "b0" * 32, "b1" * 32
        for n, session in enumerate((mine, other)):
            s.session_add(t, session, "person", "form-%d" % n, fx.at(2), fx.at(0), fx.at(0))
            s.sso_fresh_add(t, session, "accounts.add", fx.at(2), ("person", "a fresh sign-in"))
        start, state, nonce = "c0" * 32, "c1" * 32, "c2" * 32
        s.sso_pending_add(t, start, "fresh", state, nonce, fx.at(2), act="accounts.add", session=other)
        s.account_password_set(t, "person", fx.KDF, "cd" * 16, "ef" * 32, mine, fx.at(3), ("person", lambda n: "x"))
        assert s.sso_pending_take(t, start, fx.at(3)) is None   # the start of a session ended: gone with it
        assert s.sso_fresh_spend(t, other, "accounts.add", fx.at(3)) is False
        assert s.sso_fresh_spend(t, mine, "accounts.add", fx.at(3)) is True   # the one that asked keeps its own
        s.sso_fresh_add(t, mine, "accounts.add", fx.at(4), ("person", "a fresh sign-in"))
        s.sso_pending_add(t, start, "fresh", state, nonce, fx.at(4), act="accounts.add", session=mine)
        s.account_remove(t, "person", fx.at(5), ("admin", lambda said: "removed"))
        assert s.sso_pending_take(t, start, fx.at(5)) is None
        assert s.sso_fresh_spend(t, mine, "accounts.add", fx.at(5)) is False
    finally:
        s.close()


def test_in_one_store_of_every_organisation_each_act_writes_its_own_organisation_s_rows_alone(url):
    """Rule 11 at each statement: the form held before the split (every organisation in one store, ADR-0023) - the
    three acts on the first organisation's accounts leave the second's, of the same names and the same sessions'
    digests, as they were."""
    with fx.single(url) as s:
        a, b = store.new_tenant_id(), store.new_tenant_id()
        late = fx.at(0, 59)
        for n, t in enumerate((a, b)):
            s.tenant_add(t, "Organisation %d" % n, fx.at(0))
            for name, role in (("admin", "administrator"), ("person", "analyst"), ("other", "analyst")):
                s.account_add(t, name, role, fx.KDF, fx.SALT, fx.SECRET, fx.at(1), ("maker", "made " + name))
            for m, name in enumerate(("person", "person", "other")):
                s.session_add(t, "e%d" % m * 32, name, "form-%d" % m, fx.at(2), fx.at(0), fx.at(0))
            s.token_add(t, store.digest_of("token %d" % n), late, 1, fx.at(2), ("person", "an enrolment token made"))
            s.read_token_add(t, "%032x" % (n + 1), store.digest_of("reader %d" % n), "reader", "person", fx.at(2),
                             late, ["alarms"], None, ("person", "a reading token made"))

        def held(t):
            return (s.record(t), [s.session(t, "e%d" % m * 32) for m in range(3)]) + tuple(
                s.copy_rows(t, table) for table in ("accounts", "account_ways", "tokens", "read_tokens"))
        before = held(b)
        assert s.account_role_set(a, "other", "auditor", fx.at(3), ("admin", lambda r, n: "role"), by_hand=True)
        assert s.account_password_set(a, "person", fx.KDF, "cd" * 16, "ef" * 32, "e0" * 32, fx.at(4),
                                      ("person", lambda n: "password")) == 1
        assert s.account_remove(a, "person", fx.at(5), ("admin", lambda said: "removed")) == removed(
            sessions=1, enrolment=1, reading=1)
        assert held(b) == before and s.account(a, "person") is None and s.account(b, "other")["role"] == "analyst"


def test_a_store_that_is_not_served_serves_none_of_the_three_acts(url, clock, monkeypatch):
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        before = kept(s, alpha)

        def refused(*args, **kwargs):
            raise store.NotServed("not served")
        for name in ("account_role_set", "account_remove", "account_password_set"):
            monkeypatch.setattr(type(s), name, refused)
        for path, data in (("/accounts", dict(act="role", name="person", role="auditor")),
                           ("/accounts", dict(act="remove", name="person", again_name="person")),
                           ("/password", dict(password=NEW, again=NEW))):
            assert act(admin, clock, path, **data).status_code == 503, data
        assert kept(s, alpha) == before
    finally:
        s.close()


# --- decision 9 and 12: README ----------------------------------------------------------------------------------------

def test_readme_says_the_three_acts_and_the_four_things_not_built():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        text = handle.read()
    part = text[text.index("## The accounts in full (ADR-0024"):]
    part = " ".join(part[:part.index("\n## ", 1)].split())
    for said in ("`/password`", "changes its own password", "changes another account's role",
                 "removes another account", "Not built", "sets another account's password",
                 "changed at the first sign-in", "history of old passwords", "switched off and kept"):
        assert said in part, said
