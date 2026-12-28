"""ADR-0029 Amendment X (P15.7d), X-1 and X-5: an act that is refused gives back nothing that was sent. For each
kind of page: the page that answers a refusal is the page before it, but for the notice at its head and the part
of the act that stands open - whatever was typed, whatever was chosen, and whether the act was refused by the
password or for what it asked. The head says that nothing was changed and that the form is to be filled again,
and says it nowhere that is not so. The forms of every page are walked one by one in test_console_forms.py. On
SQLite and on each database that RAQIB2_TEST_DATABASES names."""

import html
import re

import pytest

import server_fixtures as fx
from raqib2.server import policy, store, web, words
from test_server_provider import code_now, provider_installation
from test_server_web import (PASSWORD, client, clock, escaped, fast_digests, first_run, form_of,  # noqa: F401
                             made, sign_in, url)

GROUP, ODD = "ab" * 16, 'typedByAPerson "<b>&'
WRONG = {"mine": "not the password at all", "code": "not-a-code"}
NOTICE = re.compile(r'<p class="notice alarm answer" role="status">(.*?)</p>', re.S)
ANEW = '<p class="anew">%s</p>' % escaped(words.FORM_ANEW)


@pytest.fixture
def settled(url, clock, tmp_path):  # noqa: F811
    """An organisation whose console has what each page needs to show its forms: a key to seal with, an address
    of its own and its closed folder; an output, single sign-on set and off, a group with a policy, an endpoint,
    a case open and one closed; and the installation's request, made on its page."""
    s, code, _application = made(url)
    application = web.app(s, origin="https://console.example", factor_key=b"0" * 43 + b"=")
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    application.console.state = str(state)
    c = client(application, https=True)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    tenant, who = s.tenant_named("Alpha organisation"), ("alpha-admin", "an act")
    s.output_set(tenant, fx.output_settings("https://collector.example:8088", token=fx.SEALED_KEY), clock(),
                 who)
    found = {"authorization": "https://sign-in.example/a", "token": "https://sign-in.example/t",
             "keys": "https://sign-in.example/k", "iss_sent": True, "auth": "client_secret_post"}
    s.sso_set(tenant, {"issuer": "https://sign-in.example", "client_id": "a-client", "secret": fx.SEALED_KEY,
                       "trust": None, "name_claim": "preferred_username", "group_claim": "groups",
                       "scopes": "openid email", "enabled": False, "found": found, "roles": [
                           ("the-analysts", "analyst")]}, clock(), who)
    s.group_add(tenant, GROUP, "lab", clock(), who)
    s.policy_add(tenant, GROUP, 1, policy.canonical(policy.form(policy.empty())), clock(), who)
    s.endpoint_heard(tenant, "e.example", fx.ENGINE_VERSION, "none", [], clock(), beat=3600)
    for _ in range(2):
        s.case_make(tenant, "a case", clock(), "alpha-admin", lambda n: "a case made")
    s.case_close(tenant, 2, clock(), "alpha-admin", "closed", said=words.record_collection)
    asked = c.post("/installation", data={"form": form_of(c.get("/installation")), "act": "request",
                                          "names": "console.example", "kind": "ec-p256", "mine": PASSWORD})
    assert asked.status_code == 200
    yield {"store": s, "client": c, "tenant": tenant}
    s.close()


def bare(text):
    """A page without what a refusal adds to it: its notice, its two lines beneath, the engine's words, and the
    part that stands open; and without the empty lines those leave."""
    text = NOTICE.sub("", text).replace(ANEW, "")
    text = re.sub(r'<p><a href="#act-[a-z-]+">%s</a></p>' % words.FORM_AGAIN, "", text)
    text = re.sub(r'<div class="notice alarm" role="status"><ul class="engine-said">.*?</ul></div>', "", text,
                  flags=re.S)
    text = re.sub(r'(<details class="opens[^>]*?) open>', r"\1>", text)
    # an older fault of the Settings page, said in this task's paper: a method's text where an address belongs
    text = re.sub(r"&lt;built-in method keys of dict object at 0x[0-9a-f]+&gt;", "", text)
    return [line.strip() for line in text.split("\n") if line.strip()]


HERE, ASKED = "/group?id=" + GROUP, "/case?n=1"
SSO = {"issuer": "https://typed-by-a-person.example", "client_id": "typedByAPerson", "secret": "typedByAPerson",
       "trust": ODD, "name_claim": "typedByAPerson", "group_claim": "typedByAPerson", "scope_profile": "on",
       "scope_more": "typedByAPerson", "enabled": "on"}
RULE = {"id": "TYPED-BY", "title": ODD, "when": "host", "values": ODD, "severity": "low", "fires": ODD,
        "quiet": ODD}
# (the page, where it is posted, what is sent; whether the right password too is refused, for what it is)
REFUSED = (
    ("/accounts", None, {"name": ODD, "role": "auditor", "password": ODD, "again": ODD + "x"}, True),
    ("/accounts", None, {"act": "provider", "name": ODD, "provider_name": ODD, "role": "auditor"}, False),
    ("/accounts", None, {"act": "way", "name": ODD, "glass": "on"}, True),
    ("/accounts", None, {"act": "remove", "name": ODD, "again_name": ODD + "x"}, True),
    ("/accounts", None, {"act": "require", "required": "on"}, False),
    ("/enrolment", None, {"act": "make", "hours": "719999", "uses": "77"}, True),
    ("/cases", None, {"name": " " + ODD}, True),
    (ASKED, "/case", {"act": "collect", "case": "1", "endpoint": ODD, "since": ODD, "until": ODD,
                      "reason": ODD}, True),
    (ASKED, "/case", {"act": "note", "case": "1", "note": ODD + "\x07"}, True),
    ("/case?n=2", "/case", {"act": "anew", "case": "2", "name": " " + ODD}, True),
    (ASKED, "/case/export", {"case": "1"}, False),
    ("/endpoint?name=e.example", None, {"act": "move", "group": "ef" * 16, "reason": ODD}, True),
    ("/groups", None, {"act": "make", "name": ODD * 20, "reason": ODD}, True),
    (HERE, None, dict(RULE, act="add", reason=ODD), True),
    (HERE, None, {"act": "rename", "name": ODD * 20, "reason": ODD}, True),
    (HERE, None, {"act": "switch", "rule": "HOST-RHYTHM", "status": "on", "reason": ODD}, True),
    (HERE, None, {"act": "threshold", "rule": "NET-TOOL", "name": ODD, "value": "77", "reason": ODD}, True),
    (HERE, None, {"act": "place-add", "label": ODD, "system": "windows", "path": ODD, "names": "leave",
                  "reason": ODD}, True),
    (HERE, None, {"act": "copy", "group": "ef" * 16, "reason": ODD}, True),
    (HERE, None, {"act": "notices", "level": "none", "places": "level"}, True),
    ("/output", None, {"act": "set", "line_form": "cef", "kind": "receiver", "address": ODD, "token": ODD,
                       "index": "typedByAPerson", "source": "x", "sourcetype": "y", "trust": ODD,
                       "enabled": "on"}, True),
    ("/settings", None, {"act": "time", "zone": ODD, "week": "friday"}, True),
    ("/settings", None, dict(SSO, act="sso_discover"), True),
    ("/settings", None, dict(SSO, act="sso_set"), True),
    ("/settings", None, {"act": "sso_roles", "roles": "no such role " + ODD}, True),
    ("/settings", None, {"act": "read_make", "name": ODD, "days": "77", "quiet": "7", "kind_alarms": "yes"},
     True),
    ("/installation", None, {"act": "request", "names": "typed-by-a-person.example", "kind": "rsa-2048"},
     False),
    ("/installation", None, {"act": "certificate", "certificate": ODD, "reached": ODD}, True),
    ("/installation", None, {"act": "pair", "certificate": ODD, "key": ODD, "reached": ODD}, True),
    ("/installation", None, {"act": "address", "listen": ODD, "origin": ODD}, True),
    ("/installation", None, {"act": "trust", "trust": "authority", "authority": ODD}, True),
    ("/password", None, {"password": ODD, "again": ODD + "x"}, True),
    ("/second-factor", None, {"act": "begin"}, False))


def test_the_page_after_a_refusal_is_the_page_before_it_but_for_its_notice_and_its_open_part(
        settled, monkeypatch):
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 10 ** 6)   # refused on purpose: held is the answer, not its wait
    c, tried = settled["client"], 0
    for path, to, sent, too in REFUSED:
        for mine in (WRONG, {"mine": PASSWORD, "code": "not-a-code"})[:2 if too else 1]:
            before = c.get(path)
            got = c.post(to or path, data=dict(sent, form=form_of(before), **mine))
            where = (path, sent.get("act"), mine["mine"] == PASSWORD, got.status_code)
            assert before.status_code == 200 and 400 <= got.status_code < 500, where
            assert bare(got.text) == bare(before.text), where
            (notice,) = NOTICE.findall(got.text)
            assert notice and got.text.count(ANEW) == 1 and got.text.index(ANEW) > got.text.index(notice), where
            assert not [one for one in ("not-a-code", WRONG["mine"], PASSWORD) if one in got.text], where
            if sent.get("act") != "add":   # the engine's own words of a rule are the policy's text (X-2)
                assert "typedByAPerson" not in got.text and "typed-by-a-person" not in got.text, where
            tried += 1
    assert tried >= 55


def test_the_provider_s_pages_are_the_same_after_a_refusal(url, clock, capsys):  # noqa: F811
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        s.customer_add(store.new_tenant_id(), "Beta organisation", "beta", clock(), store.digest_of("a code"),
                       web.written(clock.t + 3600))
        beta = s.tenant_signing("beta")
        for path, sent, key in (
                ("/provider", {"act": "enter", "role": "administrator", "tenant": beta, "reason": ODD}, None),
                ("/provider", {"act": "private", "tenant": beta, "allowed": "on"}, None),
                ("/provider", {"act": "customer", "name": ODD, "suffix": "NOT ONE " + ODD}, p["key"]),
                ("/provider", {"act": "remove", "name": ODD}, p["key"]),
                ("/provider/reports", {"act": "time", "zone": ODD, "week": "friday"}, None)):
            before = op.get(path)
            mine = WRONG if key is None else {"mine": PASSWORD, "code": code_now(key)}
            got = op.post(path, data=dict(sent, form=form_of(before), **mine))
            assert 400 <= got.status_code < 500 and bare(got.text) == bare(before.text), (path, sent["act"])
            assert got.text.count(ANEW) == 1 and "typedByAPerson" not in got.text, (path, sent["act"])
            clock.t += web.STEP
            op.get(path)
    finally:
        s.close()


def test_the_engine_s_words_and_a_request_s_are_shown_whole_as_they_were(settled):
    """X-2: what is wrong is said by its name, and escaped as every text of a page is."""
    c = settled["client"]
    got = c.post(HERE, data=dict(RULE, act="add", when="program", values="made <up> words", fires="ls",
                                 quiet="ls", form=form_of(c.get(HERE)), mine=PASSWORD))
    (lines,) = re.findall(r'<ul class="engine-said">(.*?)</ul>', got.text, re.S)
    assert "the engine says: 'made <up> words' is not a" in html.unescape(lines) and "<up>" not in got.text
    got = c.post("/installation", data={"act": "request", "names": "not a_name", "kind": "ec-p256",
                                        "mine": PASSWORD, "form": form_of(c.get("/installation"))})
    assert got.status_code == 400 and escaped(words.request_name_wrong("a_name")) in got.text
    assert "'a_name' is neither" in words.request_name_wrong("a_name")


READ_ALONE = {   # words that say something is not known, and speak of no act: a page's read that failed
    "FIRST_RUN_NOT_LOOKED", "TIMER_UNREAD", "READ_SILENT_UNKNOWN"}


def test_every_word_that_says_it_is_not_known_whether_an_act_was_done_is_one_the_head_keeps_quiet_under():
    """The list is made by hand; this reads all the words for one that was left out of it."""
    unsure = re.compile(r"not known whether|whether [a-z ]* is not known|may have been done")
    said = {name for name, text in vars(words).items() if isinstance(text, str) and unsure.search(text)
            and not name.startswith("LOG_")}
    listed = {name for name in said if getattr(words, name) in words.NOT_KNOWN_WHETHER}
    assert said - listed == READ_ALONE and len(listed) == len(words.NOT_KNOWN_WHETHER)


def test_the_head_does_not_say_it_where_it_is_not_so(settled, monkeypatch):
    """Not where an act was done; nor where a page asks a confirmation; nor of a button alone, or a form that
    only asks; nor where the store failed as the act was written, and nobody knows whether it was done."""
    s, c, tenant = settled["store"], settled["client"], settled["tenant"]

    def post(path, **sent):
        return c.post(path.split("?")[0] if path.startswith("/case") else path, data=dict(
            sent, form=form_of(c.get(path))))
    done = post("/cases", name="another case")
    assert done.status_code == 200 and ANEW not in done.text
    close = post(ASKED, act="close", case="1")
    assert close.status_code == 409 and ANEW not in close.text and 'name="confirm"' in close.text
    ended = post("/accounts", act="end", name="no such account")
    assert ended.status_code == 400 and ANEW not in ended.text and NOTICE.findall(ended.text)
    asked = c.post("/search", data={"form": form_of(c.get("/search")), "endpoint": "e.example",
                                    "since": "no time"})
    assert asked.status_code == 400 and ANEW not in asked.text and ANEW not in c.get("/findings?show=no").text

    def failing(self, *_given, **_named):
        exc = store.StoreError("the store failed at its commit")
        exc.unsure = True
        raise exc
    for held in (store.Store, store.Stores, store.Directory):
        if "group_rename" in vars(held):
            monkeypatch.setattr(held, "group_rename", failing)
    unsure = post(HERE, act="rename", name="another", mine=PASSWORD)
    assert unsure.status_code == 400 and escaped(words.STORE_ACT_NOT_KNOWN) in unsure.text
    assert ANEW not in unsure.text and s.group_list(tenant)[1]["name"] == "lab"
