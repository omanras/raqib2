"""ADR-0008, decision 7's tests, and its Amendment A's: signing in by name, the provider's master page, entering a
customer and leaving it, the second factor turned on, off and reset, the installation's own record. The app runs in
process under starlette's test client; the clock is the console's one clock function, replaced; every code is worked
here from the key the page showed, by RFC 6238; the server's key is made at the tests' run. Every test but the
vector's runs on SQLite and on each database RAQIB2_TEST_DATABASES names; none skips."""

import base64
import os
import re

import server_fixtures as fx
from raqib2 import cli
from raqib2.server import api, copy, store, web, words
from test_server_web import (FACTOR_KEY, PAGES, PASSWORD, add_account, client, clock, escaped,  # noqa: F401
                             fast_digests, fill, first_run, form_of, made, url)

KEY = re.compile(r'<code class="made">([A-Z2-7]{32})</code>')
SPARE = re.compile(r"<li><code>([0-9a-f]{16})</code></li>")
MADE = re.compile(r'<code class="made">([A-Za-z0-9_.-]{30,})</code>')   # ADR-0023: TENANT.CODE
NOTICE = re.compile(r'<p class="notice[^"]*"[^>]*>(.*?)</p>', re.S)


def code_now(key):
    return web.totp(key, int(web.seconds(web.now()) // web.STEP))


def wrong_code(key):
    held = {web.totp(key, n) for n in web.steps(web.seconds(web.now()))}
    return next(c for c in ("000000", "111111", "222222", "333333") if c not in held)


def typed(c, name, password=PASSWORD):
    return fx.signed_in(c, name, password)   # ADR-0022: the name first, then the password page


def give_code(c, code):
    page = c.get("/sign-in/code")
    return c.post("/sign-in/code", data={"form": form_of(page), "code": code})


def act(c, clock, path, key=None, **data):
    """A guarded act: the own password again, and the code where a key is given; the clock then moves a step, so
    that the next code is of a step not taken."""
    page = c.get(path)
    base = {"form": form_of(page), "mine": PASSWORD}
    if key is not None:
        base["code"] = code_now(key)
    got = c.post(path, data=dict(base, **data))
    clock.t += web.STEP
    return got


def turn_on(c, clock):
    page = c.get("/second-factor")
    got = c.post("/second-factor", data={"form": form_of(page), "act": "begin", "mine": PASSWORD})
    key = KEY.search(got.text).group(1)
    assert "otpauth://totp/" in got.text and "secret=" + key in got.text and "<img" not in got.text
    clock.t += web.STEP
    done = c.post("/second-factor", data={"form": form_of(page), "act": "confirm", "code": code_now(key)})
    assert done.status_code == 200 and escaped(words.FACTOR_CONFIRMED) in done.text
    spare = SPARE.findall(done.text)
    assert len(spare) == store.SPARE_CODES == 10
    clock.t += web.STEP
    return key, spare


def source(n):
    return {"client": ("192.0.2.%d" % n, 50000)}


def provider_installation(url, clock, capsys):
    """`server init --provider`: the organisation's administrator and the first operator made on the first-run
    page; the operator signed in, its second factor turned on, as it must be before any other page."""
    assert cli.main(["server", "init", "--db", url, "--organisation", "Alpha organisation", "--provider"]) == 0
    said = capsys.readouterr().out.splitlines()
    assert "NAME@alpha-organisation" in said[0] and "NAME@provider" in said[1]
    s = store.open(url)
    application = web.app(s, factor_key=FACTOR_KEY)
    admin = client(application)
    assert first_run(admin, said[-1]).status_code == 200
    done = first_run(client(application), said[2], name="op-one")
    assert done.status_code == 200 and "op-one@provider" in done.text
    op = client(application, **source(50))
    assert typed(op, "op-one@provider").headers["location"] == "/provider"
    assert op.get("/provider").headers["location"] == "/second-factor"   # required from the first sign-in
    assert op.get("/fleet").headers["location"] == "/second-factor"
    key, spare = turn_on(op, clock)
    return {"store": s, "app": application, "admin": admin, "op": op, "key": key, "spare": spare}


def test_the_code_is_rfc_6238_by_the_standard_library_within_one_step_either_side():
    key = base64.b32encode(b"12345678901234567890").decode("ascii")   # RFC 6238's own test key (SHA1)
    assert web.totp(key, 59 // 30) == "287082" and web.totp(key, 1111111109 // 30) == "081804"
    assert web.totp(key, 1234567890 // 30) == "005924"
    assert web.steps(90) == [4, 3, 2] and web.steps(0) == [1, 0]
    assert web.otpauth("ABCDEFGHIJKLMNOP", "op-one@provider").startswith(
        "otpauth://totp/Raqib%202%3Aop-one%40provider?secret=ABCDEFGHIJKLMNOP&")


def test_a_person_signs_in_by_name_at_suffix_and_every_failure_is_one_answer_by_the_same_calls(url, clock,
                                                                                              monkeypatch):
    s, code, application = made(url)
    try:
        assert first_run(client(application), code).status_code == 200
        page = client(application).get("/sign-in").text
        assert "suffix" not in page and "provider" not in page.lower()   # A-6: one organisation alone, said nowhere
        assert typed(client(application), "alpha-admin").status_code == 303   # one organisation alone (C-1)
        assert typed(client(application), "alpha-admin@Alpha-Organisation ").status_code == 303
        s.tenant_add(store.new_tenant_id(), "Beta organisation", clock(), suffix="beta")
        add_account(s, s.tenant_signing("beta"), "beta-admin", "administrator")
        assert "name@suffix" in client(application).get("/sign-in").text   # several: the suffix is spoken of
        calls, kinds = [], []
        for name in ("tenant_signing", "attempt", "account", "operator"):
            for cls in [c for c in (store.Store, store.Directory) if name in vars(c)]:   # ADR-0023: as held
                method = vars(cls)[name]
                monkeypatch.setattr(cls, name, lambda self, *a, _m=method, _n=name, **k: calls.append(_n) or _m(
                    self, *a, **k))
        real = web.password_digest
        monkeypatch.setattr(web, "password_digest", lambda p, salt, kind=None: kinds.append(kind) or real(p, salt, kind))
        seen = []
        for n, name in enumerate(("alpha-admin", "alpha-admin@beta", "beta-admin@alpha-organisation",
                                  "alpha-admin@gamma", "alpha-admin@provider", "alpha-admin@Not A Suffix!",
                                  "beta-admin@beta")):
            c = client(application, **source(10 + n))
            form = form_of(c.get("/sign-in/local"))
            calls.clear()
            refused = c.post("/sign-in/local", data={"form": form, "name": name, "password": PASSWORD if n < 6 else
                                               "not the password at all"})
            assert refused.status_code == 403 and NOTICE.search(refused.text).group(1) == words.SIGN_IN_REFUSED, name
            seen.append(["account" if m == "operator" else m for m in calls])   # the directory read in its place
        assert all(x == seen[0] for x in seen) and seen[0][:3] == ["tenant_signing", "attempt", "account"]
        assert set(kinds) == {web.kdf()}
        good = client(application)
        assert typed(good, "beta-admin@beta").headers["location"] == "/overview"
        assert "Beta organisation" in good.get("/fleet").text
        nobody = client(application)
        for path in ("/sign-in", "/first-run", "/sign-in/code", "/provider", "/", "/second-factor", "/provider/record"):
            got = nobody.get(path)
            text = got.text + str(got.headers)
            assert not [m for m in ("Alpha organisation", "Beta organisation", "alpha-organisation", "@beta")
                        if m in text], path
        assert good.get("/provider").status_code == 404 and good.get("/provider/record").status_code == 404
    finally:
        s.close()


def test_the_operator_sees_every_customer_makes_and_withdraws_its_code_and_enters_one_each_in_its_record(
        url, tmp_path, clock, capsys):
    p = provider_installation(url, clock, capsys)
    s, application, admin, op, key = p["store"], p["app"], p["admin"], p["op"], p["key"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        endpoint = fill(s, alpha, tmp_path, "alpha", clock())
        listing = op.get("/provider")
        assert listing.status_code == 200 and "Alpha organisation" in listing.text and "alpha-organisation" in (
            listing.text) and words.customer_alarms(2, 0) in listing.text and words.CODE_STATES["taken"] in listing.text
        for path in PAGES:
            assert op.get(path).headers["location"] == "/provider", path   # not entered: every tenant page refuses
        added = act(op, clock, "/provider", key, act="customer", name="Beta organisation", suffix="beta")
        assert added.status_code == 200 and escaped(words.customer_added("beta")) in added.text
        beta = s.tenant_signing("beta")
        assert [r["what"] for r in s.record(beta)] == [words.record_customer_made("op-one")]
        first_code = MADE.search(added.text).group(1)
        withdrawn = op.post("/provider", data={"form": form_of(op.get("/provider")), "act": "withdraw", "tenant": beta})
        assert withdrawn.status_code == 200 and escaped(words.CODE_WITHDRAWN) in withdrawn.text
        assert first_run(client(application), first_code, name="beta-admin").status_code == 403   # the one answer
        remade = act(op, clock, "/provider", key, act="code", tenant=beta)
        assert remade.status_code == 200 and escaped(words.customer_code_made("beta")) in remade.text
        b = client(application)
        assert first_run(b, MADE.search(remade.text).group(1), name="beta-admin").status_code == 200
        assert act(op, clock, "/provider", key, act="code", tenant=beta).status_code == 400   # taken: no other
        assert typed(b, "beta-admin@beta").headers["location"] == "/overview"
        assert b.get("/provider").status_code == 404   # a customer's administrator has no master page
        searched = op.get("/provider?q=BETA").text
        assert "Beta organisation" in searched and "Alpha organisation" not in searched
        form = form_of(op.get("/provider"))
        assert op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": alpha}).headers[
            "location"] == "/overview"
        banner = escaped(words.entered("Alpha organisation", "auditor", "op-one"))
        for path in PAGES:
            text = op.get(path).text
            assert banner in text and "Beta organisation" not in text and "beta-admin" not in text, path
        assert endpoint in op.get("/fleet").text
        refused = op.post("/accounts", data={"form": form, "name": "x-one", "role": "auditor", "password": PASSWORD,
                                             "again": PASSWORD, "mine": PASSWORD})
        assert refused.status_code == 403   # an auditor changes nothing
        assert op.post("/provider", data={"form": form, "act": "leave"}).headers["location"] == "/provider"
        assert op.get("/fleet").headers["location"] == "/provider"
        whats = [r["what"] for r in s.record(alpha)]
        assert words.record_entered("op-one", "auditor", "") in whats and words.record_left("op-one", "auditor") in whats
        reason = "the customer's ticket 42"
        for data in ({"mine": PASSWORD, "code": code_now(key)},                                # no reason
                     {"reason": reason, "mine": "not the password at all", "code": code_now(key)},
                     {"reason": reason, "mine": PASSWORD, "code": wrong_code(key)},
                     {"reason": "x" * 300 + chr(7), "mine": PASSWORD, "code": code_now(key)}):   # the whole reason
            bad = op.post("/provider", data=dict(data, form=form, act="enter", role="administrator", tenant=alpha))
            assert bad.status_code == 403 and escaped(words.ENTER_REFUSED) in bad.text, data
            assert s.operator_entries("op-one") == []
        clock.t += web.STEP
        inside = act(op, clock, "/provider", key, act="enter", role="administrator", tenant=alpha, reason=reason)
        assert inside.headers["location"] == "/overview"
        banner = escaped(words.entered("Alpha organisation", "administrator", "op-one"))
        for path in PAGES:
            text = op.get(path).text
            assert banner in text and "Beta organisation" not in text, path
        made_ = act(op, clock, "/accounts", key, name="alpha-two", role="analyst", password=PASSWORD, again=PASSWORD)
        assert made_.status_code == 200 and words.ACCOUNT_ADDED in made_.text
        assert op.post("/sign-out", data={"form": form}).headers["location"] == "/sign-in"
        whats = [(r["who"], r["what"]) for r in s.record(alpha)]
        assert ("op-one@provider", words.record_entered("op-one", "administrator", reason)) in whats
        assert ("op-one@provider", words.record_account_added("alpha-two", "analyst")) in whats
        assert whats[-1] == ("op-one@provider", words.record_left("op-one", "administrator"))
        assert not [w for w in [r["what"] for r in s.record(beta)] if "entered" in w]
        assert typed(admin, "alpha-admin@alpha-organisation").status_code == 303
        assert escaped(reason) in admin.get("/record").text   # where the customer's administrators read it
        assert typed(op, "op-one@provider").headers["location"] == "/sign-in/code"
        before = op.cookies.get("raqib2_session")
        assert op.get("/provider").headers["location"] == "/sign-in"   # the code first
        assert give_code(op, p["spare"][0]).headers["location"] == "/provider"
        assert op.cookies.get("raqib2_session") != before   # A-3: the session's value made anew
        own = op.get("/provider/record")
        assert own.status_code == 200 and s.installation_record_check() == []
        for what in (words.record_first_operator("op-one"), words.RECORD_FACTOR_ON, words.RECORD_SIGNED_IN,
                     words.RECORD_SIGNED_OUT, words.record_customer_added("beta"),
                     words.record_customer_code("beta", "withdrawn"), words.record_customer_code("beta", "made")):
            assert escaped(what) in own.text, what
        again = client(application, **source(53))
        assert typed(again, "op-one@provider").headers["location"] == "/sign-in/code"
        assert give_code(again, p["spare"][0]).status_code == 403   # a spare code is good once
        assert s.installation_record()[-1]["what"] == words.RECORD_CODE_WRONG   # A-7
    finally:
        s.close()


def test_an_entry_always_has_its_leaving_one_customer_at_a_time_and_an_operator_is_removed(url, clock, capsys):
    p = provider_installation(url, clock, capsys)
    s, application, op, key = p["store"], p["app"], p["op"], p["key"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        act(op, clock, "/provider", key, act="customer", name="Beta organisation", suffix="beta")
        beta = s.tenant_signing("beta")
        coded = act(op, clock, "/provider", key, act="operator")
        assert coded.status_code == 200 and escaped(words.OPERATOR_CODE_MADE) in coded.text
        code = MADE.search(coded.text).group(1)
        assert first_run(client(application), code, name="op@two").status_code == 400   # A-4: no @ in a name
        assert first_run(client(application), code, name="op-two").status_code == 200   # its own password
        two = client(application, **source(52))
        assert typed(two, "op-two@provider").headers["location"] == "/provider"
        turn_on(two, clock)
        form2 = form_of(two.get("/provider"))
        assert two.post("/provider", data={"form": form2, "act": "enter", "role": "auditor", "tenant": alpha}).headers[
            "location"] == "/overview"
        removed = act(op, clock, "/provider", key, act="remove", name="op-two")
        assert removed.status_code == 200 and escaped(words.OPERATOR_REMOVED) in removed.text
        assert s.record(alpha)[-1]["what"] == words.record_left("op-two", "auditor")   # its leaving, written first
        assert two.get("/fleet").headers["location"] == "/sign-in"
        assert act(op, clock, "/provider", key, act="remove", name="op-one").status_code == 400   # never itself
        own = [r["what"] for r in s.installation_record()]
        assert words.record_operator_made("op-two", "op-one") in own and words.record_operator_removed("op-two") in own
        form = form_of(op.get("/provider"))
        assert op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": alpha}).headers[
            "location"] == "/overview"
        other = client(application, **source(51))
        assert typed(other, "op-one@provider").headers["location"] == "/sign-in/code"
        assert give_code(other, code_now(key)).headers["location"] == "/provider"
        clock.t += web.STEP
        form = form_of(other.get("/provider"))
        assert other.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": beta}).headers[
            "location"] == "/overview"
        assert s.record(alpha)[-1]["what"] == words.record_left("op-one", "auditor")   # one customer at a time
        assert op.get("/fleet").headers["location"] == "/provider"
        entries = s.operator_entries("op-one")
        assert [e["tenant"] for e in entries] == [beta]
        bound = entries[0]["digest"]
        assert s.operator_enter(bound, alpha, None) is False and s.operator_session(bound)["tenant"] == beta
        assert s.operator_session_end(bound) == 0   # a session in a customer is left first, never ended as it is
        old = "2000-01-01T00:00:00.000Z"
        for n in range(store.SESSIONS_MOST + 2):   # the cap and the sweep end sessions in no customer alone
            s.operator_session_add(("%02x" % n) * 32, "op-one", "form-value-%d" % n, clock(), old, old)
        assert s.operator_session(bound)["tenant"] == beta
        clock.t += web.SESSION_IDLE + 1
        api.Timer(s, application.console).tick()   # the server's timer leaves a lapsed entry, its leaving written
        assert s.operator_entries("op-one") == [] and s.operator_session(bound) is None
        assert s.record(beta)[-1]["what"] == words.record_left("op-one", "auditor", True)
    finally:
        s.close()


def test_an_account_s_second_factor_is_asked_never_twice_counted_turned_off_reset_and_required(url, clock):
    s, code, application = made(url)
    try:
        c = client(application)
        assert first_run(c, code).status_code == 200
        assert typed(c, "alpha-admin").status_code == 303
        tenant = s.tenant_named("Alpha organisation")
        page = c.get("/second-factor")
        assert c.post("/second-factor", data={"form": form_of(page), "act": "begin",
                                              "mine": "not the password at all"}).status_code == 403   # guarded
        assert s.account(tenant, "alpha-admin")["factor_pending"] is None
        key, spare = turn_on(c, clock)
        held = s.account(tenant, "alpha-admin")["factor_key"]
        assert key not in held and len(held) > 40   # A-5: kept sealed, never in plain
        assert words.RECORD_FACTOR_ON in [r["what"] for r in s.record(tenant)]
        data = {"name": "alpha-analyst", "role": "analyst", "password": PASSWORD, "again": PASSWORD, "mine": PASSWORD}
        form = form_of(c.get("/accounts"))
        assert c.post("/accounts", data=dict(data, form=form)).status_code == 403   # the code as well
        used = code_now(key)
        assert c.post("/accounts", data=dict(data, form=form, code=used)).status_code == 200
        assert c.post("/accounts", data=dict(data, form=form, name="alpha-x", code=used)).status_code == 403   # twice
        slowed = [c.post("/accounts", data=dict(data, form=form, name="alpha-x", code=wrong_code(key))).status_code
                  for _ in range(3)]
        assert slowed[-1] == 429 and set(slowed) <= {403, 429}   # A-3: codes at a guarded act counted as at sign-in
        assert c.post("/accounts", data=dict(data, form=form, name="alpha-x", code=code_now(key))).status_code == 429
        clock.t += web.STEP
        fresh = client(application, **source(60))
        assert typed(fresh, "alpha-admin").headers["location"] == "/sign-in/code"
        assert fresh.get("/fleet").headers["location"] == "/sign-in"
        assert give_code(fresh, used).status_code == 403
        assert s.record(tenant)[-1]["what"] == words.RECORD_CODE_WRONG   # A-7: a right password, a code not right
        assert give_code(fresh, spare[0]).headers["location"] == "/overview"
        late = client(application, **source(61))
        assert typed(late, "alpha-admin").headers["location"] == "/sign-in/code"
        clock.t += 200
        assert late.get("/sign-in/code").status_code == 200   # a visit does not renew the five minutes
        clock.t += web.CODE_MOST - 199
        assert late.get("/sign-in/code").headers["location"] == "/sign-in"   # A-3: five minutes from its making
        named = act(fresh, clock, "/accounts", key, name="x@provider", role="analyst", password=PASSWORD,
                    again=PASSWORD)
        assert named.status_code == 400 and words.NAME_AT in named.text   # A-4
        off = act(fresh, clock, "/second-factor", act="off", code=spare[1])
        assert off.status_code == 200 and escaped(words.FACTOR_TURNED_OFF) in off.text
        assert s.account(tenant, "alpha-admin")["factor_key"] is None
        assert words.RECORD_FACTOR_OFF in [r["what"] for r in s.record(tenant)]
        analyst = client(application, **source(62))
        assert typed(analyst, "alpha-analyst").headers["location"] == "/overview"
        turn_on(analyst, clock)
        reset = act(fresh, clock, "/accounts", act="reset", name="alpha-analyst")
        assert reset.status_code == 200 and escaped(words.FACTOR_RESET) in reset.text
        assert s.account(tenant, "alpha-analyst")["factor_key"] is None
        assert words.record_factor_reset("alpha-analyst", "alpha-admin") in [r["what"] for r in s.record(tenant)]
        required = act(fresh, clock, "/accounts", act="require", required="on")
        assert required.status_code == 200 and words.REQUIRED_SET in required.text
        assert s.tenant(tenant)["factor"] == 1
        assert analyst.get("/fleet").headers["location"] == "/second-factor"
        assert words.FACTOR_MUST in analyst.get("/second-factor").text
    finally:
        s.close()


def test_the_server_s_own_command_and_the_server_s_key_a_file_of_its_own(url, tmp_path, clock, capsys):
    s, code, application = made(url)
    try:
        c = client(application)
        assert first_run(c, code).status_code == 200
        assert typed(c, "alpha-admin").status_code == 303
        tenant = s.tenant_named("Alpha organisation")
        turn_on(c, clock)
        assert cli.main(["server", "factor-reset", "--db", url, "--account", "alpha-admin"]) == 0
        assert s.account(tenant, "alpha-admin")["factor_key"] is None
        assert s.record(tenant)[-1]["who"] == words.SERVER_COMMAND
        assert s.record(tenant)[-1]["what"] == words.record_server_command(words.record_factor_reset(
            "alpha-admin", words.SERVER_COMMAND))
        add_account(s, tenant, "alpha-second", "administrator")
        assert cli.main(["server", "factor-reset", "--db", url, "--account", "alpha-admin"]) == 2
        assert cli.main(["server", "operator-code", "--db", url]) == 2   # no provider here
        path = tmp_path / "factor.key"
        assert cli.main(["server", "factor-key", "--make", str(path)]) == 0
        held = path.read_bytes()
        assert web.factor_key_read(str(path)) == held.strip()   # its mode, 0600: tests/test_server_posix.py
        assert cli.main(["server", "factor-key", "--make", str(path)]) == 0 and path.read_bytes() == held
        bare = client(web.app(s))   # a console given no key
        assert typed(bare, "alpha-admin").status_code == 303
        page = bare.get("/second-factor")
        assert escaped(words.FACTOR_NO_KEY) in page.text
        assert bare.post("/second-factor", data={"form": form_of(page), "act": "begin",
                                                 "mine": PASSWORD}).status_code == 400
        assert s.account(tenant, "alpha-admin")["factor_pending"] is None
        page = c.get("/second-factor")
        assert c.post("/second-factor", data={"form": form_of(page), "act": "begin", "mine": PASSWORD}).status_code == 200
        assert s.account(tenant, "alpha-admin")["factor_pending"] is not None
        clock.t += store.PENDING_MOST + 1
        api.Timer(s).tick()   # A-5: a key made and not confirmed is cleared after ten minutes
        assert s.account(tenant, "alpha-admin")["factor_pending"] is None
        first = c.get("/first-run")
        assert first.status_code == 200 and "provider" not in first.text.lower()   # A-6
        assert first_run(c, "no such code at all").status_code == 403
    finally:
        s.close()


def test_the_provider_s_last_operator_is_reset_by_the_server_s_command_and_a_customer_s_code_ends(url, clock,
                                                                                                  capsys):
    p = provider_installation(url, clock, capsys)
    s, application, op, key = p["store"], p["app"], p["op"], p["key"]
    try:
        assert cli.main(["server", "operator-code", "--db", url]) == 2   # it has an operator
        assert cli.main(["server", "factor-reset", "--db", url, "--operator", "op-one"]) == 0
        assert s.operator("op-one")["factor_key"] is None
        assert s.installation_record()[-1]["who"] == words.SERVER_COMMAND
        assert op.get("/provider").headers["location"] == "/second-factor"   # required again
        key, _spare = turn_on(op, clock)
        added = act(op, clock, "/provider", key, act="customer", name="Gamma organisation", suffix="gamma")
        code = MADE.search(added.text).group(1)
        assert first_run(client(application), code).status_code == 200
        added = act(op, clock, "/provider", key, act="customer", name="Delta organisation", suffix="delta")
        code = MADE.search(added.text).group(1)
        clock.t += store.CODE_DAYS * 86400 + 1
        late = first_run(client(application), code, name="delta-admin")
        assert late.status_code == 403 and words.FIRST_RUN_REFUSED in late.text   # A-6: it ended
        assert typed(op, "op-one@provider").headers["location"] == "/sign-in/code"
        assert give_code(op, code_now(key)).headers["location"] == "/provider"
        assert words.CODE_STATES["ended"] in op.get("/provider?q=delta").text
    finally:
        s.close()


def test_a_new_operator_s_code_is_shown_open_taken_ended_and_withdrawn_and_a_refusal_says_entered(url, clock, capsys):
    """ADR-0008 B-5: a new operator's code on the master page as a customer's is - open, taken, ended - and withdrawn
    there; B-6: a page that refuses or fails says that the operator is entered, as every other page does."""
    p = provider_installation(url, clock, capsys)
    s, application, op, key = p["store"], p["app"], p["op"], p["key"]
    try:
        first = MADE.search(act(op, clock, "/provider", key, act="operator").text).group(1)
        second = MADE.search(act(op, clock, "/provider", key, act="operator").text).group(1)
        listed = op.get("/provider").text
        assert escaped(words.OPERATOR_CODES) in listed and listed.count(">%s<" % words.CODE_STATES["open"]) >= 2
        assert first not in listed and second not in listed   # the code itself is shown once, at its making
        assert first_run(client(application), first, name="op-two").status_code == 200
        digest = store.digest_of(second)
        assert digest in listed and op.post("/provider", data={"form": form_of(op.get("/provider")),
                                                               "act": "operator-withdraw", "which": digest}).status_code == 200
        assert first_run(client(application), second, name="op-three").status_code == 403   # withdrawn: the one answer
        states = {c["digest"]: web.operator_code_state(c, web.now()) for c in s.operator_codes()}
        assert states == {store.digest_of(first): "taken", digest: "withdrawn"}
        assert web.operator_code_state(dict(s.operator_codes()[0], used=None, ends="2000-01-01T00:00:00.000Z"),
                                       web.now()) == "ended"
        again = op.post("/provider", data={"form": form_of(op.get("/provider")), "act": "operator-withdraw",
                                           "which": digest})
        assert again.status_code == 400 and escaped(words.CODE_NOT_OPEN_OPERATOR) in again.text
        assert words.RECORD_OPERATOR_CODE_WITHDRAWN in [r["what"] for r in s.installation_record()]
        alpha = s.tenant_named("Alpha organisation")
        plain = op.get("/endpoint?name=not-there.example")   # not entered: every tenant page sends it home
        assert plain.status_code == 303 and plain.headers["location"] == "/provider"
        s.operator_code_add(store.digest_of("an ended code"), "2026-01-01T00:00:00.000Z", "2026-01-08T00:00:00.000Z",
                            "op-one")
        assert '<td data-label="%s">%s</td>' % (words.STATE, words.CODE_STATES["ended"]) in op.get(
            "/provider").text   # C-7: ended, on the page
        form = form_of(op.get("/provider"))
        assert op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": alpha}).headers[
            "location"] == "/overview"
        digest = store.digest_of(op.cookies.get("raqib2_session").split(".", 1)[1])
        used = s.operator_session(digest)["used"]
        clock.t += 5
        refused = op.get("/no-page-of-the-console")   # a refusal the route itself gives: no page bound the session
        assert refused.status_code == 404 and escaped(words.entered("Alpha organisation", words.ROLES["auditor"],
                                                                    "op-one")) in refused.text
        assert 'name="act" value="leave"' in refused.text   # C-5: the way out, as every page has
        assert s.operator_session(digest)["used"] == used   # and showing it wrote nothing
        assert "inside" not in client(application).get("/endpoint?name=x").text
    finally:
        s.close()


def test_a_key_the_server_s_key_does_not_open_is_said_as_that_and_no_attempt_is_counted(url, clock, capsys):
    """ADR-0008 C-1: to the person, in the record, at the console's start and on the operators' page; never "code
    not right"; a spare code needs no key and is taken."""
    p = provider_installation(url, clock, capsys)
    s, key, spare = p["store"], p["key"], p["spare"]
    try:
        assert p["app"].console.unopened is False
        other = web.app(s, factor_key=web.Fernet.generate_key())
        assert other.console.unopened is True
        op = client(other, **source(61))
        typed(op, "op-one@provider")
        before = [r["what"] for r in s.installation_record()]
        for _ in range(web.FREE_ATTEMPTS + 2):   # never slowed: no attempt is counted
            got = give_code(op, code_now(key))
            assert got.status_code == 403 and escaped(words.FACTOR_UNOPENED) in got.text
        said = [r["what"] for r in s.installation_record()][len(before):]
        assert said == [words.RECORD_FACTOR_UNOPENED] * (web.FREE_ATTEMPTS + 2)
        assert give_code(op, spare[0] if isinstance(spare, list) else spare).headers["location"] == "/provider"
        assert escaped(words.FACTOR_KEYS_UNOPENED) in op.get("/provider").text
        assert escaped(words.FACTOR_KEYS_UNOPENED) not in p["op"].get("/provider").text
    finally:
        s.close()


def test_a_leaving_and_an_entry_are_each_one_write_and_one_customer_at_a_time(url, clock, capsys, monkeypatch):
    """ADR-0008 C-2, C-3: the leaving reads the binding in its own write; an entry leaves every other entry in the
    same write; a lapse that fails is logged and the timer goes on."""
    p = provider_installation(url, clock, capsys)
    s, op, key = p["store"], p["op"], p["key"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        act(op, clock, "/provider", key, act="customer", name="Beta organisation", suffix="beta")
        beta = s.tenant_signing("beta")
        who, whats = words.operator_who("op-one"), web.Console.left_words("op-one")
        one, two, old = "a1" * 32, "b2" * 32, "c3" * 32
        for digest in (one, two):
            s.operator_session_add(digest, "op-one", "a-form-value-of-the-test", web.now(), web.now(), web.now())
        assert s.operator_enter_one(one, "op-one", alpha, "auditor", None, web.now(), who, "entered alpha", whats)
        assert s.operator_enter_one(two, "op-one", beta, "auditor", None, web.now(), who, "entered beta", whats)
        assert [e["tenant"] for e in s.operator_entries("op-one")] == [beta]   # one customer at a time
        assert [r["what"] for r in s.record(alpha)][-2:] == ["entered alpha", whats["auditor"]]
        assert s.operator_leave(two, web.now(), who, whats) == {"tenant": beta, "role": "auditor"}
        assert s.operator_leave(two, web.now(), who, whats) is None   # read in its write: left once
        assert [r["what"] for r in s.record(beta)].count(whats["auditor"]) == 1
        assert s.operator_leave(one, web.now(), who, whats, end=True) is None and s.operator_session(one) is None
        s.operator_session_add(old, "op-one", "a-form-value-of-the-test", "2026-01-01T00:00:00.000Z",
                               "2025-12-01T00:00:00.000Z", "2025-12-01T00:00:00.000Z")
        s.operator_enter_one(old, "op-one", alpha, "auditor", None, web.now(), who, "entered alpha", whats)
        real = store.Stores.operator_leave   # ADR-0023: the router's, across the directory and the store

        def failing(*_a, **_k):
            raise store.Conflict("busy (a test)")
        monkeypatch.setattr(store.Stores, "operator_leave", failing)
        assert p["app"].console.lapse(web.now()) == 0   # C-3: logged, and the rest goes on
        monkeypatch.setattr(store.Stores, "operator_leave", real)
        assert p["app"].console.lapse(web.now()) == 1 and s.operator_session(old) is None
        assert [r["what"] for r in s.record(alpha)][-1] == web.Console.left_words("op-one", True)["auditor"]
        # ADR-0008 D-1: a lapse is judged in the write that ends it - a session used since it was read lapsed is
        # left as it is, bound, with no leaving written (one, idle past SESSION_IDLE, then used); the timer then
        # ends nothing
        idle, t_ = "d4" * 32, web.seconds(web.now())
        s.operator_session_add(idle, "op-one", "a-form-value-of-the-test", web.written(t_ - web.SESSION_IDLE - 60),
                               "2025-12-01T00:00:00.000Z", "2025-12-01T00:00:00.000Z")   # made and used then
        s.operator_enter_one(idle, "op-one", alpha, "auditor", None, web.now(), who, "entered alpha", whats)
        bounds = (web.written(t_ - web.SESSION_IDLE), web.written(t_ - web.SESSION_MOST))
        assert [r["digest"] for r in s.operator_sessions_lapsed(*bounds)] == [idle]
        record = [r["what"] for r in s.record(alpha)]
        s.operator_session_used(idle, web.now())
        assert s.operator_leave(idle, web.now(), who, web.Console.left_words("op-one", True), end=True,
                                lapsed=bounds) is False
        assert s.operator_session(idle)["tenant"] == alpha and [r["what"] for r in s.record(alpha)] == record
        assert p["app"].console.lapse(web.now()) == 0 and s.operator_session(idle)["tenant"] == alpha
        # C-4: a copy taken while entered writes that leaving where it arrives
        s.operator_enter_one(one if s.operator_session(one) else two, "op-one", beta, "auditor", None, web.now(), who,
                             "entered beta", whats)
        s.close()
        target = url + "-copy" if url.startswith("sqlite") else None
        if target is not None:
            target = url.rsplit(".", 1)[0] + "-copy.db"
            said = []
            assert copy.copy(url, target, say=said.append) == copy.AGREE, said
            with store.open(target) as t:
                assert [r["what"] for r in t.record(beta)][-1] == words.record_left_copied("op-one", "auditor")
            assert "1 sessions of the provider's operators were entered" in said[-2]   # before the statistics (A-11)
            assert said[-1] == "copy: the target was asked to read its statistics"
    finally:
        s.close()


def test_nothing_of_the_server_calls_the_store_s_older_way_of_binding_a_session():
    """ADR-0008 D-2: store.operator_enter binds a session with no line in a record, outside C-2's one write; it is
    kept for the tests alone, and nothing in raqib2/ calls it (entering is operator_enter_one, leaving
    operator_leave)."""
    import ast
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "raqib2")
    calls, read = [], 0
    for base, _dirs, names in os.walk(root):
        for name in names:
            if not name.endswith(".py"):
                continue
            with open(os.path.join(base, name), encoding="ascii") as handle:
                tree = ast.parse(handle.read())
            read += 1
            calls += [(name, node.lineno) for node in ast.walk(tree)
                      if isinstance(node, ast.Attribute) and node.attr == "operator_enter"]
    assert read > 10 and calls == []
    assert callable(store.Store.operator_enter)   # what this test speaks of is there
