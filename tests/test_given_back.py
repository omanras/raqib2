"""ADR-0029 Amendment V (P15.7b), V-8: a refused act gives back what was typed in the act's own fields, so that
a person mends one field and not all - never the password, never a code, and no other secret - escaped, in that
act's form alone (and in that row's, where a page holds the act once for each), and from that request alone.
The guarded acts of every page are held to it one by one in test_console_forms.py, a password that is not right
in each; here the list of what is given back is held to the pages' own fields, and the acts that ask no
password, those refused for what was typed, a customer's row and the roles' table are held to it. On SQLite and
on each database that RAQIB2_TEST_DATABASES names."""

import html
import os
import re

import pytest

import server_fixtures as fx
from raqib2.server import store, web, words
from test_console_forms import Page, which
from test_server_provider import act, provider_installation
from test_server_web import (PASSWORD, client, clock, escaped, fast_digests, first_run, form_of,  # noqa: F401
                             made, sign_in, url)

ODD = 'a "<b>&\' word'
SECRET = {"mine", "code", "password", "again", "token", "secret", "key", "form", "confirm", "confirmed"}
FIELD = re.compile(r'<(input|select|textarea)\b[^>]*? ?name="([a-z_]+|kind_\{\{ k \}\})"[^>]*>')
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
    for place, acts in web.TYPED_BACK.items():
        name_ = TEMPLATES.get(place, place + ".html")
        with open(os.path.join(web.TEMPLATES, name_), encoding="utf-8") as handle:
            text = handle.read()
        filled_ = {tag.group(2) for tag in FIELD.finditer(text) if not re.search(
            r'type="(?:password|hidden)"', tag.group(0))}
        for act_, names in acts.items():
            assert not SECRET & set(names), (place, act_)
            wanted = {"kind_{{ k }}" if name.startswith("kind_") else name for name in names}
            shared = {"reason", "when", "names"} if place in (   # by a macro
                "group", "groups", "endpoint") else set()
            assert wanted <= filled_ | shared, (place, act_, wanted - filled_)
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
    for path, given in (("/cases", {"name": long}), ("/case?n=1", {"act": "note", "note": ODD + "\x07"}),
                        ("/case?n=2", {"act": "anew", "name": long}),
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


def test_the_roles_table_refused_comes_back_and_leaves_the_setting_s_own_form_as_it_is_held(
        url, clock, tmp_path):  # noqa: F811
    """The table and the setting are two forms of one page: what was typed in one is not read as the other's."""
    s, code, application = made(url)
    application = web.app(s, origin="https://console.example", factor_key=b"0" * 43 + b"=")
    c = client(application, https=True)
    try:
        assert first_run(c, code).status_code == 200
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        tenant = s.tenant_named("Alpha organisation")
        found = {"authorization": "https://sign-in.example/a", "token": "https://sign-in.example/t",
                 "keys": "https://sign-in.example/k", "iss_sent": True, "auth": "client_secret_post"}
        s.sso_set(tenant, {"issuer": "https://sign-in.example", "client_id": "a-client",
                           "secret": fx.SEALED_KEY, "trust": None,
                           "name_claim": "preferred_username", "group_claim": "groups",
                           "scopes": "openid email", "enabled": False, "found": found, "roles": None}, clock(),
                  ("alpha-admin", "set"))
        got = c.post("/settings", data={"form": form_of(c.get("/settings")), "act": "sso_roles",
                                        "roles": "analyst " + ODD, "mine": "not the password at all"})
        assert got.status_code == 403
        assert holds(got, "sso_roles")["roles"] == "analyst " + ODD and ODD not in got.text
        setting = [f for f in Page(got).forms if f.field("issuer") is not None][0]
        assert (setting.field("issuer")["value"], setting.field("client_id")["value"]) == (
            "https://sign-in.example", "a-client")
        assert setting.field("secret")["value"] == ""
        assert html.unescape(got.text).count("not the password at all") == 0
    finally:
        s.close()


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
                                 "changing its issuer, ends every session"),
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
