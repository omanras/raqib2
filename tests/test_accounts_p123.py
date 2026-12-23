"""ADR-0024 Amendment C (P12.3): a first sign-in through the provider rests on the account that waits under that
person's name at the provider, read again in its session's own write (C-1); nothing after that one write turns the
sign-in into a refusal (C-2); a role's line holds the role its own write found (C-3); a code given for an account or an
operator removed is answered in the one words, with no line of a wrong code (C-4); no words say that nothing was
written where a commit's outcome is not known (C-5); and what the review asked tests of (C-7). In process under
starlette's test client, on SQLite and on each database RAQIB2_TEST_DATABASES names; no two acts truly at once are
measured here: each change is made at one point between a sign-in's reads and its write. A commit whose answer is lost
is made by the driver's own call: the commit done, or not, and then its failure."""

import ast
import logging
import os

import pytest
import server_fixtures as fx
from raqib2.server import store, web, words
from test_accounts_full import console, kept
from test_accounts_p112 import journal, made_again
from test_accounts_p122 import ROLES, TOTP, after_read, factor_put, operator_put, recorded
from test_server_provider import act, code_now, provider_installation, turn_on, typed
from test_server_web import PASSWORD, client, clock, escaped, form_of  # noqa: F401
from test_server_web import fast_digests  # noqa: F401
from test_server_web import sign_in, url  # noqa: F401
from test_sso_console import back, fresh, installation, lifted, local, notice, person, provider, signed  # noqa: F401
from test_sso_console import organisation, started

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTHING = ("nothing was written", "nothing of it was written", "nothing was changed", "nothing was kept")


@pytest.fixture(autouse=True)
def refusals(monkeypatch):
    """Refusals on purpose from the test client's one source: its free tries raised."""
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 60)


def flat(said):
    return " ".join(said.split()).lower()


def bound(s, tenant):
    """The alarms of an administrator's first binding."""
    return [f["detail"] for f in s.findings(tenant, limit=store.BATCH_MOST) if f["kind"] == store.SSO_BOUND]


# --- C-1: what a first sign-in rests on, read again in its write -----------------------------------------------------

AGAIN = {"for another person of the provider": lambda s, t: person(s, t, role="administrator",
                                                                    provider_name="other@sign-in.example"),
         "as a local one": lambda s, t: made_again(s, t, "person", who="alpha-admin", role="administrator")}


@pytest.mark.parametrize("groups", [None, ["raqib-analysts"], ["nothing-matched"]],
                         ids=["no roles claim", "a role", "no role"])
@pytest.mark.parametrize("read", ["account_by_provider_name", "account"])
@pytest.mark.parametrize("how", sorted(AGAIN))
def test_a_first_sign_in_whose_account_was_removed_and_its_name_made_again_seats_and_binds_no_one(
        url, clock, provider, lifted, monkeypatch, how, read, groups):
    """C-1 (M-2): between the account found by the person's name at the provider and the session's making, the account
    is removed and its name made again: refused in the road's one answer, and nothing written on the other's account -
    no tie, no role, no session ended, no line, no alarm. The rightful person of it signs in after, bound."""
    got = installation(url, clock, provider, **(ROLES if groups else {}))
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)

        def again():
            s.account_remove(tenant, "person", web.now(), ("alpha-admin", lambda said: "removed"))
            AGAIN[how](s, tenant)
            s.session_add(tenant, "a1" * 32, "person", "form-x", web.now(), web.now(), web.now())
        done = after_read(monkeypatch, s, read, again)
        length = len(recorded(s, tenant))
        c, refused = signed(application, provider, **({"groups": groups} if groups else {}))
        assert done and refused.status_code == 403 and notice(refused) == words.SSO_ROAD_REFUSED
        assert c.get("/fleet").headers["location"] == "/sign-in"
        way = s.account_way(tenant, "person")
        assert way is None or way["sub"] is None
        assert s.account(tenant, "person")["role"] == "administrator" and bound(s, tenant) == []
        assert s.session(tenant, "a1" * 32) is not None
        assert [w for w in recorded(s, tenant)[length:] if w not in ("removed", "made")] == (
            [words.record_account_added("person", "administrator")] if how == "as a local one" else [])
        if how != "as a local one":   # the rightful person of the account made again is not shut out of it
            c, seated = signed(application, provider, preferred_username="other@sign-in.example",
                               **({"groups": ["raqib-admins"]} if groups else {}))
            assert seated.status_code == 200 and c.get("/record").status_code in (200, 303)
            assert s.account_way(tenant, "person")["sub"] is not None and len(bound(s, tenant)) == 1
    finally:
        s.close()


def test_the_account_made_again_for_the_same_person_of_the_provider_is_the_one_that_waits(url, clock, provider, lifted,
                                                                                          monkeypatch):
    """C-1's other side: kept under that same provider's name and bound to no one - the person's own, by its role."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)

        def again():
            s.account_remove(tenant, "person", web.now(), ("alpha-admin", lambda said: "removed"))
            person(s, tenant, role="auditor")
        done = after_read(monkeypatch, s, "account", again)
        c, seated = signed(application, provider)
        assert done and seated.status_code == 200 and c.get("/fleet").status_code == 200
        assert s.account_way(tenant, "person")["sub"] is not None and s.account(tenant, "person")["role"] == "auditor"
    finally:
        s.close()


# --- C-2: after the one write, nothing turns the sign-in into a refusal ----------------------------------------------

def failing(*_args, **_kwargs):
    raise store.StoreError("the database failed (OperationalError)")


def test_the_alarm_and_the_line_of_a_first_binding_are_of_its_own_write(url, clock, provider, lifted, monkeypatch):
    """C-2 (S-1): the writes that came after the making fail - a finding of the console's, a line of the record: an
    administrator's first sign-in stands, its alarm and its line kept, in the order they always had."""
    got = installation(url, clock, provider, **ROLES)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant, role="administrator")
        length = len(recorded(s, tenant))
        with monkeypatch.context() as m:
            m.setattr(s, "console_finding", failing), m.setattr(s, "record_add", failing)
            c, seated = signed(application, provider, groups=["raqib-analysts"])
        assert seated.status_code == 200 and c.get("/fleet").status_code == 200
        assert s.account_way(tenant, "person")["sub"] is not None
        assert bound(s, tenant) == [words.sso_admin_bound("person")]
        assert recorded(s, tenant)[length:] == [
            words.record_sso_bound("person", provider.issuer),
            words.record_role_changed("person", "administrator", "analyst"),
            words.record_sso_signed_in("person@sign-in.example")]
        assert s.record_check(tenant) == [] and s.findings_check(tenant) == []
        signed(application, provider, groups=["raqib-admins"])
        assert len(bound(s, tenant)) == 1   # a first binding is once
    finally:
        s.close()


def test_a_first_binding_whose_alarm_cannot_be_written_binds_nothing_and_the_next_has_it(url, clock, provider, lifted,
                                                                                         monkeypatch):
    """C-2 (rule 4): one write, all or none: the alarm that fails undoes the binding, the role and the session; the next
    sign-in is still the first one, and has its alarm."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant, role="administrator")
        length = len(recorded(s, tenant))
        with monkeypatch.context() as m:
            m.setattr(store.Store, "_finding", staticmethod(failing))
            c, refused = signed(application, provider)
        assert refused.status_code == 403 and notice(refused) == words.SSO_ROAD_REFUSED
        assert c.get("/fleet").headers["location"] == "/sign-in"
        assert s.account_way(tenant, "person")["sub"] is None and recorded(s, tenant)[length:] == []
        assert signed(application, provider)[1].status_code == 200 and len(bound(s, tenant)) == 1
    finally:
        s.close()


@pytest.mark.parametrize("how", ["another organisation's store not served", "its ending fails", "its reading faults"])
def test_an_earlier_session_that_cannot_be_ended_is_said_in_the_journal_and_the_sign_in_stands(
        url, clock, provider, lifted, monkeypatch, caplog, how):
    """C-2 (S-1): the browser's earlier session, of another organisation, that cannot be ended: the sign-in stands, and
    one line of the journal says so by the kind of the failure, naming no customer."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        beta = organisation(s, "Beta organisation", "beta-admin")
        c = client(application, https=True)
        assert local(c, "beta-admin@beta-organisation", PASSWORD).status_code == 303
        c, query = started(application, c=c)
        answer = provider.give(query, preferred_username="person@sign-in.example")
        if how == "another organisation's store not served":
            s._not_serve(beta, "older")
        elif how == "its ending fails":
            monkeypatch.setattr(s, "session_end", failing)
        else:
            real = s.session

            def faulting(t, digest):
                if t == beta:
                    raise KeyError(t)
                return real(t, digest)
            monkeypatch.setattr(s, "session", faulting)
        caplog.set_level(logging.INFO, logger="raqib2.server.web")
        seated = back(c, answer)
        assert seated.status_code == 200 and notice(seated) == words.SIGN_IN_BACK
        assert s.account_way(tenant, "person")["sub"] is not None
        assert recorded(s, tenant)[-1] == words.record_sso_signed_in("person@sign-in.example")
        kind = {"another organisation's store not served": "NotServed", "its ending fails": "StoreError",
                "its reading faults": "KeyError"}[how]
        lines = journal(caplog)
        assert lines.count(words.LOG_EARLIER_NOT_ENDED % kind) == 1, lines
        assert not any(w in line for line in lines for w in (tenant, beta, "Beta", "beta", "person")), lines
        monkeypatch.undo()
        monkeypatch.setattr(web, "now", clock)
        assert c.get("/fleet").status_code == 200
    finally:
        s.close()


def test_the_counts_of_a_sign_in_that_cannot_be_passed_do_not_refuse_it(url, clock, provider, lifted, monkeypatch,
                                                                        caplog):
    """C-2: what its start and its return counted, not forgotten where the directory fails: said in the journal; the
    sign-in stands (a count left ends by itself)."""
    got = installation(url, clock, provider)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        c, query = started(application)
        answer = provider.give(query, preferred_username="person@sign-in.example")
        caplog.set_level(logging.INFO, logger="raqib2.server.web")
        with monkeypatch.context() as m:
            m.setattr(s, "attempt_passed", failing)
            seated = back(c, answer)
        assert seated.status_code == 200 and c.get("/fleet").status_code == 200
        lines = journal(caplog)
        assert lines.count(words.LOG_COUNTS_NOT_PASSED % "StoreError") == 1, lines
        assert not any(tenant in line for line in lines), lines
    finally:
        s.close()


# --- C-3: the role before, from the write itself ---------------------------------------------------------------------

def test_the_line_of_a_role_changed_by_a_fresh_sign_in_holds_the_role_its_own_write_found(url, clock, provider, lifted,
                                                                                         monkeypatch):
    """C-3 (S-2): the role changed between the fresh sign-in's read and its write: its chained line says the role that
    was there when it wrote, and none is written where that is the role already."""
    got = installation(url, clock, provider, **ROLES)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        c, done = signed(application, provider, groups=["raqib-analysts"])
        assert done.status_code == 200
        changed = lambda role: lambda: s.account_role_set(  # noqa: E731
            tenant, "person", role, web.now(), ("alpha-admin", "changed beside it"))
        with monkeypatch.context() as m:
            read = after_read(m, s, "account", changed("auditor"))
            length = len(recorded(s, tenant))
            assert fresh(c, provider, "second-factor.begin", groups=["raqib-admins"]).status_code == 200
        assert read and recorded(s, tenant)[length:] == [
            "changed beside it", words.record_role_changed("person", "auditor", "administrator"),
            words.record_fresh("second-factor.begin")]
        with monkeypatch.context() as m:
            after_read(m, s, "account", changed("analyst"))
            length = len(recorded(s, tenant))
            assert fresh(c, provider, "second-factor.begin", groups=["raqib-analysts"]).status_code == 200
        assert recorded(s, tenant)[length:] == ["changed beside it", words.record_fresh("second-factor.begin")]
    finally:
        s.close()


# --- C-4: a code that was not judged ---------------------------------------------------------------------------------

def before_use(monkeypatch, s, method, change):
    """change() run once, just before the store takes a code: the account was read, its code found right."""
    real, done = getattr(s, method), []

    def use(*args, **kwargs):
        if not done:
            done.append(True)
            change()
        return real(*args, **kwargs)
    monkeypatch.setattr(s, method, use)
    return done


GONE = {"removed": lambda s, t, app: None,
        "removed and made again": lambda s, t, app: made_again(s, t, "admin-one", who="other", role="administrator"),
        "removed and made again, a factor on": lambda s, t, app: (
            made_again(s, t, "admin-one", who="other", role="administrator"), factor_put(s, app, t, "admin-one"))}


@pytest.mark.parametrize("when_", ["after its session was read", "before its code is taken"])
@pytest.mark.parametrize("how", sorted(GONE))
def test_a_code_for_an_account_removed_since_is_answered_in_the_one_words_and_is_no_wrong_code(
        url, clock, monkeypatch, how, when_):
    """C-4 (S-3): the account removed - and its name made again - after the pending session was read: a right code is
    answered in the one words of a refused sign-in, its cookie ended, and no line says a code was wrong."""
    got = console(url)
    s, alpha, admin, application = got["store"], got["alpha"], got["admin"], got["app"]
    try:
        key, _spare = turn_on(admin, clock)
        made_again(s, alpha, "other", role="administrator")
        c = client(application)
        assert sign_in(c, "Alpha organisation", "admin-one").headers["location"] == "/sign-in/code"
        page = c.get("/sign-in/code")

        def gone():
            clock.t += 1
            s.account_remove(alpha, "admin-one", web.now(), ("other", lambda said: "removed"))
            GONE[how](s, alpha, application)
        if when_ == "after its session was read":
            real, done = s.session, []

            def read(*args):
                row = real(*args)
                if not done:
                    done.append(gone())
                return row
            monkeypatch.setattr(s, "session", read)
            monkeypatch.setattr(s, "session_used", lambda *a, **k: None)   # touched as it was read, before it was gone
        else:
            done = before_use(monkeypatch, s, "factor_use", gone)
        length = len(recorded(s, alpha))
        refused = c.post("/sign-in/code", data={"form": form_of(page), "code": code_now(key)})
        monkeypatch.undo()
        monkeypatch.setattr(web, "now", clock)
        assert done and refused.status_code == 403 and escaped(words.SIGN_IN_REFUSED) in refused.text
        assert c.get("/fleet").headers["location"] == "/sign-in"
        said = recorded(s, alpha)[length:]
        assert words.RECORD_CODE_WRONG not in said and words.RECORD_SIGNED_IN not in said and "removed" in said
    finally:
        s.close()


@pytest.mark.parametrize("again", [False, True], ids=["removed", "removed and made again"])
def test_a_code_for_an_operator_removed_since_is_answered_in_the_one_words_and_is_no_wrong_code(
        url, clock, capsys, monkeypatch, again):
    p = provider_installation(url, clock, capsys)
    s, application, key = p["store"], p["app"], p["key"]
    try:
        operator_put(s)
        c = client(application)
        assert typed(c, "op-one@provider").headers["location"] == "/sign-in/code"
        page = c.get("/sign-in/code")

        def gone():
            s.operator_remove("op-one", "op-two")
            if again:
                operator_put(s, "op-one")
        done = before_use(monkeypatch, s, "operator_factor_use", gone)
        length = len(s.installation_record(limit=store.BATCH_MOST))
        refused = c.post("/sign-in/code", data={"form": form_of(page), "code": code_now(key)})
        assert done and refused.status_code == 403 and escaped(words.SIGN_IN_REFUSED) in refused.text
        assert c.get("/provider").headers["location"] == "/sign-in"
        assert len(s.installation_record(limit=store.BATCH_MOST)) == length
    finally:
        s.close()


def test_a_wrong_code_of_an_account_still_held_is_a_line_as_before(url, clock):
    """C-4's other side: a code judged by the account's key and not right is said as that, and is a line."""
    got = console(url)
    s, alpha, admin, application = got["store"], got["alpha"], got["admin"], got["app"]
    try:
        turn_on(admin, clock)
        c = client(application)
        sign_in(c, "Alpha organisation", "admin-one")
        length = len(recorded(s, alpha))
        refused = c.post("/sign-in/code", data={"form": form_of(c.get("/sign-in/code")), "code": "000000"})
        assert refused.status_code == 403 and escaped(words.FACTOR_CODE_REFUSED) in refused.text
        assert recorded(s, alpha)[length:] == [words.RECORD_CODE_WRONG]
    finally:
        s.close()


# --- C-5: no words say that nothing was written where that is not known ----------------------------------------------

def commit_lost(monkeypatch, one, done):
    """The next commit of that store's database fails at the commit itself - done: the database took it, and its answer
    was lost; else it was not taken. The driver's own failure, as the library gives it."""
    dialect, raised = one._engine.dialect, []
    real, driver = dialect.do_commit, dialect.loaded_dbapi

    def commit(connection):
        if raised:
            return real(connection)
        raised.append(True)
        if done:
            real(connection)
        raise driver.OperationalError("the connection was lost at the commit")
    monkeypatch.setattr(dialect, "do_commit", commit)
    return raised


@pytest.mark.parametrize("done", [True, False], ids=["the commit done", "the commit not done"])
def test_a_commit_whose_answer_is_lost_is_said_as_not_known_and_a_lock_refused_as_nothing_written(url, monkeypatch,
                                                                                                 done):
    """C-5: the store's own words: a failure at the commit itself says that the outcome is not known, and where to look;
    a write the database refused before it says, truly, that nothing was written. The kind of both is as before (what
    the endpoints' API answers by)."""
    s = store.make(url)
    try:
        tenant = organisation(s, "Alpha organisation", "alpha-admin")
        length = len(recorded(s, tenant))
        with monkeypatch.context() as m:
            raised = commit_lost(m, fx.store_of(s, tenant), done)
            with pytest.raises(store.Conflict) as got:
                s.record_add(tenant, "alpha-admin", "an act", web.now())
        assert raised and type(got.value) is store.Conflict
        said = flat(str(got.value))
        assert "not known" in said and "look" in said and not any(n in said for n in NOTHING), said
        assert (recorded(s, tenant)[length:] == ["an act"]) == done

        def busy(c, t):
            raise store.OperationalError("statement", {}, Exception("the database is locked"))
        with monkeypatch.context() as m:
            m.setattr(store.Store, "_lock", staticmethod(busy))
            with pytest.raises(store.Conflict, match="nothing of it was written - ask again") as got:
                s.record_add(tenant, "alpha-admin", "another act", web.now())
        assert "not known" not in str(got.value) and "another act" not in recorded(s, tenant)
        with monkeypatch.context() as m:   # the installation's own store, by its own road
            commit_lost(m, s._directory, done)
            with pytest.raises(store.Conflict, match="not known"):
                s.installation_record_add("alpha-admin", "an act of its own", web.now())
    finally:
        s.close()


@pytest.mark.parametrize("which", ["role", "remove"])
def test_an_account_s_act_whose_commit_is_lost_says_so_on_the_page_and_in_the_journal(url, clock, monkeypatch, caplog,
                                                                                      which):
    """C-5 (Q-7) and C-7 (B-4's words on the removal's act too): the act done, its answer lost - the page and the
    journal say that it is not known, and where to look; the journal names no customer and no account."""
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        for said in (words.LOG_ACCOUNT_ACT_FAILED, words.ACCOUNT_ACT_FAILED):
            assert "not known" in flat(said) and "accounts' page" in flat(said) and "record" in flat(said)
            assert not any(n in flat(said) for n in NOTHING), said
        value = {"role": dict(act="role", name="person", role="auditor"),
                 "remove": dict(act="remove", name="person", again_name="person")}[which]
        method = {"role": "account_role_set", "remove": "account_remove"}[which]
        real = getattr(s, method)

        def lost(*args, **kwargs):
            commit_lost(monkeypatch, fx.store_of(s, alpha), True)
            return real(*args, **kwargs)
        monkeypatch.setattr(s, method, lost)
        caplog.set_level(logging.ERROR, logger="raqib2.server.web")
        answered = act(admin, clock, "/accounts", **value)
        assert answered.status_code == 400 and escaped(words.ACCOUNT_ACT_FAILED) in answered.text
        assert not any(n in answered.text.lower() for n in NOTHING)
        held = s.account(alpha, "person")
        assert held is None if which == "remove" else held["role"] == "auditor"   # it was done, as the words allow
        lines = journal(caplog)
        assert lines.count(words.LOG_ACCOUNT_ACT_FAILED % "Conflict") == 1, lines
        assert not any(alpha in line or "person" in line for line in lines)
    finally:
        s.close()


def test_the_words_of_the_removal_s_act_where_the_store_failed(url, clock, monkeypatch):
    """C-7 (T-3, B-4): the removal's act failed before it wrote: the same words, and nothing of it done; a refusal of
    the removal still says that nothing was changed."""
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        before = kept(s, alpha)
        with monkeypatch.context() as m:
            m.setattr(s, "account_remove", failing)
            answered = act(admin, clock, "/accounts", act="remove", name="person", again_name="person")
        assert answered.status_code == 400 and escaped(words.ACCOUNT_ACT_FAILED) in answered.text
        assert not any(n in answered.text.lower() for n in NOTHING) and kept(s, alpha) == before
        refused = act(admin, clock, "/accounts", act="remove", name="nobody", again_name="nobody")
        assert refused.status_code == 400 and escaped(words.ACCOUNT_NOT_HELD) in refused.text
        assert "nothing was changed" in words.ACCOUNT_NOT_HELD
    finally:
        s.close()


def test_a_page_whose_act_s_commit_is_lost_does_not_say_that_nothing_was_changed(url, clock, monkeypatch):
    """C-5's first sentence on the other acts of the pages: an account added whose commit's answer was lost is not said
    as a name held already; a name held already still is."""
    got = console(url)
    s, alpha, admin = got["store"], got["alpha"], got["admin"]
    try:
        real, given = s.account_add, dict(role="analyst", password=PASSWORD, again=PASSWORD)

        def lost(*args, **kwargs):
            commit_lost(monkeypatch, fx.store_of(s, alpha), True)
            return real(*args, **kwargs)
        with monkeypatch.context() as m:
            m.setattr(s, "account_add", lost)
            answered = act(admin, clock, "/accounts", act="add", name="new-one", **given)
        assert answered.status_code == 400 and not any(n in answered.text.lower() for n in NOTHING)
        assert escaped(words.STORE_ACT_NOT_KNOWN) in answered.text and s.account(alpha, "new-one") is not None
        again = act(admin, clock, "/accounts", act="add", name="new-one", **given)
        assert again.status_code == 400 and escaped(words.ACCOUNT_HELD) in again.text
    finally:
        s.close()


def test_no_page_answers_a_store_s_failure_with_words_that_nothing_was_changed_unjudged():
    """C-5, walked: where web.py answers any error of the store's in words that say nothing was changed, the words go
    through not_known(), which says so only where it is known.
    What this walk cannot see (ADR-0024 D-11): words made by a function of words.py (it reads the constants alone);
    words that say it in none of the phrases it looks for (the first run's "not the one-time code of this
    installation"); words given outside the handler of the failure, or that a handler of another kind gives; whether
    the words of not_known()'s third argument are true of their page; and every file but web.py - the store's own
    words, removal.py's lines, the commands'. Those of Amendment D are held each by a test of its own
    (tests/test_accounts_p124.py, tests/test_stores_p124.py)."""
    with open(os.path.join(ROOT, "raqib2", "server", "web.py"), encoding="utf-8") as handle:
        tree = ast.parse(handle.read())
    wide = ("StoreError", "Conflict")
    wrong, judged = [], 0
    for node in ast.walk(tree):
        if not isinstance(node, ast.ExceptHandler) or node.type is None:
            continue
        kinds = [k.attr for k in (node.type.elts if isinstance(node.type, ast.Tuple) else [node.type])
                 if isinstance(k, ast.Attribute)]
        if not set(kinds) & set(wide):
            continue
        through = {id(n) for call in ast.walk(node) if isinstance(call, ast.Call) and getattr(
            call.func, "id", getattr(call.func, "attr", "")) == "not_known" for n in ast.walk(call)}
        for n in ast.walk(node):
            if isinstance(n, ast.Attribute) and getattr(n.value, "id", "") == "words" and isinstance(
                    getattr(words, n.attr), str):
                said = flat(getattr(words, n.attr))
                if any(w in said for w in NOTHING + ("nothing else was changed", "is not on", "did not take it")):
                    judged += 1
                    if id(n) not in through:
                        wrong.append((node.lineno, n.attr))
    assert wrong == [] and judged >= 15


# --- C-7: what the review asked tests of -----------------------------------------------------------------------------

def test_an_operator_whose_second_factor_was_turned_on_between_its_check_and_its_session_is_refused(url, clock, capsys,
                                                                                                    monkeypatch):
    """C-7 (T-3): its session would have been whole without its code: the one words, no session, no line; the next
    sign-in is asked its code."""
    p = provider_installation(url, clock, capsys)
    s, application = p["store"], p["app"]
    try:
        operator_put(s)
        c = client(application)
        page = c.get("/sign-in/local")
        real, done = web.password_digest, []

        def digest(password, salt, kind=None):
            got = real(password, salt, kind)
            if not done:
                done.append(True)
                s.operator_factor_begin("op-two", application.console.seal_as([store.PROVIDER_SUFFIX, "op-two"], TOTP),
                                        web.now())
                s.operator_factor_confirm("op-two", 1, [store.digest_of("spare %d" % n) for n in range(10)], web.now())
            return got
        monkeypatch.setattr(web, "password_digest", digest)
        length = len(s.installation_record(limit=store.BATCH_MOST))
        refused = c.post("/sign-in/local", data={"form": form_of(page), "name": "op-two@provider",
                                                 "password": PASSWORD})
        assert done and refused.status_code == 403 and escaped(words.SIGN_IN_REFUSED) in refused.text
        assert c.get("/provider").headers["location"] == "/sign-in"
        assert len(s.installation_record(limit=store.BATCH_MOST)) == length
        assert typed(client(application), "op-two@provider").headers["location"] == "/sign-in/code"
    finally:
        s.close()


@pytest.mark.parametrize("how", ["no account", "at the making", "no role"])
def test_a_refusal_on_the_provider_s_road_leaves_the_browser_s_earlier_session(url, clock, provider, lifted,
                                                                               monkeypatch, how):
    """C-7 (T-3): the browser holds a session of a local account; a sign-in through the provider refused - at its reads,
    at the making, or given no role - ends nothing of it; one that stands ends it."""
    got = installation(url, clock, provider, **ROLES)
    s, tenant, application = got["store"], got["tenant"], got["app"]
    try:
        person(s, tenant)
        beta = organisation(s, "Beta organisation", "beta-admin")
        c = client(application, https=True)
        assert local(c, "beta-admin@beta-organisation", PASSWORD).status_code == 303
        form = s.session(beta, store.digest_of(c.cookies["__Host-raqib2_session"].partition(".")[2]))["form"]

        def tried(**claims):
            _c, query = started(application, c=c)
            return back(c, provider.give(query, **claims))
        with monkeypatch.context() as m:
            if how == "at the making":
                after_read(m, s, "account", lambda: s.account_remove(tenant, "person", web.now(), (
                    "alpha-admin", lambda said: "removed")))
            refused = tried(groups=["nothing-matched"] if how == "no role" else ["raqib-analysts"],
                            preferred_username="nobody@sign-in.example" if how == "no account" else
                            "person@sign-in.example")
        assert refused.status_code == 403
        page = c.get("/fleet")
        assert page.status_code == 200 and form in page.text   # the same session, of the same organisation
        if how == "at the making":
            person(s, tenant)
        digest = store.digest_of(c.cookies["__Host-raqib2_session"].partition(".")[2])
        assert tried(groups=["raqib-analysts"], preferred_username="person@sign-in.example").status_code == 200
        assert s.session(beta, digest) is None and c.get("/fleet").status_code == 200
    finally:
        s.close()


def test_readme_says_what_a_first_sign_in_rests_on_and_what_is_not_known():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        readme = " ".join(handle.read().split())
    for said in ("Made stricter once more (ADR-0024 Amendment C, P12.3)",
                 "kept under that person's name at the provider", "are one write, all or none",
                 "and the sign-in stands", "a code that was not judged is no wrong code",
                 "it is not known whether the write was taken"):
        assert said in readme, said
