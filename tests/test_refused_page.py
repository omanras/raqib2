"""ADR-0029 Amendments X (P15.7d) and Y (P15.7e), X-1, X-5 and Y-1: an act that is refused gives back nothing
that was sent, and its refusal is its own words alone. For each kind of page: the page that answers a refusal
is the page before it, but for the notice at its head - on a group's page with the link beneath it - and the
part of the act that stands open - whatever was typed, whatever was chosen, and whether the act was refused by
the password or for what it asked. No sentence stands beneath a refusal, which could not be true of every act:
an operator who enters another customer has left the first one, whatever comes of it. The forms of every page
are walked one by one in test_console_forms.py. On SQLite and on each database that RAQIB2_TEST_DATABASES
names."""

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
# Y-1: the one sentence that stood beneath every refusal for a while, and what it said, in any words near them
SENTENCE = re.compile(r"nothing that was typed|fill the form again|filled again", re.I)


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
    """A page without what a refusal adds to it: its notice - on a group's page the link beneath it, and the
    engine's words - and the part that stands open; and without the empty lines those leave."""
    text = NOTICE.sub("", text)
    text = re.sub(r'<p><a href="#act-[a-z-]+">%s</a></p>' % words.FORM_AGAIN, "", text)
    text = re.sub(r'<div class="notice alarm" role="status"><ul class="engine-said">.*?</ul></div>', "", text,
                  flags=re.S)
    text = re.sub(r'(<details class="opens[^>]*?) open>', r"\1>", text)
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
    ("/accounts", None, {"act": "role", "name": ODD, "role": "auditor"}, True),   # AA-9: and the next three
    ("/accounts", None, {"act": "unbind", "name": ODD}, True),
    ("/accounts", None, {"act": "reset", "name": ODD}, True),
    ("/output", None, {"act": "trial"}, False),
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


def the_same_after(c, refused):
    """Each of those acts refused, and the page that answers held to the page before it; how many were."""
    tried = 0
    for path, to, sent, too in refused:
        for mine in (WRONG, {"mine": PASSWORD, "code": "not-a-code"})[:2 if too else 1]:
            before = c.get(path)
            got = c.post(to or path, data=dict(sent, form=form_of(before), **mine))
            where = (path, sent.get("act"), mine["mine"] == PASSWORD, got.status_code)
            assert before.status_code == 200 and 400 <= got.status_code < 500, where
            assert bare(got.text) == bare(before.text), where
            (notice,) = NOTICE.findall(got.text)
            assert notice and not SENTENCE.search(got.text), where
            assert not re.search(r"object at 0x[0-9a-f]+", got.text, re.I), where   # Y-2: no program's text
            assert not [one for one in ("not-a-code", WRONG["mine"], PASSWORD) if one in got.text], where
            if sent.get("act") != "add":   # the engine's own words of a rule are the policy's text (X-2)
                assert "typedByAPerson" not in got.text and "typed-by-a-person" not in got.text, where
            tried += 1
    return tried


def test_the_page_after_a_refusal_is_the_page_before_it_but_for_its_notice_and_its_open_part(
        settled, monkeypatch):
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 10 ** 6)   # refused on purpose: held is the answer, not its wait
    assert the_same_after(settled["client"], REFUSED) >= 61


def test_the_page_after_the_time_s_refusal_is_the_page_before_it(settled):
    """The act that names a zone: a zone that is none, and one that is, with a day that is none. On a machine
    that holds no data of time zones the act is refused in words too, on the same page (Z-2: Y-3's mark is
    off)."""
    assert the_same_after(settled["client"], (
        ("/settings", None, {"act": "time", "zone": ODD, "week": "friday"}, True),
        ("/settings", None, {"act": "time", "zone": "Asia/Muscat", "week": "typedByAPerson"}, True))) == 4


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
            assert not SENTENCE.search(got.text) and "typedByAPerson" not in got.text, (path, sent["act"])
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


def told_alone(answer, words_, status, fresh):
    """The answer says those words at its head, and beneath them the page itself begins, as it does afresh."""
    assert answer.status_code == status
    ((said, rest),) = re.findall(r'<p class="notice (?:alarm|calm) answer" role="status">(.*?)</p>\n(.*)',
                                 answer.text, re.S)
    first = fresh.text.split('<main aria-labelledby="title">')[1].strip().split("\n")[0]
    assert said == escaped(words_) and first and rest.lstrip().startswith(first), rest[:200]
    assert not SENTENCE.search(answer.text)


def test_no_sentence_stands_beneath_an_answer_whatever_it_says(settled, monkeypatch):
    """An act done; one that asks a confirmation; a button's alone; a form that only asks; and one whose store
    failed as it was written, so that nobody knows whether it was done."""
    c = settled["client"]

    def post(path, **sent):
        return c.post(path.split("?")[0] if path.startswith("/case") else path, data=dict(
            sent, form=form_of(c.get(path))))
    cases, accounts = c.get("/cases"), c.get("/accounts")
    told_alone(post("/cases", name="another case"), words.case_made(3), 200, cases)
    told_alone(post(ASKED, act="close", case="1"), words.CASE_CLOSE_ASK, 409, c.get(ASKED))
    told_alone(post("/accounts", act="end", name="no such account"), words.ACCOUNT_NOT_HELD, 400, accounts)
    told_alone(post("/cases", name=" a name"), words.CASE_NAME_WRONG, 400, cases)
    asked = post("/search", endpoint="e.example", since="no time")
    assert asked.status_code == 400 and not SENTENCE.search(asked.text)

    def failing(self, *_given, **_named):
        exc = store.StoreError("the store failed at its commit")
        exc.unsure = True
        raise exc
    for held in (store.Store, store.Stores, store.Directory):
        if "group_add" in vars(held):
            monkeypatch.setattr(held, "group_add", failing)
    unsure = post("/groups", act="make", name="another", mine=PASSWORD)
    told_alone(unsure, words.STORE_ACT_NOT_KNOWN, 400, c.get("/groups"))


def test_an_operator_who_left_one_customer_and_did_not_enter_the_other_reads_the_act_s_own_words_alone(
        url, clock, capsys, monkeypatch):  # noqa: F811
    """AA-1: the review's own case, the entry itself run each time and nothing of it played: the first customer
    is left, and then the second one's own store refuses the line of the entry; or another entry of the same
    session is written at the very moment the first is left, and this one is refused for it. In both the first
    was left in the act that was refused, and the operator is not in the second. The words say so, by name (AO-2,
    AO-3: each state of it in test_between_customers.py), and they stand alone."""
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        for name in ("Beta organisation", "Gamma organisation"):
            s.customer_add(store.new_tenant_id(), name, name.split(" ")[0].lower(), clock(),
                           store.digest_of(name), web.written(clock.t + 3600))
        alpha = s.tenant_named("Alpha organisation")
        beta, gamma = s.tenant_signing("beta"), s.tenant_signing("gamma")
        entered, gone = words.record_entered("op-one", "administrator", "a reason"), words.record_left(
            "op-one", "administrator")

        def enter(tenant):
            got = op.post("/provider", data={
                "form": form_of(op.get("/provider")), "act": "enter", "tenant": tenant, "role": "administrator",
                "reason": "a reason", "mine": PASSWORD, "code": code_now(p["key"])})
            clock.t += web.STEP
            return got

        def lines(tenant):
            held = [r["what"] for r in s.record(tenant)]
            return held.count(entered), held.count(gone)
        digest = store.digest_of(op.cookies.get(web.SESSION_COOKIE).partition(".")[2])
        whole, refusing = store.Store.record_add, []

        def record_add(self, tenant, *given, **named):   # Beta's own store: it takes no write
            if tenant == beta:
                refusing.append(tenant)
                raise store.StoreError("its store takes no write")
            return whole(self, tenant, *given, **named)
        assert enter(alpha).status_code == 303 and s.operator_session(digest)["tenant"] == alpha
        before = lines(alpha)
        with monkeypatch.context() as other:
            other.setattr(store.Store, "record_add", record_add)
            answer = enter(beta)
        assert refusing == [beta] and lines(alpha) == (before[0], before[1] + 1)   # left, by this very act
        assert s.operator_session(digest)["tenant"] is None and lines(beta) == (0, 0)
        told_alone(answer, " ".join((words.ENTER_FAILED, words.session_left("Alpha organisation"),
                                     words.SESSION_NOWHERE, words.ENTER_MAY_BE)), 503, op.get("/provider"))
        leaving, moved = store.Stores.operator_leave, []

        def left_and_moved(self, *given, **named):
            got = leaving(self, *given, **named)
            moved.append(self._directory.bind(digest, "op-one", gamma, "auditor", None))   # the other entry
            return got
        assert enter(alpha).status_code == 303
        before = lines(alpha)
        with monkeypatch.context() as other:
            other.setattr(store.Stores, "operator_leave", left_and_moved)
            answer = enter(beta)
        assert moved == [True] and lines(alpha) == (before[0], before[1] + 1)
        assert s.operator_session(digest)["tenant"] == gamma and lines(beta) == (0, 0)
        told_alone(answer, " ".join((words.ENTER_MOVED, words.session_left("Alpha organisation"),
                                     words.session_inside("Gamma organisation", "auditor"), words.ENTER_MAY_BE)),
                   409, op.get("/provider"))
    finally:
        s.close()
