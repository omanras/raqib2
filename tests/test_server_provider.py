"""ADR-0008, decision 7's tests: signing in by name, the provider's master page, entering a customer, and the second
factor. The app runs in process under starlette's test client; the clock is the console's one clock function,
replaced; every code is worked here from the key the page showed, by RFC 6238. The provider's walk runs on SQLite
and on each database RAQIB2_TEST_DATABASES names; none skips."""

import base64
import re

import server_fixtures as fx
from raqib2 import cli
from raqib2.server import store, web, words
from test_server_web import (PAGES, PASSWORD, add_account, client, clock, escaped, fast_digests, fill,  # noqa: F401
                             first_run, form_of, made, url)
from test_server_web import alpha  # noqa: F401

KEY = re.compile(r'<code class="made">([A-Z2-7]{32})</code>')
SPARE = re.compile(r"<li><code>([0-9a-f]{16})</code></li>")
MADE = re.compile(r'<code class="made">([A-Za-z0-9_-]{30,})</code>')


def code_now(key):
    return web.totp(key, int(web.seconds(web.now()) // web.STEP))


def typed(c, name, password=PASSWORD):
    page = c.get("/sign-in")
    return c.post("/sign-in", data={"form": form_of(page), "name": name, "password": password})


def give_code(c, code):
    page = c.get("/sign-in/code")
    return c.post("/sign-in/code", data={"form": form_of(page), "code": code})


def turn_on(c, clock):
    page = c.get("/second-factor")
    got = c.post("/second-factor", data={"form": form_of(page), "act": "begin"})
    key = KEY.search(got.text).group(1)
    assert "otpauth:" in got.text and "secret=" + key in got.text and "<img" not in got.text
    clock.t += web.STEP
    done = c.post("/second-factor", data={"form": form_of(page), "act": "confirm", "code": code_now(key)})
    assert done.status_code == 200 and escaped(words.FACTOR_CONFIRMED) in done.text
    spare = SPARE.findall(done.text)
    assert len(spare) == store.SPARE_CODES == 10
    clock.t += web.STEP
    return key, spare


def test_the_code_is_rfc_6238_by_the_standard_library_within_one_step_either_side():
    key = base64.b32encode(b"12345678901234567890").decode("ascii")   # RFC 6238's own test key (SHA1)
    assert web.totp(key, 59 // 30) == "287082" and web.totp(key, 1111111109 // 30) == "081804"
    assert web.totp(key, 1234567890 // 30) == "005924"
    assert web.steps(90) == [4, 3, 2] and web.steps(0) == [1, 0]
    address = web.otpauth("ABCDEFGHIJKLMNOP", "op-one@provider")
    assert address.startswith("otpauth:") and "/totp/Raqib%202%3Aop-one%40provider?secret=ABCDEFGHIJKLMNOP&" in address


def test_a_person_signs_in_by_name_at_suffix_and_by_the_bare_name_while_one_organisation_is_alone(tmp_path, clock):
    s, code, application = made(fx.sqlite_url(tmp_path))
    try:
        assert first_run(client(application), code).status_code == 200
        assert s.tenant(s.tenant_named("Alpha organisation"))["suffix"] == "alpha-organisation"
        assert typed(client(application), "alpha-admin").status_code == 303   # one organisation alone (C-1)
        assert typed(client(application), "alpha-admin@Alpha-Organisation ").status_code == 303
        s.tenant_add(store.new_tenant_id(), "Beta organisation", clock(), suffix="beta")
        add_account(s, s.tenant_signing("beta"), "beta-admin", "administrator")
        c = client(application)
        for name in ("alpha-admin", "alpha-admin@beta", "beta-admin@alpha-organisation", "alpha-admin@gamma"):
            refused = typed(c, name)
            assert refused.status_code == 403 and words.SIGN_IN_REFUSED in refused.text, name
            clock.t += web.SOURCE_WAIT_MOST
        assert typed(c, "beta-admin@beta").headers["location"] == "/fleet"
        assert "Beta organisation" in c.get("/fleet").text
        nobody = client(application)
        clock.t += web.SOURCE_WAIT_MOST
        for path in ("/sign-in", "/first-run", "/sign-in/code", "/provider", "/", "/second-factor"):
            got = nobody.get(path)
            text = got.text + str(got.headers)
            assert not [m for m in ("Alpha organisation", "Beta organisation", "alpha-organisation", "@beta")
                        if m in text], path
        assert typed(nobody, "nobody@provider").status_code == 403   # no provider here: the one answer
        assert c.get("/provider").status_code == 404                  # and no master page, said nowhere
    finally:
        s.close()


def test_the_provider_s_operator_sees_every_customer_adds_one_and_enters_one_each_in_its_record(url, tmp_path,
                                                                                               clock, capsys):
    assert cli.main(["server", "init", "--db", url, "--organisation", "Alpha organisation", "--provider"]) == 0
    said = capsys.readouterr().out.splitlines()
    assert "NAME@alpha-organisation" in said[0] and "NAME@provider" in said[1]
    code, second = said[-1], said[2]
    with store.open(url) as s:
        application = web.app(s)
        admin = client(application)
        assert first_run(admin, code).status_code == 200
        done = first_run(client(application), second, name="op-one")
        assert done.status_code == 200 and "op-one@provider" in done.text
        alpha = s.tenant_named("Alpha organisation")
        endpoint = fill(s, alpha, tmp_path, "alpha", clock())
        op = client(application)
        assert typed(op, "op-one@provider").headers["location"] == "/provider"
        assert op.get("/provider").headers["location"] == "/second-factor"   # required from the first sign-in
        assert op.get("/fleet").headers["location"] == "/second-factor"
        key, spare = turn_on(op, clock)
        listing = op.get("/provider")
        assert listing.status_code == 200 and "Alpha organisation" in listing.text and "alpha-organisation" in (
            listing.text) and words.customer_alarms(2, 0) in listing.text
        for path in PAGES:
            assert op.get(path).headers["location"] == "/provider", path   # not entered: every tenant page refuses
        form = form_of(listing)
        added = op.post("/provider", data={"form": form, "act": "customer", "name": "Beta organisation",
                                           "suffix": "beta", "mine": PASSWORD, "code": code_now(key)})
        assert added.status_code == 200 and escaped(words.customer_added("beta")) in added.text
        beta = s.tenant_signing("beta")
        assert [r["what"] for r in s.record(beta)] == [words.record_customer_made("op-one")]
        b = client(application)
        assert first_run(b, MADE.search(added.text).group(1), name="beta-admin").status_code == 200
        assert typed(b, "beta-admin@beta").headers["location"] == "/fleet"
        assert b.get("/provider").status_code == 404   # a customer's administrator has no master page
        searched = op.get("/provider?q=BETA").text
        assert "Beta organisation" in searched and "Alpha organisation" not in searched
        entered = op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": alpha})
        assert entered.headers["location"] == "/fleet"
        fleet = op.get("/fleet")
        assert fleet.status_code == 200 and endpoint in fleet.text
        assert escaped(words.entered("Alpha organisation", "auditor", "op-one")) in fleet.text
        for path in PAGES:
            assert escaped(words.entered("Alpha organisation", "auditor", "op-one")) in op.get(path).text, path
        refused = op.post("/accounts", data={"form": form, "name": "x-one", "role": "auditor", "password": PASSWORD,
                                             "again": PASSWORD, "mine": PASSWORD})
        assert refused.status_code == 403   # an auditor changes nothing
        assert op.post("/provider", data={"form": form, "act": "leave"}).headers["location"] == "/provider"
        assert op.get("/fleet").headers["location"] == "/provider"
        whats = [r["what"] for r in s.record(alpha)]
        assert words.record_entered("op-one", "auditor", "") in whats and words.record_left("op-one", "auditor") in whats
        clock.t += web.STEP
        bare = op.post("/provider", data={"form": form, "act": "enter", "role": "administrator", "tenant": alpha,
                                          "mine": PASSWORD, "code": code_now(key)})
        assert bare.status_code == 403 and escaped(words.ENTER_REFUSED) in bare.text   # no reason: not entered
        reason = "the customer's ticket 42"
        inside = op.post("/provider", data={"form": form, "act": "enter", "role": "administrator", "tenant": alpha,
                                            "reason": reason, "mine": PASSWORD, "code": code_now(key)})
        assert inside.headers["location"] == "/fleet"
        clock.t += web.STEP
        page = op.get("/accounts")
        made_ = op.post("/accounts", data={"form": form_of(page), "name": "alpha-two", "role": "analyst",
                                           "password": PASSWORD, "again": PASSWORD, "mine": PASSWORD,
                                           "code": code_now(key)})
        assert made_.status_code == 200 and words.ACCOUNT_ADDED in made_.text
        assert op.post("/sign-out", data={"form": form}).headers["location"] == "/sign-in"
        whats = [(r["who"], r["what"]) for r in s.record(alpha)]
        assert ("op-one@provider", words.record_entered("op-one", "administrator", reason)) in whats
        assert ("op-one@provider", words.record_account_added("alpha-two", "analyst")) in whats
        assert whats[-1] == ("op-one@provider", words.record_left("op-one", "administrator"))
        assert not [w for _who, w in [(r["who"], r["what"]) for r in s.record(beta)] if "entered" in w]
        assert typed(admin, "alpha-admin@alpha-organisation").status_code == 303
        assert escaped(reason) in admin.get("/record").text   # where the customer's administrators read it
        assert typed(op, "op-one@provider").headers["location"] == "/sign-in/code"
        assert op.get("/provider").headers["location"] == "/sign-in"   # the code first
        assert give_code(op, spare[0]).headers["location"] == "/provider"
        again = client(application)
        assert typed(again, "op-one@provider").headers["location"] == "/sign-in/code"
        assert give_code(again, spare[0]).status_code == 403   # a spare code is good once


def test_an_account_s_second_factor_is_asked_at_sign_in_never_twice_and_an_organisation_may_require_it(alpha):
    c, s, clock = alpha["client"], alpha["store"], alpha["clock"]
    key, spare = turn_on(c, clock)
    assert words.RECORD_FACTOR_ON in [r["what"] for r in s.record(alpha["tenant"])]
    assert s.account(alpha["tenant"], "alpha-admin")["factor_key"] == key
    data = {"name": "alpha-analyst", "role": "analyst", "password": PASSWORD, "again": PASSWORD, "mine": PASSWORD}
    page = c.get("/accounts")
    assert c.post("/accounts", data=dict(data, form=form_of(page))).status_code == 403   # the code as well
    used = code_now(key)
    added = c.post("/accounts", data=dict(data, form=form_of(page), code=used))
    assert added.status_code == 200 and words.ACCOUNT_ADDED in added.text
    twice = c.post("/accounts", data=dict(data, form=form_of(page), name="alpha-other", code=used))
    assert twice.status_code == 403   # a code is never taken twice
    fresh = client(alpha["app"])
    assert typed(fresh, "alpha-admin").headers["location"] == "/sign-in/code"
    assert fresh.get("/fleet").headers["location"] == "/sign-in"
    assert give_code(fresh, used).status_code == 403
    assert give_code(fresh, spare[0]).headers["location"] == "/fleet"
    assert fresh.get("/fleet").status_code == 200
    clock.t += web.STEP
    page = fresh.get("/accounts")
    required = fresh.post("/accounts", data={"form": form_of(page), "act": "require", "required": "on",
                                             "mine": PASSWORD, "code": code_now(key)})
    assert required.status_code == 200 and words.REQUIRED_SET in required.text
    assert s.tenant(alpha["tenant"])["factor"] == 1
    assert words.record_factor_required(True) in [r["what"] for r in s.record(alpha["tenant"])]
    analyst = client(alpha["app"])
    assert typed(analyst, "alpha-analyst").headers["location"] == "/fleet"
    assert analyst.get("/fleet").headers["location"] == "/second-factor"
    assert words.FACTOR_MUST in analyst.get("/second-factor").text
    turn_on(analyst, clock)
    assert analyst.get("/fleet").status_code == 200
