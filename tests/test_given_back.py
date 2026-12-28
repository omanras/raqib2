"""ADR-0029 Amendments V (P15.7b) and W (P15.7c), V-8 and W-1: a refused act gives back what was typed in the
act's own fields that cannot hold a secret, so that a person mends one field and not all - escaped, in that
act's form alone (and in that row's, where a page holds the act once for each), and from that request alone.
Never the password, a code or another secret; and never what was typed where one can be pasted by mistake: each
such field is given a made-up text of a certificate's block and a key's, which is no one's and opens nothing,
and no part of it may stand anywhere in the page that answers. A choice no longer offered is not replaced by
another (W-3). The guarded acts of every page are held to it one by one in test_console_forms.py, a password
that is not right in each; here the list of what is given back is held to the pages' own fields, and the acts
that ask no password, those refused for what was typed, a customer's row and the roles' table are held to it.
On SQLite and on each database that RAQIB2_TEST_DATABASES names."""

import html
import os
import re

import pytest

import server_fixtures as fx
from given_back import GIVEN, made_up
from raqib2.server import policy, store, web, words
from test_console_forms import Page, which
from test_server_provider import act, provider_installation
from test_server_web import (PASSWORD, client, clock, escaped, fast_digests, first_run, form_of,  # noqa: F401
                             made, sign_in, url)

ODD = 'a "<b>&\' word'
GROUP = "ab" * 16
SECRET = {"mine", "code", "password", "again", "token", "secret", "key", "form", "confirm", "confirmed"}
FIELD = re.compile(r'<(input|select|textarea)\b[^>]*? ?name="([a-z_]+|kind_\{\{ k \}\}|scope_\{\{ sc \}\})"'
                   r'[^>]*>')
TEMPLATES = {"provider-reports": "provider_reports.html"}


@pytest.fixture
def alpha(url, clock):  # noqa: F811
    s, code, application = made(url)
    c = client(application)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    yield {"store": s, "app": application, "client": c, "tenant": s.tenant_named("Alpha organisation")}
    s.close()


def filled(form):
    """What the fields of a form that a person fills hold."""
    return {f["name"]: f["ticked"] if f["kind"] == "checkbox" else f["chosen"] if f["kind"] == "select" else
            f["value"] for f in form.fields if f["kind"] not in ("hidden", "submit")}


def holds(answer, act_, **held):
    """The same, in the answer's one form of that act that has such fields."""
    (one,) = [f for f in Page(answer).forms if which(f) == act_ and filled(f) and all(
        f.held(k) == v for k, v in held.items())]
    return filled(one)


def test_the_list_of_what_is_given_back_names_no_secret_and_only_fields_a_person_fills():
    assert {place: {a: set(names) for a, names in acts.items()} for place, acts in web.TYPED_BACK.items()} == {
        place: {a: set(names) for a, names in acts.items()} for place, acts in GIVEN.items()}
    for place, acts in web.TYPED_BACK.items():
        name_ = TEMPLATES.get(place, place + ".html")
        with open(os.path.join(web.TEMPLATES, name_), encoding="utf-8") as handle:
            text = handle.read()
        filled_ = {tag.group(2) for tag in FIELD.finditer(text) if not re.search(
            r'type="(?:password|hidden)"', tag.group(0))}
        for act_, names in acts.items():
            assert not SECRET & set(names), (place, act_)
            wanted = {re.sub("^(kind|scope)_.*", lambda m: {"kind": "kind_{{ k }}", "scope": "scope_{{ sc }}"}[
                m.group(1)] if name != "scope_more" else name, name) for name in names}
            shared = {"reason", "when", "names"} if place in (   # by a macro
                "group", "groups", "endpoint") else set()
            assert wanted <= filled_ | shared, (place, act_, wanted - filled_)
            assert not set(names) & set(web.NOT_BACK.get(place, {}).get(act_, ())), (place, act_)
        assert not re.search(r"<textarea[^>]*>\s*\{\{ typed\(", text), place   # W-1: none of many lines
    typed = web.Typed("accounts", "add", {"name": "a", "mine": "b", "password": "c", "code": "d"}, 403)
    assert typed.given == {"name": "a", "role": ""}   # nothing past the list is taken, whatever was sent
    assert typed("add", "name", "held") == "a" and typed("role", "name", "held") == "held"
    given = {"name": "a"}
    for nothing in (web.Typed(), web.Typed("accounts", "add", given, 200),
                    web.Typed("accounts", "add", None, 403),
                    web.Typed("accounts", "end", given, 403), web.Typed("made-up", "add", given, 403)):
        assert nothing("add", "name", "held") == "held" and nothing.given == {}


def test_an_act_that_asks_no_password_gives_back_what_it_refused(alpha):  # noqa: F811
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    long = ODD + "x" * store.NAME
    for number in (1, 2):
        s.case_make(tenant, "a case", web.now(), "alpha-admin", lambda n: "a case made")
    s.case_close(tenant, 2, web.now(), "alpha-admin", "closed", said=words.record_collection)
    for path, given in (("/cases", {"name": long}), ("/case?n=2", {"act": "anew", "name": long}),
                        ("/settings", {"act": "time", "zone": ODD, "week": "tuesday"})):
        page = c.get(path)
        data = dict(given, form=form_of(page), **({"case": path[-1]} if "?n=" in path else {}))
        got = c.post(path.split("?")[0], data=data)
        assert got.status_code == 400, path
        held, wanted = holds(got, given.get("act", "")), {k: v for k, v in given.items() if k != "act"}
        assert {k: v for k, v in held.items() if k in given} == wanted, path
        assert ODD not in got.text and escaped(ODD) in got.text, path
        assert escaped(ODD) not in c.get(path).text, path   # of that request alone


def test_what_was_refused_for_what_it_said_comes_back_and_its_password_does_not(alpha):  # noqa: F811
    c = alpha["client"]
    refused = {"/accounts": {"act": "role", "name": ODD, "role": "analyst"},
               "/enrolment": {"act": "make", "hours": "900000", "uses": "7"},
               "/settings": {"act": "read_make", "name": ODD, "days": "12", "quiet": "24",
                             "kind_alarms": "yes"}}
    for path, given in refused.items():
        got = c.post(path, data=dict(given, form=form_of(c.get(path)), mine=PASSWORD, code="not-a-code"))
        assert got.status_code == 400 and PASSWORD not in got.text and "not-a-code" not in got.text, path
        held = holds(got, given["act"])
        wanted = {k: True if k.startswith("kind_") else v for k, v in given.items() if k != "act"}
        assert {k: held[k] for k in wanted} == wanted and held["mine"] == held["code"] == "", path
        assert not any(v is True for k, v in held.items() if k not in wanted), path   # no box it did not tick
    made_ = {"name": ODD + "@", "role": "auditor", "password": "a new password, long",
             "again": "another, as long"}
    got = c.post("/accounts", data=dict(made_, form=form_of(c.get("/accounts")), mine=PASSWORD))
    assert got.status_code == 400 and made_["password"] not in got.text and made_["again"] not in got.text
    held = holds(got, "")
    assert held == {"name": made_["name"], "role": "auditor", "password": "", "again": "", "mine": "",
                    "code": ""}
    assert holds(got, "remove")["reading"] is True and holds(got, "provider")["name"] == ""   # as each stood


def test_a_box_that_was_ticked_and_is_taken_away_stays_as_it_was_given(alpha):  # noqa: F811
    c = alpha["client"]
    wrong = {"mine": "not the password at all"}
    got = c.post("/accounts", data=dict(wrong, act="remove", name="a", again_name="b",
                                        form=form_of(c.get("/accounts"))))
    assert holds(got, "remove")["reading"] is False   # the form's own is ticked: this person had unticked it
    assert holds(c.get("/accounts"), "remove")["reading"] is True


def test_a_customer_s_row_gives_back_its_own_and_no_other_customer_s(url, clock, capsys):  # noqa: F811
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        for name, suffix in (("Beta organisation", "beta"), ("Gamma organisation", "gamma")):
            s.customer_add(store.new_tenant_id(), name, suffix, clock(), store.digest_of("a code of " + name),
                           web.written(clock.t + 3600))
        ids = {row["suffix"]: row["tenant"] for row in s.directory(limit=10)}
        page = op.get("/provider")
        got = op.post("/provider", data={"form": form_of(page), "act": "enter", "role": "administrator",
                                         "tenant": ids["beta"], "reason": ODD, "mine": "not it",
                                         "code": "not-a-code"})
        assert got.status_code == 403 and "not-a-code" not in got.text and ODD not in got.text
        rows = {suffix: holds(got, "enter", tenant=tenant, role="administrator")["reason"]
                for suffix, tenant in ids.items()}
        assert rows.pop("beta") == ODD and len(rows) == 2 and set(rows.values()) == {""}   # rule 11
        got = op.post("/provider", data={"form": form_of(page), "act": "private", "tenant": ids["gamma"],
                                         "allowed": "on", "mine": "not it", "code": "not-a-code"})
        boxes = {(suffix, a): holds(got, a, tenant=tenant)["allowed"] for suffix, tenant in ids.items()
                 for a in ("private", "sso_private")}
        assert [key for key, ticked in boxes.items() if ticked] == [("gamma", "private")]
        got = act(op, clock, "/provider/reports", p["key"], act="time", zone=ODD, week="friday")
        held = holds(got, "time")
        assert got.status_code == 400 and (held["zone"], held["week"]) == (ODD, "friday")
        assert not s.output_private(ids["gamma"])   # nothing of it was done
    finally:
        s.close()


# --- W-1: what may hold a secret is never given back ---

def held_apart(answer, parts, where):
    """No part of what was typed stands anywhere in the page that answers, as it was typed or as a page writes
    it."""
    for text in (answer.text, html.unescape(answer.text)):
        assert not [part for part in parts if part in text], where


@pytest.fixture
def settled(url, clock, tmp_path):  # noqa: F811
    """An organisation whose console holds a key to seal with, an address of its own and its closed folder; an
    output, single sign-on set and off, a group, a case; and the installation's request made on its page."""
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
                       "scopes": "openid email", "enabled": False, "found": found, "roles": None}, clock(), who)
    s.group_add(tenant, GROUP, "lab", clock(), who)
    s.case_make(tenant, "a case", clock(), "alpha-admin", lambda n: "a case made")
    asked = c.post("/installation", data={"form": form_of(c.get("/installation")), "act": "request",
                                          "names": "console.example", "kind": "ec-p256", "mine": PASSWORD})
    assert asked.status_code == 200, asked.text
    yield {"store": s, "client": c, "tenant": tenant, "app": application}
    s.close()


# each act that has such a field: (its page, what else is typed in it when it is refused)
ACTS = {
    ("case", "collect"): ("/case?n=1", {"case": "1", "endpoint": "e.example", "since": "2026-11-28",
                                        "until": "2026-11-28"}),
    ("case", "note"): ("/case?n=1", {"case": "1"}),
    ("group", "add"): ("/group?id=" + GROUP, {"id": "MY-NEW", "title": "", "when": "program",
                                             "severity": "high", "values": "terraform",
                                             "fires": "terraform", "quiet": "ls",
                                             "reason": "a reason"}),
    ("installation", "request"): ("/installation", {"kind": "ec-p256"}),
    ("installation", "certificate"): ("/installation", {"reached": "console.example"}),
    ("installation", "pair"): ("/installation", {"reached": "console.example"}),
    ("installation", "address"): ("/installation", {"listen": "127.0.0.1:9443"}),
    ("installation", "trust"): ("/installation", {"trust": "authority"}),
    ("output", "set"): ("/output", {"line_form": "raqib2", "kind": "collector", "index": "main",
                                    "enabled": "on", "address": "https://other.example:8088",
                                    "token": "made-up-token-0000"}),
    ("settings", "sso_discover"): ("/settings", {"issuer": "http://other.example", "name_claim": "sub"}),
    ("settings", "sso_set"): ("/settings", {"issuer": "https://other.example", "client_id": "b-client",
                                            "secret": "made-up-secret-0000", "name_claim": "sub"}),
    ("settings", "sso_roles"): ("/settings", {})}


def test_the_fields_where_a_secret_can_be_pasted_are_never_given_back_whatever_was_typed(
        settled, monkeypatch):  # noqa: F811
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 10 ** 6)
    c = settled["client"]
    named = {(place, act_): names for place, acts in web.NOT_BACK.items() for act_, names in acts.items()}
    assert set(named) == set(ACTS)
    assert {(p, a, n) for (p, a), names in named.items() for n in names} >= {
        ("installation", "certificate", "certificate"), ("installation", "pair", "certificate"),
        ("installation", "trust", "authority"), ("output", "set", "trust"), ("output", "set", "address")}
    tried = 0
    for (place, act_), names in named.items():
        path, more = ACTS[place, act_]
        for name in names:
            text, parts = made_up(name.replace("_", ""))
            url_ = "https" + "://" + "made-up-name:" + parts[1] + "@" + "other.example:8088"
            for typed in (text, " ".join(parts), url_):   # as a file, as one line, as an address holds them
                for mine in ("not the password at all", PASSWORD):   # before it is read; and for what it is
                    given = dict(more, **{name: typed + ("\x07" if name == "note" else "")})
                    got = c.post("/case" if place == "case" else path, data=dict(
                        given, act=act_, form=form_of(c.get(path)), mine=mine))
                    where = (place, act_, name, typed is text, mine == PASSWORD, got.status_code)
                    assert got.status_code in (400, 403, 404), where
                    held_apart(got, parts + ["made-up-name"], where)
                    assert "made-up-token-0000" not in got.text and "made-up-secret-0000" not in got.text, where
                    assert escaped(words.NOT_GIVEN_BACK) in got.text, where   # and it is said
                    held_apart(c.get(path), parts, where)
                    tried += 1
    assert tried >= 100
    clean = c.get("/output").text
    assert escaped(words.NOT_GIVEN_BACK) not in clean and 'value="https://collector.example:8088"' in clean


def test_a_refused_setting_shows_what_is_held_where_what_was_typed_is_not_given_back(settled):
    """What is not given back is not made empty either: the field holds what is held, and the form says so."""
    c, wrong = settled["client"], {"mine": "not the password at all"}
    got = c.post("/output", data=dict(wrong, act="set", address="https://other.example:8088", index="other",
                                      kind="receiver", line_form="ocsf", form=form_of(c.get("/output"))))
    held = holds(got, "set")
    assert (held["address"], held["trust"], held["token"]) == ("https://collector.example:8088", "", "")
    assert (held["index"], held["kind"], held["enabled"]) == ("other", "receiver", False)
    assert "other.example" not in got.text and escaped(words.NOT_GIVEN_BACK) in got.text
    got = c.post("/settings", data=dict(wrong, act="sso_roles", roles="analyst " + ODD,
                                        form=form_of(c.get("/settings"))))
    assert got.status_code == 403 and escaped(ODD) not in got.text and ODD not in got.text
    assert holds(got, "sso_roles")["roles"] == ""   # the table as it is held: none
    setting = [f for f in Page(got).forms if f.field("issuer") is not None][0]   # and the other form as it is
    assert filled(setting)["issuer"] == "https://sign-in.example" and filled(setting)["client_id"] == "a-client"
    got = c.post("/settings", data=dict(wrong, act="sso_set", issuer="https://other.example",
                                        client_id="b-client", name_claim="sub", scope_profile="on",
                                        form=form_of(c.get("/settings"))))
    held = filled([f for f in Page(got).forms if f.field("issuer") is not None][0])
    assert (held["issuer"], held["client_id"], held["secret"]) == ("https://sign-in.example", "a-client", "")
    assert (held["name_claim"], held["scope_profile"], held["scope_email"]) == ("sub", True, False)
    assert "other.example" not in got.text and "b-client" not in got.text


def test_a_confirmation_carries_the_act_s_own_fields_and_no_other_that_was_sent(settled, clock):  # noqa: F811
    s, c, tenant = settled["store"], settled["client"], settled["tenant"]
    s.endpoint_heard(tenant, "e.example", fx.ENGINE_VERSION, "none", [], clock(), beat=3600)
    here, (text, parts) = "/group?id=" + store.ALL, made_up("elsewhere")
    asked = c.post(here, data={"act": "place-add", "label": "contracts", "system": "linux", "path": "/srv/c",
                               "names": "kept", "reason": "a reason", "mine": PASSWORD, "values": text,
                               "certificate": text, "form": form_of(c.get(here))})
    assert asked.status_code == 409
    held_apart(asked, parts, "a confirmation")
    (form,) = [f for f in Page(asked).forms if f.held("confirm")]
    assert {f["name"] for f in form.fields if f["kind"] == "hidden"} == {
        "form", "confirm", "act", "label", "system", "path", "names"}
    assert (form.held("label"), form.held("path")) == ("contracts", "/srv/c")
    assert filled(form)["reason"] == "a reason"


# --- W-3: a choice that is no longer offered ---

def test_the_engine_s_refusal_of_a_rule_names_what_was_typed_and_does_not_say_it_back(settled):
    """Its words quote what they refuse. Each line still names the rule, the field and what is wrong there."""
    c, (path, more) = settled["client"], ACTS["group", "add"]

    def said_of(**typed):
        got = c.post(path, data=dict(more, **typed, act="add", form=form_of(c.get(path)), mine=PASSWORD))
        assert got.status_code == 400
        (lines,) = re.findall(r'<ul class="engine-said">(.*?)</ul>', got.text, re.S)
        return [html.unescape(line) for line in re.findall(r"<li>(.*?)</li>", lines, re.S)]
    (line,) = said_of(values="made up words")
    assert line.startswith("Added rule 1 (MY-NEW), Names or places: the engine says: what was typed is not a ")
    (line,) = said_of(fires="/opt/madeUpPlace/madeUpProgram")
    assert "Must fire on: the engine says: what was typed is a path" in line and "madeUp" not in line
    long = "madeUpPlace" * 30
    lines = said_of(when="path", values=long, fires=long, quiet="/srv/other")
    assert lines and not [one for one in lines if "madeUp" in one]
    bare = ["The engine refuses it: x madeUpNotQuoted y"]
    assert web.not_repeated(bare, "add", {"values": "madeUpNotQuoted"}) == [words.ENGINE_SAID_BACK]
    kept = ["Added rule 1 (MY-NEW), Id: the engine says: 'x y': an id is upper-case letters (at most 48)"]
    assert web.not_repeated(kept, "add", {"id": "x y", "values": "terraform"}) == kept   # what is given back
    assert web.not_repeated(kept, "place-add", {"path": "x y"}) == kept


def test_a_choice_no_longer_offered_is_not_replaced_by_another_and_the_form_says_so(
        settled, clock, monkeypatch):  # noqa: F811
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 10 ** 6)
    s, c, tenant = settled["store"], settled["client"], settled["tenant"]
    s.endpoint_heard(tenant, "e.example", fx.ENGINE_VERSION, "none", [], clock(), beat=3600)
    s.policy_add(tenant, store.ALL, 1, policy.canonical(policy.form(policy.empty())), clock(), ("a", "an act"))
    here, moving = "/group?id=" + store.ALL, "/endpoint?name=e.example"
    s.group_add(tenant, "cd" * 16, "bare", clock(), ("a", "an act"))
    s.group_remove(tenant, "cd" * 16, clock(), ("a", "an act"))   # while its name stood chosen on a page
    for path, given in ((here, {"act": "copy", "group": "cd" * 16}),
                        (moving, {"act": "move", "group": "cd" * 16}),
                        (here, {"act": "back", "number": "9"}), (here, {"act": "switch", "rule": "MY-GONE"}),
                        (here, {"act": "threshold", "rule": "MY-GONE", "name": "k"})):
        for mine in ("not the password at all", PASSWORD):
            got = c.post(path, data=dict(given, reason=ODD, mine=mine, form=form_of(c.get(path))))
            assert got.status_code in (400, 403), given
            (form,) = [f for f in Page(got).forms if which(f) == given["act"]]
            name = next(n for n in ("group", "number", "rule") if n in given)
            chosen = form.field(name)
            assert chosen["chosen"] == "" and chosen["options"][0] == "" and chosen["required"], given
            assert len(chosen["options"]) > 1 and filled(form)["reason"] == ODD, given   # the rest: given back
            said = '<option value="" selected>%s</option>' % escaped(words.CHOICE_GONE)
            assert got.text.count(said) == 1, given
        assert escaped(words.CHOICE_GONE) not in c.get(path).text, given
    held = c.post(here, data={"act": "copy", "group": GROUP, "mine": "not it", "form": form_of(c.get(here))})
    (form,) = [f for f in Page(held).forms if which(f) == "copy"]   # one that is offered: chosen, as it was
    assert form.field("group")["chosen"] == GROUP and escaped(words.CHOICE_GONE) not in held.text
    empty = c.post(here, data={"act": "copy", "group": "", "mine": PASSWORD, "form": form_of(c.get(here))})
    assert empty.status_code == 400 and s.policy(tenant, GROUP) is None   # none chosen: nothing is copied


# --- V-1, V-5: what the sentences beside the acts name ---

def test_each_sentence_names_the_effects_a_person_would_want_to_know_before_pressing():
    """The effects the review found left out, and what endpoints are asked, never what they will do. That each
    act does so is held by the tests of its own; the lines each sentence rests on are in the task's paper."""
    says = words.DOES
    for act_, parts in {
            "accounts.unbind": ("Every session of the account is ended",),
            "accounts.role": ("every session of it is ended", "break-glass mark goes"),
            "accounts.remove": ("enrolment tokens", "reading tokens"),
            "accounts.reset": ("spare codes", "break-glass mark", "not ended"),
            "second-factor.off": ("spare codes", "break-glass mark"),
            "settings.sso_set": ("Turning it on ends every session of the organisation but this one",
                                 "changing its issuer, ends every session",
                                 "only the break-glass accounts, those kept for an emergency, then sign in by",
                                 "an account bound to the one before is refused until it is unbound"),
            "settings.sso_roles": ("in the place of the one before", "their sessions are ended"),
            "provider.code": ("the one before no longer opens anything",),
            "provider.enter": ("a customer you are in now is left first",),
            "installation.request": ("in the place of a request that waits",)}.items():
        for part in parts:
            assert part in says[act_], (act_, part)
    asked = [says[a] for a in ("group.place-add", "group.place-remove", "group.beat", "group.notices",
                               "endpoint.move", "case.collect")]
    assert all(re.search(r"\b(?:asks?|asked|offered)\b", one) for one in asked)
    assert not re.search(r"endpoints? [a-z ]*(?:watch it and tell|takes that|take it)", " ".join(asked))
    assert "that takes it" not in words.GROUP_CHANGE_SAYS and "offered" in words.GROUP_CHANGE_SAYS
    assert "password" not in words.CASE_EXPORT_SAID   # V-5: the block says it, as it is true of the reader
