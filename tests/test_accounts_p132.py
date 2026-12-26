"""ADR-0024 Amendment E (P13.2): what the review of P12.4 left. A first administrator's code left open after a making
that was answered is said in the journal and closed by the console itself, written as closed because an account stood
(E-1); no road of the first run says that a code that was right is not this installation's (E-2); on the password's road the
browser's earlier session is ended after the session's own write and cannot refuse the sign-in (E-4); on a return known
to be a fresh sign-in a store's failure anywhere is said as that (E-5); a spare code judged wrong is answered as a code
that was not right (E-6); the words (E-7); and what was built and not tested (E-8). In process under starlette's test
client, on SQLite and on each database RAQIB2_TEST_DATABASES names. A store that fails is a call that raises, and a
commit whose answer is lost the driver's own call made to fail: no database truly lost is measured, no two acts truly at
once, and no real browser."""

import logging
import os
import urllib.parse

import pytest

import server_fixtures as fx
from raqib2.server import api, store, web, words
from test_accounts_full import console
from test_accounts_p112 import journal
from test_accounts_p122 import ROLES, operator_put, recorded
from test_accounts_p123 import NOTHING, failing, flat
from test_accounts_p124 import DONE, JOURNAL, alarms_of, lost_at, own_lines
from test_installation import Made, acted, single
from test_server_provider import code_now, give_code, provider_installation, turn_on, typed
from test_server_web import FACTOR_KEY, PASSWORD, client, clock, escaped, first_run, made  # noqa: F401
from test_server_web import fast_digests  # noqa: F401
from test_server_web import sign_in, url  # noqa: F401
from test_sso_console import back, fresh, installation, lifted, local, notice, organisation, person  # noqa: F401
from test_sso_console import provider, signed, started  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def refusals(monkeypatch):
    """Refusals on purpose from the test client's one source: its free tries raised."""
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 60)


def raising(kind):
    def fails(*_args, **_kwargs):
        raise getattr(store, kind)("the database failed (a made-up fault)")
    return fails


def state_of_code(s, tenant):
    return web.code_state(s.customer_code(tenant), web.now())


def names_no_one(lines, *more):
    return not any(w in line for line in lines for w in ("alpha", "Alpha", "beta", "Beta", "op-one", "op-two",
                                                         "person") + more)


def operator_sessions(s):
    """The operators' sessions the directory holds, whole or waiting."""
    with s._directory._read() as c:
        return c.execute(store.select(store.func.count()).select_from(store.OPERATOR_SESSIONS)).scalar_one()


# --- E-1: a code left open after a making that was answered ---------------------------------------------------------

@pytest.mark.parametrize("road", ["a sign-in", "a page", "the timer"])
def test_a_code_left_open_after_its_making_is_said_and_closed_by_the_console_itself(url, clock, monkeypatch, caplog,
                                                                                    road):
    """E-1 (S-1): the administrator made and its code not closed: a line of the journal at once; then nobody gives the
    code again - the next sign-in, page or pass of the timer closes it, is not led to the first run by it, and says so;
    it is written as closed because an account stood, never as taken."""
    fx.own_clock(monkeypatch)   # the timer's deadlines never fall: no pass of these is late by the machine's load
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        c, length = client(application), len(own_lines(s))
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            m.setattr(s._directory, "code_take", failing)
            answered = first_run(c, code)
        assert answered.status_code == 200 and escaped(words.first_run_done("alpha-admin")) in answered.text
        assert journal(caplog).count(words.LOG_CODE_LEFT_OPEN % "StoreError") == 1, journal(caplog)
        assert s.first_run_open() and state_of_code(s, tenant) == "open"
        if road == "a sign-in":
            seated = sign_in(client(application), "Alpha organisation", "alpha-admin")
            assert seated.status_code == 303 and seated.headers["location"] == "/overview"
        elif road == "a page":
            assert client(application).get("/fleet").headers["location"] == "/sign-in"
        else:
            api.Timer(s, application.console).tick()
        assert not s.first_run_open() and state_of_code(s, tenant) == "closed"
        assert s.customer_code(tenant)["used"] == clock()   # closed for good, as every reader of it asks
        lines = [line for line in journal(caplog) if "(ADR-0024 E-" in line]
        assert lines == [words.LOG_CODE_LEFT_OPEN % "StoreError", words.LOG_CODES_CLOSED % 1], lines
        assert names_no_one(lines, tenant)
        assert own_lines(s)[length:] == [words.record_code_stood("alpha-organisation")]
        assert "taken" not in own_lines(s)[-1] and s.installation_record_check() == []
        assert client(application).get("/sign-in").status_code == 200
        api.Timer(s, application.console).tick()   # once: nothing more is closed, nothing more is said
        assert own_lines(s)[length:] == [words.record_code_stood("alpha-organisation")]
        assert recorded(s, tenant)[0] == words.RECORD_FIRST_RUN and s.record_check(tenant) == []
    finally:
        s.close()


def test_a_customer_s_code_left_open_is_closed_by_the_timer_alone_and_one_of_no_account_is_left(url, clock, capsys,
                                                                                               monkeypatch, caplog):
    """E-1 for a customer's own code (ADR-0008 A-6): closed at the timer's pass and shown as that on the master page;
    the open code of a customer that holds no account stays as it was."""
    fx.own_clock(monkeypatch)   # the timer's deadlines never fall: no pass of these is late by the machine's load
    p = provider_installation(url, clock, capsys)
    s, application, op = p["store"], p["app"], p["op"]
    ends = web.written(clock.t + 7 * 24 * 3600)
    beta, gamma = store.new_tenant_id(), store.new_tenant_id()
    try:
        s.customer_add(beta, "Beta organisation", "beta", web.now(), store.digest_of("code-b"), ends)
        s.customer_add(gamma, "Gamma organisation", "gamma", web.now(), store.digest_of("code-g"), ends)
        with monkeypatch.context() as m:
            m.setattr(s._directory, "code_take", failing)
            assert first_run(client(application), beta + ".code-b", name="beta-admin").status_code == 200
        assert state_of_code(s, beta) == "open"
        length = len(own_lines(s))
        api.Timer(s, application.console).tick()
        assert (state_of_code(s, beta), state_of_code(s, gamma)) == ("closed", "open")
        assert own_lines(s)[length:] == [words.record_code_stood("beta")]
        assert s.first_run_open(store.digest_of("code-g"), web.now(), tenant=gamma)
        page = op.get("/provider").text
        assert escaped(words.CODE_STATES["closed"]) in page
        assert first_run(client(application), gamma + ".code-g", name="gamma-admin").status_code == 200
        assert state_of_code(s, gamma) == "taken"   # taken by its own giving, as ever
        api.Timer(s, application.console).tick()
        assert own_lines(s)[length:] == [words.record_code_stood("beta")]
    finally:
        s.close()


def test_a_first_run_whose_customer_holds_no_account_or_cannot_be_read_stays_open(url, clock, monkeypatch):
    """E-1's other side: the first run is closed by an account that was found, by nothing else."""
    fx.own_clock(monkeypatch)   # the timer's deadlines never fall: no pass of these is late by the machine's load
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        for how in (None, "StoreError", "Busy", "NotServed"):
            with monkeypatch.context() as m:
                if how is not None:
                    m.setattr(fx.store_of(s, tenant), "accounts", raising(how))
                assert client(application).get("/sign-in").headers["location"] == "/first-run", how
                api.Timer(s, application.console).tick()
            assert s.first_run_open() and state_of_code(s, tenant) == "open", how
        assert first_run(client(application), code).status_code == 200 and state_of_code(s, tenant) == "taken"
    finally:
        s.close()


def test_a_code_whose_closing_fails_again_leads_no_sign_in_to_the_first_run_and_is_said_once(url, clock, monkeypatch,
                                                                                            caplog):
    """E-1: the account stands, so signing in goes on whether or not the directory takes the closing now."""
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            m.setattr(s._directory, "code_take", failing), m.setattr(s._directory, "code_stood", failing)
            assert first_run(client(application), code).status_code == 200
            for _ in range(2):
                c = client(application)
                assert sign_in(c, "Alpha organisation", "alpha-admin").headers["location"] == "/overview"
                assert c.get("/fleet").status_code == 200
        assert state_of_code(s, tenant) == "open"
        assert journal(caplog).count(words.LOG_CODE_NOT_CLOSED % "StoreError") == 1, journal(caplog)
        assert client(application).get("/sign-in").status_code == 200 and state_of_code(s, tenant) == "closed"
    finally:
        s.close()


def test_a_code_closed_by_a_giving_that_was_refused_is_written_as_closed_and_never_as_taken(url, clock, caplog):
    """E-1 (Q-1): an account made by another road, then the code given: it makes no administrator, and it is not said
    as taken by one."""
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        s.account_add(tenant, "by-the-machine", "administrator", fx.KDF, fx.SALT, fx.SECRET, web.now(), ("op", "made"))
        length = len(own_lines(s))
        caplog.set_level(logging.INFO, logger=JOURNAL)
        refused = first_run(client(application), code)
        assert refused.status_code == 403 and escaped(words.FIRST_RUN_STANDS) in refused.text
        assert escaped(words.FIRST_RUN_REFUSED) not in refused.text
        assert [a["name"] for a in s.accounts(tenant)] == ["by-the-machine"] and state_of_code(s, tenant) == "closed"
        assert own_lines(s)[length:] == [words.record_code_stood("alpha-organisation")]
        assert journal(caplog).count(words.LOG_CODES_CLOSED % 1) == 1
        assert recorded(s, tenant) == ["made", words.RECORD_CODE_CLOSED]   # ADR-0024 F-6: in its own record too
    finally:
        s.close()


# --- E-2: no road of the first run says that a right code is not this installation's --------------------------------

@pytest.mark.parametrize("how", ["StoreError", "Conflict", "NotServed", "Busy"])
@pytest.mark.parametrize("where", ["its store is found", "the making"])
def test_a_store_that_fails_when_a_right_code_is_given_is_said_as_the_store_s_failure(url, clock, monkeypatch, caplog,
                                                                                      where, how):
    """E-2 (q-2): failed, busy or not served before anything was made: the store's failure, the code open still, a line
    of the journal by its kind; given again it makes the account. F-2: that no account was made is said where one was
    looked for after the making; where the store was never found nobody looked, and it is said as not known."""
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        c = client(application)
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            if where == "the making":
                m.setattr(fx.store_of(s, tenant), "account_add", raising(how))
            else:
                m.setattr(store.Stores, "_store_of", raising(how))
            answered = first_run(c, code)
        said = words.FIRST_RUN_STORE_FAILED if where == "the making" else words.FIRST_RUN_NOT_LOOKED
        assert answered.status_code == 403 and escaped(said) in answered.text
        assert escaped(words.FIRST_RUN_REFUSED) not in answered.text
        lines = journal(caplog)
        assert lines.count(words.LOG_FIRST_RUN_FAILED % how) == 1 and names_no_one(lines, tenant), lines
        assert s.first_run_open() and s.accounts(tenant) == [] and recorded(s, tenant) == []
        assert first_run(c, code).status_code == 200 and state_of_code(s, tenant) == "taken"
    finally:
        s.close()


@pytest.mark.parametrize("which", ["the first operator", "a new operator"])
def test_an_operator_s_code_given_while_the_directory_fails_or_with_a_name_held_is_never_said_as_no_code(
        url, clock, monkeypatch, which):
    """E-2 on the same page's other codes: the directory failing before the write, and the name of an operator held."""
    s, code, application = made(url)
    try:
        assert first_run(client(application), code).status_code == 200
        s.provider_add(store.digest_of("the provider's code"), web.now())
        given, method = "the provider's code", "provider_take"
        if which == "a new operator":
            assert first_run(client(application), given, name="op-one").status_code == 200
            s.operator_code_add(store.digest_of("another code"), web.now(), web.written(clock.t + 3600), "op-one")
            given, method = "another code", "operator_code_take"
            held = first_run(client(application), given, name="op-one")
            assert held.status_code == 403 and escaped(words.FIRST_RUN_NAME_HELD) in held.text
            assert escaped(words.FIRST_RUN_REFUSED) not in held.text and len(s.operators()) == 1
        with monkeypatch.context() as m:
            m.setattr(s, method, raising("Conflict"))
            answered = first_run(client(application), given, name="op-two")
        assert answered.status_code == 403 and escaped(words.FIRST_RUN_STORE_FAILED) in answered.text
        assert s.operator("op-two") is None
        assert first_run(client(application), given, name="op-two").status_code == 200
        used = first_run(client(application), given, name="op-three")   # a code that was used: said as that
        assert used.status_code == 403 and escaped(words.FIRST_RUN_REFUSED) in used.text
    finally:
        s.close()


AFTER = ("code_take", "code_stood", "customer_row", "first_run_open", "tenant_signing", "provider", "attempt_passed")


def test_a_directory_that_goes_down_after_the_making_never_says_that_the_code_was_no_code(url, clock, monkeypatch,
                                                                                         caplog):
    """E-2 (S-2): the administrator made, and then every call of the directory fails - its code's closing, the row of
    the customer, the page's own look, the count passed: the answer is of an account that was made, and the journal says
    what was left."""
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        c, own = client(application), fx.store_of(s, tenant)
        real = own.account_add
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            def then_down(*args, **kwargs):
                got = real(*args, **kwargs)
                for method in AFTER:
                    m.setattr(s._directory, method, failing)
                return got
            m.setattr(own, "account_add", then_down)
            answered = first_run(c, code)
        assert answered.status_code == 200 and escaped(words.first_run_done("alpha-admin")) in answered.text
        lines = journal(caplog)
        assert lines.count(words.LOG_CODE_LEFT_OPEN % "StoreError") == 1, lines
        assert lines.count(words.LOG_FIRST_RUN_COUNTS_NOT_PASSED % "StoreError") == 1, lines
        assert names_no_one(lines, tenant), lines
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        assert state_of_code(s, tenant) == "closed" and recorded(s, tenant) == [
            words.RECORD_FIRST_RUN, words.RECORD_CODE_CLOSED, words.RECORD_SIGNED_IN]   # F-6
    finally:
        s.close()


@pytest.mark.parametrize("which", ["the first administrator", "the first operator"])
def test_a_count_that_cannot_be_passed_after_a_making_refuses_nothing(url, clock, monkeypatch, caplog, which):
    """E-2 (S-2): guarded as a sign-in's is: an account that was made is answered as made."""
    s, code, application = made(url)
    try:
        given, name = code, "alpha-admin"
        if which == "the first operator":
            assert first_run(client(application), code).status_code == 200
            s.provider_add(store.digest_of("the provider's code"), web.now())
            given, name = "the provider's code", "op-one"
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            m.setattr(s, "attempt_passed", failing)
            answered = first_run(client(application), given, name=name)
        assert answered.status_code == 200 and escaped(words.FIRST_RUN_DONE) in answered.text
        lines = journal(caplog)
        assert lines.count(words.LOG_FIRST_RUN_COUNTS_NOT_PASSED % "StoreError") == 1 and names_no_one(lines), lines
    finally:
        s.close()


def test_the_first_run_s_words_send_the_person_to_the_sign_in_where_the_account_may_have_been_made():
    """E-2 (W-2): of each answer after which the account may stand."""
    for said in (words.FIRST_RUN_NOT_KNOWN, words.FIRST_RUN_STANDS, words.FIRST_RUN_REFUSED):
        assert "shows" in flat(said) and "sign" in flat(said), said
    assert "used" in flat(words.FIRST_RUN_REFUSED) and "open still" in flat(words.FIRST_RUN_STORE_FAILED)


# --- E-4: the browser's earlier session on the password's road ------------------------------------------------------

HOWS = ["not served", "its ending fails", "its reading faults"]


@pytest.mark.parametrize("who", ["an account", "an operator"])
@pytest.mark.parametrize("how", HOWS)
def test_an_earlier_session_that_cannot_be_ended_refuses_no_right_password(url, clock, monkeypatch, caplog, how, who):
    """E-4 (S-4): the browser holds a session of an organisation that is not served, or whose ending fails: the right
    password is seated, its count passed, and the journal says what was left, naming no one."""
    got = console(url)
    s, alpha, application = got["store"], got["alpha"], got["app"]
    try:
        beta, passed = got["beta"], []
        c = client(application)
        assert sign_in(c, "Beta organisation", "person").status_code == 303
        name = "person@alpha-organisation"
        if who == "an operator":
            s.provider_add(store.digest_of("the provider's code"), web.now())
            assert first_run(client(application), "the provider's code", name="op-one").status_code == 200
            name = "op-one@provider"
        caplog.set_level(logging.INFO, logger=JOURNAL)
        real_passed, real_session = s.attempt_passed, s.session
        with monkeypatch.context() as m:
            m.setattr(s, "attempt_passed", lambda *a: passed.append(a[1:]) or real_passed(*a))
            if how == "not served":
                m.setattr(s, "session", lambda t, d: raising("NotServed")() if t == beta else real_session(t, d))
            elif how == "its ending fails":
                m.setattr(s, "session_end", failing)
            else:
                m.setattr(s, "session", lambda t, d: {}[t] if t == beta else real_session(t, d))
            seated = typed(c, name)
            assert seated.status_code == 303, seated.status_code
            assert seated.headers["location"] == ("/overview" if who == "an account" else "/provider")
        kind = {"not served": "NotServed", "its ending fails": "StoreError", "its reading faults": "KeyError"}[how]
        lines = journal(caplog)
        assert lines.count(words.LOG_SIGN_IN_EARLIER_NOT_ENDED % kind) == 1, lines
        assert names_no_one(lines, alpha, beta), lines
        assert (alpha if who == "an account" else store.PROVIDER_SUFFIX, name.partition("@")[0]) in passed, passed
        if who == "an account":
            assert c.get("/fleet").status_code == 200 and recorded(s, alpha)[-1] == words.RECORD_SIGNED_IN
        else:
            assert c.get("/provider").headers["location"] == "/second-factor"
    finally:
        s.close()


def test_the_earlier_session_is_ended_by_a_sign_in_that_stands_and_by_no_refused_one(url, clock, monkeypatch):
    """E-4: after the session's own write - so that one refused at that write leaves the browser what it held."""
    got = console(url)
    s, application = got["store"], got["app"]
    try:
        beta, c = got["beta"], client(application)
        assert sign_in(c, "Beta organisation", "person").status_code == 303
        with monkeypatch.context() as m:
            m.setattr(s, "session_add", raising("Unknown"))
            assert sign_in(c, "Alpha organisation", "person").status_code == 403
        page = c.get("/fleet")
        assert page.status_code == 200 and "Beta organisation" in page.text
        assert sign_in(c, "Alpha organisation", "person").status_code == 303
        assert "Alpha organisation" in c.get("/fleet").text and s.sessions_end(beta, "person") == 0
    finally:
        s.close()


# --- E-5: a store's failure anywhere on a return known to be a fresh sign-in ----------------------------------------

def fresh_asked(c, page="second-factor.begin"):
    went = c.get("/sign-in/oidc/start?fresh=" + page)
    assert went.status_code == 303
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(went.headers["location"]).query))


WHERE = {"the setting's read": ("sso", {}), "a refusal's own line": ("record_add", {"error": "access_denied"}),
         "the look at private addresses": ("provider", {})}


@pytest.mark.parametrize("where", sorted(WHERE))
@pytest.mark.parametrize("kind", ["StoreError", "Conflict", "NotServed", "Busy"])
def test_a_store_that_fails_before_a_fresh_sign_in_is_judged_is_said_as_that_and_in_the_journal(
        url, clock, provider, lifted, monkeypatch, caplog, where, kind):
    """E-5 (S-5): the return is known to be a fresh sign-in once its row is taken: from there on a store that fails is
    never the road's one words alone. The words say nothing of a sign-in that vouched, which was not judged yet."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    method, changed = WHERE[where]
    try:
        person(s, tenant)
        c, done = signed(application, provider)
        assert done.status_code == 200
        length = len(recorded(s, tenant))
        query = fresh_asked(c)
        answer = provider.give(query, preferred_username="person@sign-in.example", auth_time=int(clock.t))
        if changed:
            answer = dict(changed, state=answer["state"], **({"iss": answer["iss"]} if "iss" in answer else {}))
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            m.setattr(s, method, raising(kind))
            answered = back(c, answer)
        assert answered.status_code == 503 and notice(answered) == words.SSO_FRESH_STORE_FAILED, notice(answered)
        said = flat(words.SSO_FRESH_STORE_FAILED)
        assert "vouched" not in said and "no role" not in said and not any(n in said for n in NOTHING)
        lines = journal(caplog)
        assert lines.count(words.LOG_FRESH_FAILED % kind) == 1 and names_no_one(lines, tenant), lines
        assert recorded(s, tenant)[length:] == [] and c.get("/second-factor").status_code == 200
        assert fresh(c, provider, "second-factor.begin").status_code == 200
    finally:
        s.close()


def test_a_sign_in_s_return_whose_store_fails_keeps_the_road_s_one_answer(url, clock, provider, lifted, monkeypatch,
                                                                         caplog):
    """E-5 rules the fresh sign-in alone: another return tells a person not signed in nothing of the store."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        c, query = started(application)
        answer = provider.give(query, preferred_username="person@sign-in.example")
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            m.setattr(s, "sso", failing)
            refused = back(c, answer)
        assert refused.status_code == 403 and notice(refused) == words.SSO_ROAD_REFUSED
        assert not any("a fresh sign-in" in line for line in journal(caplog))
    finally:
        s.close()


# --- E-6: a spare code judged wrong on a console without the key ----------------------------------------------------

@pytest.mark.parametrize("who", ["an account", "an operator"])
def test_a_spare_code_judged_wrong_on_a_console_without_the_key_is_answered_as_not_right(url, clock, capsys, who):
    """E-6 (W-3): it was judged - by its digest - and its line says that it was not right: the page says the same; a
    code that needs the key is still answered as one that cannot be read here."""
    p = provider_installation(url, clock, capsys)
    s = p["store"]
    try:
        typed_as, lines = "op-one@provider", lambda: own_lines(s)
        if who == "an account":
            alpha, admin = s.tenant_named("Alpha organisation"), client(p["app"])
            assert sign_in(admin, "Alpha organisation", "alpha-admin").status_code == 303
            turn_on(admin, clock)
            typed_as, lines = "alpha-admin@alpha-organisation", lambda: recorded(s, alpha)
        c = client(web.app(s))
        assert typed(c, typed_as).headers["location"] == "/sign-in/code"
        length = len(lines())
        for code in ("0" * 16, "0000 0000 0000 0000"):
            wrong = give_code(c, code)
            assert wrong.status_code == 403 and escaped(words.FACTOR_CODE_REFUSED) in wrong.text, code
            assert escaped(words.FACTOR_NO_KEY) not in wrong.text
        assert lines()[length:] == [words.RECORD_CODE_WRONG] * 2
        unjudged = give_code(c, "000000")
        assert unjudged.status_code == 403 and escaped(words.FACTOR_NO_KEY) in unjudged.text
        assert escaped(words.FACTOR_CODE_REFUSED) not in unjudged.text and len(lines()) == length + 2
    finally:
        s.close()


# --- E-7: the words -------------------------------------------------------------------------------------------------

@DONE
def test_at_claims_of_no_role_the_words_say_that_the_person_s_sessions_may_have_been_ended(url, clock, provider, lifted,
                                                                                          monkeypatch, done):
    """E-7 (W-4): the ending's commit not answered on the fresh sign-in's road: what may have been done is said."""
    got = installation(url, clock, provider, **ROLES)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        c, _done = signed(application, provider, groups=["raqib-analysts"])
        with monkeypatch.context() as m:
            lost_at(m, s, "sessions_end", lambda: fx.store_of(s, tenant), done)
            answered = fresh(c, provider, "second-factor.begin", groups=["nothing-matched"])
        assert answered.status_code == 503 and notice(answered) == words.SSO_STORE_NOT_KNOWN
        said = flat(words.SSO_STORE_NOT_KNOWN)
        assert "your sessions here may have been ended" in said and "your role here may have changed" in said
        assert c.get("/second-factor").status_code == (303 if done else 200)   # as they say: ended, or not
    finally:
        s.close()


def test_readme_says_what_the_console_does_with_a_code_left_open_and_the_rest_of_amendment_e():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        readme = " ".join(handle.read().split())
    for said in ("Amendment E, P13.2", "a making that was answered can leave its code open",
                 "written as closed because an account stood", "never as taken",
                 "your sessions may have been ended", "ended after the session's own write"):
        assert said in readme, said
    assert "is closed when it is given again" not in readme


# --- E-8: what was built and not tested -----------------------------------------------------------------------------

def test_no_operator_s_session_stands_where_its_line_failed(url, clock, capsys, monkeypatch):
    """E-8 (T-1): the directory itself is looked at: where the sign-in's line cannot be written no session of it stands,
    whole or waiting; the one that waits for its code waits still, and is not made whole."""
    p = provider_installation(url, clock, capsys)
    s, application, key = p["store"], p["app"], p["key"]
    try:
        operator_put(s)
        held, c = operator_sessions(s), client(application)
        with monkeypatch.context() as m:
            m.setattr(store.Directory, "_installation_entry", failing)
            assert typed(c, "op-two@provider").status_code == 500
        assert operator_sessions(s) == held
        c = client(application)
        assert typed(c, "op-one@provider").headers["location"] == "/sign-in/code" and operator_sessions(s) == held + 1
        digest = store.digest_of(c.cookies["raqib2_session"].partition(".")[2])
        with monkeypatch.context() as m:
            m.setattr(store.Directory, "_installation_entry", failing)
            assert give_code(c, code_now(key)).status_code == 500
        assert operator_sessions(s) == held + 1 and s.operator_session(digest)["pending"] == 1
    finally:
        s.close()


@DONE
def test_a_commit_lost_on_the_password_s_road_keeps_the_session_its_line_and_its_alarm_together(url, clock, provider,
                                                                                               lifted, monkeypatch,
                                                                                               done):
    """E-8 (T-2, the builder's q-6 of P12.4): a break-glass sign-in's one write not answered: the browser is given no
    session; where the database took it the session, its line and its alarm stand, else none of them; the next sign-in
    is whole."""
    got = installation(url, clock, provider)
    s, tenant, application, key = got["store"], got["tenant"], got["app"], got["key"]
    said = words.sso_local_alarm("alpha-admin")
    try:
        s.sessions_end(tenant, "alpha-admin")
        length, c = len(recorded(s, tenant)), client(application, https=True)
        with monkeypatch.context() as m:
            lost_at(m, s, "session_add", lambda: fx.store_of(s, tenant), done)
            answered = local(c, "alpha-admin@alpha-organisation", PASSWORD)
        assert answered.status_code == 500 and "__Host-raqib2_session" not in c.cookies
        assert c.get("/sign-in/code").headers["location"] == "/sign-in"
        whole = [said] if done else []
        assert alarms_of(s, tenant, store.SSO_LOCAL) == whole and recorded(s, tenant)[length:] == whole
        assert s.sessions_end(tenant, "alpha-admin") == len(whole)
        assert s.findings_check(tenant) == [] and s.record_check(tenant) == []
        assert local(c, "alpha-admin@alpha-organisation", PASSWORD).headers["location"] == "/sign-in/code"
        assert give_code(c, code_now(key)).headers["location"] == "/overview"
        assert recorded(s, tenant)[length:] == whole + [said, words.RECORD_SIGNED_IN]
    finally:
        s.close()


@DONE
def test_a_commit_lost_at_a_plain_password_s_sign_in_keeps_the_session_and_its_line_together(url, clock, monkeypatch,
                                                                                            done):
    got = console(url)
    s, alpha, application = got["store"], got["alpha"], got["app"]
    try:
        length, c = len(recorded(s, alpha)), client(application)
        with monkeypatch.context() as m:
            lost_at(m, s, "session_add", lambda: fx.store_of(s, alpha), done)
            assert sign_in(c, "Alpha organisation", "person").status_code == 500
        assert c.get("/fleet").headers["location"] == "/sign-in"
        whole = [words.RECORD_SIGNED_IN] if done else []
        assert recorded(s, alpha)[length:] == whole and s.sessions_end(alpha, "person") == len(whole)
        assert sign_in(c, "Alpha organisation", "person").status_code == 303
        assert recorded(s, alpha)[length:] == whole + [words.RECORD_SIGNED_IN]
    finally:
        s.close()


@DONE
def test_a_restart_whose_line_s_commit_is_lost_is_said_as_not_known_and_does_not_restart(tmp_path, clock, monkeypatch,
                                                                                        done):
    """E-8 (T-2, D-2 at the restart; the builder's q-10 accepted): the one act whose line is written first: its commit
    not answered, the page's one words, and the service is not ended."""
    s, tenant, application, c = single(tmp_path, Made(), restarts=True)
    try:
        ended = []
        application.console.ending = lambda: ended.append(True)
        length = len(recorded(s, tenant))
        with monkeypatch.context() as m:
            lost_at(m, s, "record_add", lambda: fx.store_of(s, tenant), done)
            answered = acted(c, act="restart")
        assert answered.status_code == 500 and notice(answered) == words.INSTALLATION_LINE_NOT_KNOWN
        assert ended == [] and not application.console.end_asked
        assert recorded(s, tenant)[length:] == [words.RECORD_RESTART] * int(done)
        assert acted(c, act="restart").status_code == 200 and ended == [True]
        assert recorded(s, tenant)[length:] == [words.RECORD_RESTART] * (int(done) + 1)
    finally:
        s.close()
