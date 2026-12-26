"""ADR-0024 Amendment D (P12.4): words, lines and alarms where a write's answer is lost or a later write fails. The
first run's making and its code's closing go together, and an answer lost is said as not known (D-1); the Installation
page's line whose write is not known to be taken (D-2); no line of a wrong code from a console that holds no key (D-4);
a sign-in through the provider whose one write is not answered, said in the journal (D-5); the password's road - its
lines and its alarm in the session's own write (D-6); the alarm of a first binding where the claims make the
administrator (D-7); a store's failure on the fresh sign-in's road, never said as "no role" (D-8); a second factor whose
confirming is not answered (D-9); and the order of the lines beside an operator's earlier session (D-11). In process
under starlette's test client, on SQLite and on each database RAQIB2_TEST_DATABASES names. A commit whose answer is lost
is made by the driver's own call: the commit done, or not, and then its failure; no two acts truly at once are
measured, and no real browser."""

import logging
import os
import secrets

import pytest
import server_fixtures as fx
from raqib2.server import installation as settings_of
from raqib2.server import store, web, words
from test_accounts_full import console
from test_accounts_p112 import journal
from test_accounts_p122 import ROLES, factor_put, operator_put, recorded
from test_accounts_p123 import NOTHING, bound, commit_lost, failing, flat
from test_installation import Made, acted, single
from test_server_provider import act, code_now, give_code, provider_installation, turn_on, typed
from test_server_web import FACTOR_KEY, PASSWORD, client, clock, escaped, first_run, form_of, made  # noqa: F401
from test_server_web import fast_digests  # noqa: F401
from test_server_web import sign_in, url  # noqa: F401
from test_sso_console import back, fresh, installation, lifted, local, notice, person, provider, signed  # noqa: F401
from test_sso_console import organisation, started

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DONE = pytest.mark.parametrize("done", [True, False], ids=["the commit done", "the commit not done"])
JOURNAL = "raqib2.server.web"


@pytest.fixture(autouse=True)
def refusals(monkeypatch):
    """Refusals on purpose from the test client's one source: its free tries raised."""
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 60)


def lost_at(monkeypatch, s, method, own, done):
    """The commit of the write that method makes fails at the commit itself, once - in the store own() gives: done, the
    database took it and its answer was lost; else it was not taken. Every commit before and after it is the
    database's own."""
    real, raised = getattr(s, method), []

    def lost(*args, **kwargs):
        if not raised:
            raised.append(commit_lost(monkeypatch, own(), done))
        return real(*args, **kwargs)
    monkeypatch.setattr(s, method, lost)
    return raised


def later_writes_fail(monkeypatch, s):
    """Every write that came after a session's making fails: a line, a finding, the counts passed."""
    for method in ("record_add", "console_finding", "installation_record_add", "attempt_passed"):
        monkeypatch.setattr(s, method, failing)


def alarms_of(s, tenant, kind):
    return [f["detail"] for f in s.findings(tenant, limit=store.BATCH_MOST) if f["kind"] == kind]


def own_lines(s):
    return [r["what"] for r in s.installation_record(limit=store.BATCH_MOST)]


# --- D-6: the lines and the alarm of a sign-in by password are of its session's own write -----------------------------

def test_a_sign_in_by_password_stands_with_its_line_whatever_a_later_write_does(url, clock, monkeypatch, caplog):
    """D-6: the session and its line are one write; the counts that cannot be passed after it refuse nothing, and are a
    line of the journal by their kind, naming no customer and no account."""
    got = console(url)
    s, alpha, application = got["store"], got["alpha"], got["app"]
    try:
        length, c = len(recorded(s, alpha)), client(application)
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            later_writes_fail(m, s)
            seated = sign_in(c, "Alpha organisation", "person")
        assert seated.status_code == 303 and seated.headers["location"] == "/overview"
        assert c.get("/fleet").status_code == 200 and recorded(s, alpha)[length:] == [words.RECORD_SIGNED_IN]
        assert s.record_check(alpha) == []
        lines = journal(caplog)
        assert lines.count(words.LOG_SIGN_IN_COUNTS_NOT_PASSED % "StoreError") == 1, lines
        assert not any(w in line for line in lines for w in (alpha, "Alpha", "person")), lines
        sign_in(client(application), "Alpha organisation", "person")   # undisturbed: the same one line, once
        assert recorded(s, alpha)[length:] == [words.RECORD_SIGNED_IN] * 2
    finally:
        s.close()


def test_a_sign_in_whose_line_cannot_be_written_makes_no_session(url, clock, monkeypatch):
    """D-6, one write, all or none: no session stands without its line; the next sign-in has both."""
    got = console(url)
    s, alpha, application = got["store"], got["alpha"], got["app"]
    try:
        length, c = len(recorded(s, alpha)), client(application)
        with monkeypatch.context() as m:
            m.setattr(store.Store, "_record_entry", staticmethod(failing))
            assert sign_in(c, "Alpha organisation", "person").status_code == 500
        assert c.get("/fleet").headers["location"] == "/sign-in" and recorded(s, alpha)[length:] == []
        assert s.sessions_end(alpha, "person") == 0
        assert sign_in(c, "Alpha organisation", "person").status_code == 303
        assert recorded(s, alpha)[length:] == [words.RECORD_SIGNED_IN]
    finally:
        s.close()


def test_a_break_glass_sign_in_s_line_and_alarm_are_not_lost_by_a_later_write_that_fails(url, clock, provider, lifted,
                                                                                         monkeypatch):
    """D-6 (Q-8): single sign-on on, the break-glass password given right: its line and its alarm stand with its pending
    session though every later write fails; and where the alarm itself cannot be written nobody is seated."""
    got = installation(url, clock, provider)
    s, tenant, application, key = got["store"], got["tenant"], got["app"], got["key"]
    said = words.sso_local_alarm("alpha-admin")
    try:
        length, c = len(recorded(s, tenant)), client(application, https=True)
        with monkeypatch.context() as m:
            m.setattr(store.Store, "_finding", staticmethod(failing))
            assert local(c, "alpha-admin@alpha-organisation", PASSWORD).status_code == 500
        assert c.get("/sign-in/code").headers["location"] == "/sign-in"
        assert alarms_of(s, tenant, store.SSO_LOCAL) == [] and recorded(s, tenant)[length:] == []
        with monkeypatch.context() as m:
            later_writes_fail(m, s)
            pending = local(c, "alpha-admin@alpha-organisation", PASSWORD)
        assert pending.status_code == 303 and pending.headers["location"] == "/sign-in/code"
        assert alarms_of(s, tenant, store.SSO_LOCAL) == [said] and recorded(s, tenant)[length:] == [said]
        (alarm,) = [f for f in s.findings(tenant, limit=store.BATCH_MOST) if f["kind"] == store.SSO_LOCAL]
        assert alarm["alarm"] == 1 and s.findings_check(tenant) == [] and s.record_check(tenant) == []
        with monkeypatch.context() as m:   # its code, the later writes failing too
            later_writes_fail(m, s)
            whole = give_code(c, code_now(key))
        assert whole.headers["location"] == "/overview" and c.get("/fleet").status_code == 200
        assert recorded(s, tenant)[length:] == [said, words.RECORD_SIGNED_IN]
        assert alarms_of(s, tenant, store.SSO_LOCAL) == [said]
    finally:
        s.close()


def test_the_line_of_a_sign_in_by_its_code_is_of_the_write_that_makes_the_session_whole(url, clock, monkeypatch):
    """D-6: the second factor on - the session made whole and its line are one write; where the line cannot be written
    the session waits for its code still, and the next code makes it whole."""
    got = console(url)
    s, alpha, admin, application = got["store"], got["alpha"], got["admin"], got["app"]
    try:
        key, _spare = turn_on(admin, clock)
        length, c = len(recorded(s, alpha)), client(application)
        assert sign_in(c, "Alpha organisation", "admin-one").headers["location"] == "/sign-in/code"
        assert recorded(s, alpha)[length:] == []   # the password alone is no sign-in
        with monkeypatch.context() as m:
            m.setattr(store.Store, "_record_entry", staticmethod(failing))
            assert give_code(c, code_now(key)).status_code == 500
        assert recorded(s, alpha)[length:] == [] and c.get("/fleet").headers["location"] == "/sign-in"
        clock.t += web.STEP
        with monkeypatch.context() as m:
            later_writes_fail(m, s)
            whole = give_code(c, code_now(key))
        assert whole.status_code == 303 and whole.headers["location"] == "/overview"
        assert c.get("/fleet").status_code == 200 and recorded(s, alpha)[length:] == [words.RECORD_SIGNED_IN]
    finally:
        s.close()


def test_an_operator_s_sign_in_and_its_line_are_one_write_with_its_code_and_without(url, clock, capsys, monkeypatch):
    p = provider_installation(url, clock, capsys)
    s, application, key = p["store"], p["app"], p["key"]
    try:
        operator_put(s)
        for name, code in (("op-two", None), ("op-one", key)):
            length, c = len(own_lines(s)), client(application)
            with monkeypatch.context() as m:
                m.setattr(store.Directory, "_installation_entry", failing)
                assert typed(c, name + "@provider").status_code == (500 if code is None else 303), name
                if code is not None:
                    assert give_code(c, code_now(code)).status_code == 500
                    clock.t += web.STEP
            assert own_lines(s)[length:] == [] and c.get("/provider").headers["location"] == "/sign-in", name
            with monkeypatch.context() as m:
                later_writes_fail(m, s)
                seated = typed(c, name + "@provider")
                if code is not None:
                    assert seated.headers["location"] == "/sign-in/code"
                    seated = give_code(c, code_now(code))
            assert seated.status_code == 303 and seated.headers["location"] == "/provider", name
            assert c.get("/provider").headers.get("location") != "/sign-in"
            assert own_lines(s)[length:] == [words.RECORD_SIGNED_IN], name
        assert s.installation_record_check() == []
    finally:
        s.close()


# --- D-7: the alarm of a first binding where the claims make the administrator ----------------------------------------

@pytest.mark.parametrize("role,groups,alarms", [
    ("analyst", ["raqib-admins"], 1), ("administrator", ["raqib-admins"], 1), ("administrator", ["raqib-analysts"], 1),
    ("auditor", ["raqib-analysts"], 0), ("administrator", None, 1), ("analyst", None, 0)])
def test_a_first_binding_that_ends_as_an_administrator_s_raises_the_alarm_once(url, clock, provider, lifted, role,
                                                                               groups, alarms):
    """D-7 (Q-9): an account made with a lower role and made an administrator by the claims of its very first sign-in is
    an administrator bound, as one that was one before; a role that ends lower and began lower raises none; a later
    sign-in is no first binding."""
    got = installation(url, clock, provider, **ROLES)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        if groups is None:   # no claim that gives roles
            fx.tamper(url, lambda st: st.update(st.SSO).where(st.SSO.c.tenant == tenant).values(group_claim=None))
        person(s, tenant, role=role)
        claims = {} if groups is None else {"groups": groups}
        c, seated = signed(application, provider, **claims)
        assert seated.status_code == 200 and c.get("/fleet").status_code in (200, 303)
        assert bound(s, tenant) == [words.sso_admin_bound("person")] * alarms
        if groups is not None:
            signed(application, provider, groups=["raqib-analysts"])
            signed(application, provider, groups=["raqib-admins"])
            assert len(bound(s, tenant)) == alarms   # raised to administrator later: its role's line, no first binding
        assert s.findings_check(tenant) == []
    finally:
        s.close()


# --- D-1: the first run ----------------------------------------------------------------------------------------------

@DONE
def test_a_first_run_whose_answer_is_lost_is_said_as_not_known_and_signing_in_shows_it(url, clock, monkeypatch, done):
    """D-1 (S-1): the first administrator's making not answered - never said as a code not this installation's: not
    known, and signing in shows it. Where it was made its code is closed, so that signing in is not led back to the
    first run; where it was not, the code given again makes it."""
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        c = client(application)
        with monkeypatch.context() as m:
            lost = lost_at(m, fx.store_of(s, tenant), "account_add", lambda: fx.store_of(s, tenant), done)
            answered = first_run(c, code)
        assert lost and answered.status_code == 500
        assert escaped(words.FIRST_RUN_NOT_KNOWN) in answered.text
        assert escaped(words.FIRST_RUN_REFUSED) not in answered.text
        assert not any(n in answered.text.lower() for n in NOTHING)
        assert [a["name"] for a in s.accounts(tenant)] == (["alpha-admin"] if done else [])
        assert s.first_run_open() is not done
        if done:
            assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
            assert first_run(client(application), code).status_code == 403
        else:
            assert c.get("/sign-in").headers["location"] == "/first-run"   # that shows it
            assert first_run(c, code).status_code == 200
            assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        closed = [words.RECORD_CODE_CLOSED] if done else []   # F-6: by the console, at the look after the lost answer
        assert recorded(s, tenant) == [words.RECORD_FIRST_RUN] + closed + [words.RECORD_SIGNED_IN]
    finally:
        s.close()


@pytest.mark.parametrize("what", ["the look after it fails", "the code's closing fails"])
def test_a_code_left_open_beside_its_administrator_is_closed_when_it_is_given_again(url, clock, monkeypatch, what):
    """D-1, the two stores apart: the administrator made and its code not closed - the store failed right after - would
    lead every sign-in back to the first run for good: the code given again makes no second one and is closed."""
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        c = client(application)
        with monkeypatch.context() as m:
            if what == "the look after it fails":
                own = fx.store_of(s, tenant)
                lost_at(m, own, "account_add", lambda: own, True)
                m.setattr(own, "accounts", failing)
                assert escaped(words.FIRST_RUN_NOT_KNOWN) in first_run(c, code).text
            else:
                m.setattr(s._directory, "code_take", failing)
                assert first_run(c, code).status_code == 200   # made: said as made
        assert s.first_run_open() and [a["name"] for a in s.accounts(tenant)] == ["alpha-admin"]
        again = first_run(c, code, name="another-admin")
        assert again.status_code == 403 and escaped(words.FIRST_RUN_STANDS) in again.text   # E-2: its account stands
        assert escaped(words.FIRST_RUN_REFUSED) not in again.text
        assert not s.first_run_open() and [a["name"] for a in s.accounts(tenant)] == ["alpha-admin"]
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    finally:
        s.close()


def test_a_first_run_refused_before_its_write_leaves_the_code_and_a_wrong_code_is_said_as_before(url, clock,
                                                                                                monkeypatch):
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        c = client(application)
        with monkeypatch.context() as m:
            m.setattr(fx.store_of(s, tenant), "account_add", failing)
            failed = first_run(c, code)
            assert failed.status_code == 403 and escaped(words.FIRST_RUN_STORE_FAILED) in failed.text   # E-2
        assert s.first_run_open() and s.accounts(tenant) == []
        wrong = first_run(c, tenant + ".not-the-code")
        assert wrong.status_code == 403 and escaped(words.FIRST_RUN_REFUSED) in wrong.text
        assert first_run(c, code).status_code == 200 and not s.first_run_open()
    finally:
        s.close()


@DONE
@pytest.mark.parametrize("which", ["the first operator", "a new operator"])
def test_an_operator_s_making_its_code_s_closing_and_its_line_are_one_write_said_as_not_known(url, clock, monkeypatch,
                                                                                             which, done):
    """D-1 on the same page's other codes, held in the directory: made, closed and recorded in one write - a line that
    came after and failed answered an operator made as a code not this installation's."""
    s, code, application = made(url)
    try:
        assert first_run(client(application), code).status_code == 200
        s.provider_add(store.digest_of("the provider's code"), web.now())
        given, name, method = "the provider's code", "op-one", "provider_take"
        line = words.record_first_operator("op-one")
        if which == "a new operator":
            assert first_run(client(application), given, name="op-one").status_code == 200
            s.operator_code_add(store.digest_of("another code"), web.now(), web.written(clock.t + 3600), "op-one")
            given, name, method = "another code", "op-two", "operator_code_take"
            line = words.record_operator_made("op-two", "op-one")
        length, c = len(own_lines(s)), client(application)
        with monkeypatch.context() as m:
            lost_at(m, s, method, lambda: s._directory, done)
            answered = first_run(c, given, name=name)
        assert answered.status_code == 500 and escaped(words.FIRST_RUN_NOT_KNOWN) in answered.text
        assert escaped(words.FIRST_RUN_REFUSED) not in answered.text
        assert (s.operator(name) is not None) is done and own_lines(s)[length:] == ([line] if done else [])
        if done:
            assert first_run(c, given, name=name).status_code == 403
        else:
            with monkeypatch.context() as m:
                m.setattr(s, "installation_record_add", failing)   # no later write is asked of it
                assert first_run(c, given, name=name).status_code == 200
        assert own_lines(s)[length:] == [line] and typed(c, name + "@provider").headers["location"] == "/provider"
    finally:
        s.close()


# --- D-8: a store's failure on the fresh sign-in's road ----------------------------------------------------------------

FAILS = {"the role's write": "account_role_set", "the mark's write": "sso_fresh_add",
         "the ending of its sessions": "sessions_end", "a read": "account"}


@pytest.mark.parametrize("where", sorted(FAILS))
@pytest.mark.parametrize("kind", ["StoreError", "Conflict", "NotServed", "Busy"])
def test_a_store_that_fails_on_the_fresh_road_is_said_as_that_and_never_as_no_role(url, clock, provider, lifted,
                                                                                   monkeypatch, caplog, where, kind):
    """D-8 (Q-12): the answer says that the store failed, the journal its kind alone, and no chained line says a
    refusal of the provider's sign-in; tried again it is done."""
    got = installation(url, clock, provider, **ROLES)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        c, done = signed(application, provider, groups=["raqib-analysts"])
        assert done.status_code == 200
        groups = ["nothing-matched"] if where == "the ending of its sessions" else ["raqib-admins"]
        length = len(recorded(s, tenant))

        def fails(*_args, **_kwargs):
            raise getattr(store, kind)("the database failed (a made-up fault)")
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            m.setattr(s, FAILS[where], fails)
            answered = fresh(c, provider, "second-factor.begin", groups=groups)
        assert answered.status_code == 503 and notice(answered) == words.SSO_STORE_FAILED
        assert "no role" not in flat(words.SSO_STORE_FAILED) and not any(n in flat(answered.text) for n in NOTHING)
        written = [words.record_role_changed("person", "analyst", "administrator")] if where == "the mark's write" else []
        assert recorded(s, tenant)[length:] == written
        lines = journal(caplog)
        assert lines.count(words.LOG_FRESH_FAILED % kind) == 1, lines
        assert not any(w in line for line in lines for w in (tenant, "Alpha", "person")), lines
        assert c.get("/second-factor").status_code == 200   # its session stands
        assert fresh(c, provider, "second-factor.begin", groups=["raqib-admins"]).status_code == 200
        assert recorded(s, tenant)[-1] == words.record_fresh("second-factor.begin")
    finally:
        s.close()


@DONE
def test_a_role_s_write_not_answered_on_the_fresh_road_is_said_as_not_known(url, clock, provider, lifted, monkeypatch,
                                                                            caplog, done):
    """D-8 (Q-12): the commit of the role's write not answered - not known, never "no role", no line of a refusal beside
    the line of the role changed."""
    got = installation(url, clock, provider, **ROLES)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        c, _done = signed(application, provider, groups=["raqib-analysts"])
        length = len(recorded(s, tenant))
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            lost_at(m, s, "account_role_set", lambda: fx.store_of(s, tenant), done)
            answered = fresh(c, provider, "second-factor.begin", groups=["raqib-admins"])
        assert answered.status_code == 503 and notice(answered) == words.SSO_STORE_NOT_KNOWN
        said = flat(words.SSO_STORE_NOT_KNOWN)
        assert "not known" in said and "no role" not in said and not any(n in said for n in NOTHING)
        changed = words.record_role_changed("person", "analyst", "administrator")
        assert recorded(s, tenant)[length:] == ([changed] if done else [])
        assert s.account(tenant, "person")["role"] == ("administrator" if done else "analyst")
        assert journal(caplog).count(words.LOG_FRESH_FAILED % "Conflict") == 1
        assert fresh(c, provider, "second-factor.begin", groups=["raqib-admins"]).status_code == 200
        assert recorded(s, tenant)[length:] == [changed, words.record_fresh("second-factor.begin")]
    finally:
        s.close()


def test_a_role_the_break_glass_rule_refuses_is_still_no_role_on_the_fresh_road_and_its_counts_refuse_nothing(
        url, clock, provider, lifted, monkeypatch, caplog):
    """D-8's other side: BreakGlass alone is "no role", its line chained as before; and a mark that was made is not
    answered as a store's failure where the counts after it cannot be passed."""
    got = installation(url, clock, provider, **ROLES)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        c, _done = signed(application, provider, groups=["raqib-analysts"])

        def refuses(*_args, **_kwargs):
            raise store.BreakGlass("no break-glass administrator would be left")
        with monkeypatch.context() as m:
            m.setattr(s, "account_role_set", refuses)
            answered = fresh(c, provider, "second-factor.begin", groups=["raqib-admins"])
        assert answered.status_code == 403 and notice(answered) == words.SSO_NO_ROLE
        assert recorded(s, tenant)[-1] == words.record_sso_refused("no role")
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            m.setattr(s, "attempt_passed", failing)
            assert fresh(c, provider, "second-factor.begin", groups=["raqib-analysts"]).status_code == 200
        assert recorded(s, tenant)[-1] == words.record_fresh("second-factor.begin")
        assert journal(caplog).count(words.LOG_COUNTS_NOT_PASSED % "StoreError") == 1
    finally:
        s.close()


# --- D-5, D-11: a sign-in through the provider whose one write is not answered ------------------------------------------

@DONE
def test_a_sign_in_through_the_provider_whose_commit_is_lost_is_refused_and_said_in_the_journal(
        url, clock, provider, lifted, monkeypatch, caplog, done):
    """D-5 (Q-7): the browser is given no session and the road's one answer; one line of the journal says the kind of
    the failure and what may stand, naming no customer. Where it was taken the account is bound, its alarm and its
    line stand; the next sign-in finds it either way."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant, role="administrator")
        length = len(recorded(s, tenant))
        c, query = started(application)
        answer = provider.give(query, preferred_username="person@sign-in.example")
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            lost_at(m, s, "session_add", lambda: fx.store_of(s, tenant), done)
            refused = back(c, answer)
        assert refused.status_code == 403 and notice(refused) == words.SSO_ROAD_REFUSED
        assert c.get("/fleet").headers["location"] == "/sign-in"
        lines = journal(caplog)
        assert lines.count(words.LOG_SIGN_IN_NOT_KNOWN % "Conflict") == 1, lines
        assert "not known" in flat(words.LOG_SIGN_IN_NOT_KNOWN)
        assert not any(w in line for line in lines for w in (tenant, "Alpha", "alpha", "person")), lines
        whole = [words.record_sso_bound("person", provider.issuer),
                 words.record_sso_signed_in("person@sign-in.example")]
        assert (s.account_way(tenant, "person")["sub"] is not None) is done and len(bound(s, tenant)) == int(done)
        assert recorded(s, tenant)[length:] == (whole if done else [])
        c, seated = signed(application, provider)   # the next one finds it
        assert seated.status_code == 200 and c.get("/fleet").status_code in (200, 303)
        assert recorded(s, tenant)[length:] == whole + ([whole[1]] if done else []) and len(bound(s, tenant)) == 1
    finally:
        s.close()


def test_a_sign_in_through_the_provider_refused_before_its_commit_is_no_line_of_what_is_not_known(
        url, clock, provider, lifted, monkeypatch, caplog):
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            m.setattr(s, "session_add", failing)
            assert signed(application, provider)[1].status_code == 403
        assert not any("not known" in line for line in journal(caplog))
    finally:
        s.close()


# --- D-11: the order of the lines beside an operator's earlier session ------------------------------------------------

def entered(s, tenant, c, cookie):
    """The browser holds an operator's session, whole, entered in that organisation as its auditor."""
    secret, at = secrets.token_urlsafe(web.SESSION_BYTES), web.now()
    digest = store.digest_of(secret)
    s.operator_session_add(digest, "op-one", "a-form-value-of-the-test", at, at, at)
    assert s.operator_enter_one(digest, "op-one", tenant, "auditor", None, at, words.operator_who("op-one"),
                                words.record_entered("op-one", "auditor", ""), web.Console.left_words("op-one"))
    c.cookies.set(cookie, "%s.%s" % (store.PROVIDER_SUFFIX, secret), domain="console.example", path="/")
    return digest


def test_the_order_of_the_lines_where_the_browser_s_earlier_session_is_an_operator_s_entered_there(
        url, clock, provider, lifted):
    """D-11 (the builder's q-6 of P12.3, accepted): through the provider, the sign-in's line, then the operator's leaving,
    each once - the earlier session is ended after the one write; by a password the same since E-4 (P13.2): the
    break-glass alarm's line, of the session's own write, then the leaving, then the line of its code."""
    got = installation(url, clock, provider)
    s, tenant, application, key = got["store"], got["tenant"], got["app"], got["key"]
    try:
        person(s, tenant)
        s.provider_add(store.digest_of("the provider's code"), web.now())
        s.provider_take(store.digest_of("the provider's code"), "op-one", web.kdf(), fx.SALT, fx.SECRET, web.now())
        left = words.record_left("op-one", "auditor")
        assert signed(application, provider)[1].status_code == 200   # bound already: one line for a sign-in
        c = client(application, https=True)
        digest, length = entered(s, tenant, c, "__Host-raqib2_session"), len(recorded(s, tenant))
        c, query = started(application, c=c)
        seated = back(c, provider.give(query, preferred_username="person@sign-in.example"))
        assert seated.status_code == 200 and s.operator_session(digest) is None
        assert recorded(s, tenant)[length:] == [words.record_sso_signed_in("person@sign-in.example"), left]
        c = client(application, https=True)
        digest, length = entered(s, tenant, c, "__Host-raqib2_session"), len(recorded(s, tenant))
        clock.t += web.STEP
        assert local(c, "alpha-admin@alpha-organisation", PASSWORD).headers["location"] == "/sign-in/code"
        assert give_code(c, code_now(key)).headers["location"] == "/overview"
        assert s.operator_session(digest) is None
        assert recorded(s, tenant)[length:] == [words.sso_local_alarm("alpha-admin"), left, words.RECORD_SIGNED_IN]
        assert s.record_check(tenant) == []
    finally:
        s.close()


# --- D-2: the Installation page's line whose write is not known to be taken --------------------------------------------

@DONE
def test_an_act_of_the_installation_page_whose_line_s_commit_is_lost_is_said_as_perhaps_done(tmp_path, clock,
                                                                                            monkeypatch, done):
    """D-2 (S-2): the act was done before its line: the page says that it may have been done, that it shows what is in
    force now, and that the record may hold no line of it - never that the record shows whether it was. A line refused
    before its commit is said in the words of before."""
    s, tenant, application, c = single(tmp_path, Made())
    try:
        length = len(recorded(s, tenant))
        asks = dict(act="address", listen="127.0.0.1:9443", origin="")
        with monkeypatch.context() as m:
            lost_at(m, s, "record_add", lambda: fx.store_of(s, tenant), done)
            answered = acted(c, **asks)
        assert answered.status_code == 500 and notice(answered) == words.INSTALLATION_LINE_NOT_KNOWN
        said = flat(words.INSTALLATION_LINE_NOT_KNOWN)
        for word in ("the act may have been done", "what is in force now", "the record may hold no line of it"):
            assert word in said, word
        assert not any(n in said for n in NOTHING + ("did not take it", "record show whether"))
        assert len(recorded(s, tenant)) == length + int(done)
        assert settings_of.settings_read(str(tmp_path / "state"))["listen"] == "127.0.0.1:9443"   # done, as it says
        with monkeypatch.context() as m:
            m.setattr(s, "record_add", failing)
            answered = acted(c, **dict(asks, listen="127.0.0.1:9444"))
        assert answered.status_code == 500 and notice(answered) == words.INSTALLATION_UNRECORDED
    finally:
        s.close()


# --- D-9: a second factor whose confirming is not answered -------------------------------------------------------------

@DONE
@pytest.mark.parametrize("who", ["an account", "an operator"])
def test_a_second_factor_whose_confirming_is_not_answered_is_said_as_perhaps_on_with_the_way_out(
        url, clock, capsys, monkeypatch, who, done):
    """D-9 (Q-13): it may be on, its spare codes were not shown, and the way out; no spare code is on the page. Where it
    is on, off and on again gives them; where it is not, a code of the same key turns it on."""
    p = provider_installation(url, clock, capsys)
    s, application = p["store"], p["app"]
    try:
        if who == "an operator":
            operator_put(s)
            c, method = client(application), "operator_factor_confirm"
            assert typed(c, "op-two@provider").headers["location"] == "/provider"
            held, own = lambda: s.operator("op-two"), lambda: s._directory
        else:
            alpha = s.tenant_named("Alpha organisation")
            c, method = client(application), "factor_confirm"
            assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
            held, own = lambda: s.account(alpha, "alpha-admin"), lambda: fx.store_of(s, alpha)
        page = c.get("/second-factor")
        begun = c.post("/second-factor", data={"form": form_of(page), "act": "begin", "mine": PASSWORD})
        key = begun.text.split("secret=")[1].split("&")[0]
        clock.t += web.STEP
        confirm = lambda: c.post("/second-factor", data={  # noqa: E731
            "form": form_of(page), "act": "confirm", "code": code_now(key)})
        with monkeypatch.context() as m:
            lost_at(m, s, method, own, done)
            answered = confirm()
        assert answered.status_code == 400 and escaped(words.FACTOR_CONFIRM_NOT_KNOWN) in answered.text
        assert escaped(words.FACTOR_NOT_CONFIRMED) not in answered.text
        said = flat(words.FACTOR_CONFIRM_NOT_KNOWN)
        for word in ("may be on", "spare codes were not shown", "off and on again", "administrator resets it"):
            assert word in said, word
        assert "<li><code>" not in answered.text and (held()["factor_key"] is not None) is done
        clock.t += web.STEP
        if done:   # the way out: off by the password and a code of the key it has, and on again
            off = c.post("/second-factor", data={"form": form_of(page), "act": "off", "mine": PASSWORD,
                                                 "code": code_now(key)})
            assert escaped(words.FACTOR_TURNED_OFF) in off.text and held()["factor_key"] is None
            clock.t += web.STEP
            turn_on(c, clock)
        else:
            assert escaped(words.FACTOR_CONFIRMED) in confirm().text
        assert held()["factor_key"] is not None
    finally:
        s.close()


def test_an_operator_s_second_factor_turned_on_and_its_line_are_one_write(url, clock, capsys, monkeypatch):
    """D-9's words are true of an operator's too: a line that failed after the confirming answered a factor that was on as
    one that was not."""
    p = provider_installation(url, clock, capsys)
    s, application = p["store"], p["app"]
    try:
        operator_put(s)
        c = client(application)
        typed(c, "op-two@provider")
        length = len(own_lines(s))
        with monkeypatch.context() as m:
            m.setattr(s, "installation_record_add", failing)
            turn_on(c, clock)
        assert own_lines(s)[length:] == [words.RECORD_FACTOR_ON] and s.operator("op-two")["factor_key"]
        assert s.installation_record_check() == []
    finally:
        s.close()


# --- D-4: a console that holds no key for the second factor judges no code of it ----------------------------------------

@pytest.mark.parametrize("who", ["an account", "an operator"])
def test_a_console_without_the_key_writes_no_line_of_a_wrong_code_and_says_so_once_in_the_journal(
        url, clock, capsys, caplog, who):
    """D-4 (S-4): started without the server's key, a right code cannot be judged: no line says it was not right, the page
    says what is missing, and the journal once for the life of the console, naming no one. A spare code, which needs
    no key, is still taken, and a wrong one still a line."""
    p = provider_installation(url, clock, capsys)
    s, key, spare = p["store"], p["key"], p["spare"]
    try:
        typed_as, lines = "op-one@provider", lambda: own_lines(s)
        if who == "an account":
            alpha = s.tenant_named("Alpha organisation")
            admin = client(p["app"])
            assert sign_in(admin, "Alpha organisation", "alpha-admin").status_code == 303
            key, spare = turn_on(admin, clock)
            typed_as, lines = "alpha-admin@alpha-organisation", lambda: recorded(s, alpha)
        bare = web.app(s)
        caplog.set_level(logging.INFO, logger=JOURNAL)
        c = client(bare)
        assert typed(c, typed_as).headers["location"] == "/sign-in/code"
        length = len(lines())
        for code in (code_now(key), "000000", "123 456", "not a code"):
            refused = give_code(c, code)
            assert refused.status_code == 403 and escaped(words.FACTOR_NO_KEY) in refused.text, code
        assert lines()[length:] == []
        said = journal(caplog)
        assert said.count(words.LOG_NO_FACTOR_KEY) == 1, said
        assert not any(w in line for line in said for w in ("alpha", "Alpha", "op-one")), said
        assert give_code(c, "0" * 16).status_code == 403 and lines()[length:] == [words.RECORD_CODE_WRONG]
        assert give_code(c, spare[0]).status_code == 303
        assert lines()[length:] == [words.RECORD_CODE_WRONG, words.RECORD_SIGNED_IN]
        again = client(p["app"])   # a console that holds it: a wrong code is a line as before
        typed(again, typed_as)
        assert give_code(again, "000000").status_code == 403 and lines()[-1] == words.RECORD_CODE_WRONG
    finally:
        s.close()


def test_a_guarded_act_on_a_console_without_the_key_says_it_in_the_journal_too(url, clock, caplog):
    """D-4: said once for the life of the console, whichever road asked the code first; the act is refused as before."""
    got = console(url)
    s, alpha = got["store"], got["alpha"]
    try:
        bare = web.app(s)
        c = client(bare)
        assert sign_in(c, "Alpha organisation", "admin-one").status_code == 303
        factor_put(s, got["app"], alpha, "admin-one")   # turned on since, by the console that holds the key
        caplog.set_level(logging.INFO, logger=JOURNAL)
        for _ in range(2):
            refused = act(c, clock, "/accounts", act="role", name="person", role="auditor", code="123456")
            assert refused.status_code == 403 and escaped(words.OWN_PASSWORD_WRONG) in refused.text
        assert journal(caplog).count(words.LOG_NO_FACTOR_KEY) == 1
    finally:
        s.close()


# --- README and the walk ------------------------------------------------------------------------------------------------

def test_readme_says_what_may_stand_where_a_write_s_answer_is_lost():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        readme = " ".join(handle.read().split())
    for said in ("Amendment D, P12.4", "for which the browser was given no session",
                 "the next sign-in finds it", "never as \"no role\"", "holds no key for the second factor",
                 "are written in the session's own write"):
        assert said in readme, said
