"""ADR-0012, the server's side (P3.2): groups, policies judged by the engine before they are kept, the record's lines
and the output, the beat's answer and the document's road, what the fleet shows, and the page of settings. The app
runs in process under starlette's test client; the engine is this tree's, called and not changed. The tests of the
store and of the pages run on SQLite and on each database RAQIB2_TEST_DATABASES names; none skips."""

import ast
import hashlib
import json
import os
import re
import threading

import pytest
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2 import agent
from raqib2.server import api, output, policy, store, web, words
from test_ingest import (PASSWORD, SERVER, add_account, alpha, clock, console_of, enrolled,  # noqa: F401
                         fast_digests, form_of, make_token, page_client, sign_in, url, write)
from test_server_provider import act as provider_act, provider_installation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTICE = re.compile(r'<p class="notice[^"]*"[^>]*>(.*?)</p>', re.S)
EMPTY = '{"added":[],"agent":{},"format":1,"overlay":{}}'
TF = {"id": "MY-TF", "title": "", "when": "program", "values": "terraform", "severity": "high", "fires": "terraform",
      "quiet": "ls"}


def escaped(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&#34;")
            .replace("'", "&#39;"))


def act(c, path, **data):
    """A guarded act of a page: the form's value and the own password again (no second factor here)."""
    return c.post(path, data=dict({"form": form_of(c.get(path)), "mine": PASSWORD}, **data))


def said(page):
    """The lines a refusal or the engine said, as the page lists them."""
    found = re.search(r'<ul class="engine-said">(.*?)</ul>', page.text, re.S)
    return re.findall(r"<li>(.*?)</li>", found.group(1), re.S) if found else []


def notice(page):
    return NOTICE.findall(page.text)


def group_page(gid=store.ALL):
    return "/group?id=" + gid


def group_id(s, tenant, name):
    return next(g["id"] for g in s.group_list(tenant) if g["name"] == name)


def in_force(s, tenant, gid=store.ALL):
    return next(g for g in s.group_list(tenant) if g["id"] == gid)


# --- E1, decision 1: the store's schema 4, from 3 without loss; groups on a page, guarded --------------------------

def test_the_schema_moves_from_3_to_4_without_loss_and_every_endpoint_is_then_in_all(url, tmp_path):
    with store.open_empty(url) as s:
        a = fx.fill(s, tmp_path)
        s.output_set(a["tenant"], fx.output_settings(), fx.at(50), (a["who"], "alpha act output"))
        before = fx.everything(s, a["tenant"])
    made = store._engine(url)
    with made.begin() as c:   # the store as version 3 left it: none of version 4's tables, and its number
        for table in (store.POLICY_SAID, store.POLICIES, store.MEMBERS, store.GROUPS):
            table.drop(c)
        c.execute(store.update(store.SCHEMA).values(version=3, copying=None))
    made.dispose()
    assert set(fx.held_tables(url)) & {"raqib2_groups", "raqib2_members", "raqib2_policies"} == set()
    with pytest.raises(store.StoreError, match="older than this store's"):
        store.open_source(url)
    with store.open(url) as s:
        assert s.version == store.VERSION == 4
        assert fx.everything(s, a["tenant"]) == before   # nothing held changed or lost
        (everyone,) = s.group_list(a["tenant"])
        assert (everyone["id"], everyone["name"], everyone["endpoints"], everyone["word"]) == (
            store.ALL, "all", 1, store.NO_POLICY)
        state = s.policy_states(a["tenant"], [a["endpoint"]])[a["endpoint"]]
        assert (state["group"], state["word"], state["said"]) == (store.ALL, store.NO_POLICY, None)


def test_groups_are_made_named_and_removed_when_empty_and_endpoints_moved_each_guarded_and_said(url, tmp_path, clock):
    s, tenant, application, c = console_of(url)
    try:
        s.endpoint_heard(tenant, "ep1.example", fx.ENGINE_VERSION, "none", [], web.now())
        page = c.get("/groups")
        assert page.status_code == 200 and ">all</a>" in page.text and escaped(words.GROUPS_INTRO) in page.text
        refused = c.post("/groups", data={"form": form_of(page), "act": "make", "name": "lab", "mine": "not it"})
        assert refused.status_code == 403 and [g["name"] for g in s.group_list(tenant)] == ["all"]
        assert act(c, "/groups", act="make", name="lab").status_code == 200
        assert [g["name"] for g in s.group_list(tenant)] == ["all", "lab"]
        for name in ("lab", "all"):   # a name held, `all` among them
            got = act(c, "/groups", act="make", name=name)
            assert got.status_code == 400 and escaped(words.GROUP_HELD) in got.text
        lab = group_id(s, tenant, "lab")
        moved = act(c, "/endpoint?name=ep1.example", act="move", group=lab, reason="a trial")
        assert moved.status_code == 200 and escaped(words.moved("lab")) in moved.text
        assert s.group_endpoints(tenant, lab) == ["ep1.example"] and s.group_endpoints(tenant, store.ALL) == []
        assert in_force(s, tenant, lab)["endpoints"] == 1 and in_force(s, tenant)["endpoints"] == 0
        again = act(c, "/endpoint?name=ep1.example", act="move", group=lab)
        assert again.status_code == 400 and escaped(words.MOVE_REFUSED) in again.text
        held = act(c, group_page(lab), act="remove")   # it holds an endpoint
        assert held.status_code == 400 and escaped(words.GROUP_ACT_REFUSED) in held.text
        assert act(c, group_page(lab), act="rename", name="lab-two").status_code == 200
        assert [g["name"] for g in s.group_list(tenant)] == ["all", "lab-two"]
        for change in ({"act": "rename", "name": "everyone"}, {"act": "remove"}):   # `all` keeps its name, stays
            got = act(c, group_page(), **change)
            assert got.status_code == 400 and escaped(words.GROUP_ACT_REFUSED) in got.text
        assert act(c, "/endpoint?name=ep1.example", act="move", group=store.ALL).status_code == 200
        gone = act(c, group_page(lab), act="remove", reason="the trial ended")
        assert gone.status_code == 200 and escaped(words.group_removed("lab-two")) in gone.text
        assert [g["name"] for g in s.group_list(tenant)] == ["all"]
        lines = [r["what"] for r in s.record(tenant)]
        assert words.record_group_made("lab", None) in lines and words.record_group_renamed(
            "lab", "lab-two", "none", None) in lines and words.record_group_removed(
                "lab-two", "none", "the trial ended") in lines
        assert words.record_moved("ep1.example", "all", "none", "lab", "none", "a trial") in lines
        acts = [f for f in s.findings(tenant) if f["kind"] == store.POLICY]   # decision 5: each a finding, no alarm
        assert len(acts) == 5 and not any(f["alarm"] for f in acts)
        assert [f["endpoint"] for f in acts].count("ep1.example") == 2
    finally:
        s.close()


def test_an_analyst_and_an_auditor_read_and_change_nothing(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    s.endpoint_heard(tenant, "ep1.example", fx.ENGINE_VERSION, "none", [], web.now())
    for role in ("analyst", "auditor"):
        add_account(s, tenant, "alpha-" + role, role)
        other = sign_in(page_client(alpha["app"]), "Alpha organisation", "alpha-" + role)
        for path in ("/groups", group_page(), "/settings", "/endpoint?name=ep1.example"):
            page = other.get(path)
            assert page.status_code == 200, path
        assert escaped(words.GROUPS_READ_ONLY) in other.get(group_page()).text
        for path, data in (("/groups", {"act": "make", "name": "lab"}),
                           (group_page(), {"act": "switch", "rule": "NET-TOOL", "status": "off", "reason": "x"}),
                           ("/endpoint?name=ep1.example", {"act": "move", "group": store.ALL})):
            assert act(other, path, **data).status_code == 403, (role, path)
    assert [g["name"] for g in s.group_list(tenant)] == ["all"] and in_force(s, tenant)["number"] == 0


def test_a_provider_s_operator_changes_groups_only_while_entered_as_the_administrator(url, clock, capsys):
    p = provider_installation(url, clock, capsys)
    s, op, key = p["store"], p["op"], p["key"]
    try:
        alpha_ = s.tenant_named("Alpha organisation")
        form = form_of(op.get("/provider"))
        assert op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": alpha_}).headers[
            "location"] == "/fleet"
        assert op.get("/groups").status_code == 200
        assert provider_act(op, clock, "/groups", key, act="make", name="lab").status_code == 403
        assert op.post("/provider", data={"form": form, "act": "leave"}).headers["location"] == "/provider"
        clock.t += web.STEP
        inside = provider_act(op, clock, "/provider", key, act="enter", role="administrator", tenant=alpha_,
                              reason="the customer's ticket 7")
        assert inside.headers["location"] == "/fleet"
        assert provider_act(op, clock, "/groups", key, act="make", name="lab").status_code == 200
        last = s.record(alpha_)[-1]
        assert (last["who"], last["what"]) == ("op-one@provider", words.record_group_made("lab", None))
    finally:
        s.close()


def test_another_organisation_s_group_is_not_found_and_its_endpoint_is_not_moved(url, clock):
    s, tenant, application, c = console_of(url)
    try:
        beta = store.new_tenant_id()
        s.tenant_add(beta, "Beta organisation", web.now())
        add_account(s, beta, "beta-admin", "administrator")
        s.group_add(beta, "b1" * 16, "beta-group", web.now(), ("beta-admin", "made"))
        s.endpoint_heard(beta, "beta-endpoint.example", fx.ENGINE_VERSION, "none", [], web.now())
        s.endpoint_heard(tenant, "ep1.example", fx.ENGINE_VERSION, "none", [], web.now())
        assert c.get(group_page("b1" * 16)).status_code == 404
        assert c.get("/endpoint?name=beta-endpoint.example").status_code == 404
        got = act(c, "/endpoint?name=ep1.example", act="move", group="b1" * 16)
        assert got.status_code == 400 and escaped(words.GROUP_NOT_HELD) in got.text
        assert "beta-group" not in c.get("/groups").text
        assert "beta-group" not in c.get("/endpoint?name=ep1.example").text
        assert s.group_endpoints(beta, "b1" * 16) == [] and s.policy_states(tenant, ["beta-endpoint.example"]) == {}
    finally:
        s.close()


# --- E2, decisions 2 and 3: the document's form, its bytes and its word; never changed; history; back; copy -------

def test_the_document_has_one_form_its_fixed_bytes_and_its_word_and_an_unknown_key_refuses_it_all():
    doc = policy.threshold(policy.switched(policy.empty(), "NET-TOOL", "off"), "HOST-RHYTHM", "k", 4)
    text = policy.canonical(doc)
    assert text == ('{"added":[],"agent":{},"format":1,"overlay":{"HOST-RHYTHM":{"thresholds":{"k":4}},'
                    '"NET-TOOL":{"status":"off"}}}')
    assert store.policy_word(3, text) == "p3-" + hashlib.sha256(text.encode("ascii")).hexdigest()[:12]
    assert policy.read(text) == doc and policy.form(dict(doc)) == doc
    for wrong, why in (
            (dict(doc, extra=1), "does not know extra"),
            ({k: v for k, v in doc.items() if k != "agent"}, "asks agent"),
            (dict(doc, format=2), "format"),
            (dict(doc, overlay={"NET-TOOL": {"status": "off", "since": "now"}}), "does not know since"),
            (dict(doc, overlay={"NET-TOOL": {"status": "sleeping"}}), "NET-TOOL"),
            (dict(doc, overlay={"NET-TOOL": {}}), "NET-TOOL"),
            (dict(doc, overlay={"NET: TOOL": {"status": "off"}}), "refuses"),
            (dict(doc, overlay={"HOST-RHYTHM": {"thresholds": {"k": "4"}}}), "HOST-RHYTHM"),
            (dict(doc, agent={"beat": 5}), "agent"), (dict(doc, agent={"server": "x"}), "does not know server"),
            (dict(doc, added=[dict(TF, values=["terraform"], file="x.yaml")]), "does not know file"),
            (dict(doc, added=[dict(TF, values="terraform")]), "added rule 1"),
            (dict(doc, added=[dict(TF, id="R-%d" % i, values=["t"]) for i in range(policy.ADDED_MOST + 1)]),
             "at most 64")):
        with pytest.raises(policy.Refused, match=why):
            policy.form(wrong)
    for bad in ("not json", "[]", text.replace("4", '"4"')):
        with pytest.raises(policy.Refused):
            policy.read(bad)
    with pytest.raises(store.StoreError, match="fixed order"):   # the store keeps its bytes of the one order alone
        store.policy_word(1, json.dumps(doc))


def test_a_policy_is_never_changed_its_history_a_way_back_and_a_copy_to_another_group(url, clock):
    s, tenant, application, c = console_of(url)
    try:
        page = group_page()
        off = act(c, page, act="switch", rule="NET-TOOL", status="off")   # decision 5: a reason where it goes off
        assert off.status_code == 400 and said(off) == [escaped(words.policy_reason_needed(["NET-TOOL"]))]
        assert in_force(s, tenant)["number"] == 0 and s.policies(tenant, store.ALL) == []
        first = act(c, page, act="switch", rule="NET-TOOL", status="off", reason="too loud here")
        assert first.status_code == 200
        p1 = in_force(s, tenant)["word"]
        assert re.fullmatch(r"p1-[0-9a-f]{12}", p1) and escaped(words.policy_made("all", p1)) in first.text
        held = s.policy(tenant, store.ALL, 1)
        assert p1 == store.policy_word(1, held["document"]) and held["offs"] == {"NET-TOOL": "too loud here"}
        assert act(c, page, act="threshold", rule="HOST-RHYTHM", name="k", value="4").status_code == 200
        assert s.policy(tenant, store.ALL, 1) == held   # a change made the next one; the first is as it was
        p2 = in_force(s, tenant)["word"]
        assert policy.read(s.policy(tenant, store.ALL)["document"])["overlay"] == {
            "HOST-RHYTHM": {"thresholds": {"k": 4}}, "NET-TOOL": {"status": "off"}}
        assert s.policy(tenant, store.ALL)["offs"] == {"NET-TOOL": "too loud here"}   # carried with the rule off
        same = act(c, page, act="switch", rule="NET-TOOL", status="off", reason="again")
        assert same.status_code == 400 and said(same) == [escaped(words.POLICY_UNCHANGED)]
        back = act(c, page, act="back", number="1")
        assert back.status_code == 200 and in_force(s, tenant)["number"] == 3
        p3 = s.policy(tenant, store.ALL)
        assert p3["document"] == held["document"] and p3["word"][3:] == p1[3:] and p3["word"].startswith("p3-")
        assert (p3["kind"], p3["from_word"]) == ("back", p1)
        assert [(h["number"], h["kind"]) for h in s.policies(tenant, store.ALL)] == [(3, "back"), (2, "change"),
                                                                                    (1, "change")]
        assert act(c, "/groups", act="make", name="lab").status_code == 200
        lab = group_id(s, tenant, "lab")
        nothing = act(c, group_page(lab), act="copy", group=store.ALL)
        assert nothing.status_code == 400 and said(nothing) == [escaped(words.POLICY_NONE_TO_COPY)]
        unreasoned = act(c, page, act="copy", group=lab)   # it turns NET-TOOL off in lab
        assert unreasoned.status_code == 400 and in_force(s, tenant, lab)["number"] == 0
        copied = act(c, page, act="copy", group=lab, reason="the next stage")
        assert copied.status_code == 200
        there = s.policy(tenant, lab)
        assert there["document"] == held["document"] and (there["kind"], there["from_word"]) == ("copy", p3["word"])
        assert there["offs"] == {"NET-TOOL": "the next stage"}
        lines = [r["what"] for r in s.record(tenant)]
        assert lines[-1] == words.record_policy("lab", "none", there["word"], ["NET-TOOL turned off"],
                                                "the next stage", "copy", p3["word"], "all")
        assert words.record_policy("all", p2, p3["word"], ["HOST-RHYTHM k = as its YAML says"], None, "back",
                                   p1) in lines
        with pytest.raises(store.Stale):   # judged against the one before the one in force: nothing kept
            s.policy_add(tenant, store.ALL, 3, EMPTY, web.now(), ("a", "act"))
        shown = c.get(page).text
        assert p3["word"] in shown and escaped("too loud here") in shown and escaped(held["document"]) in shown
    finally:
        s.close()


def test_no_code_of_the_store_changes_or_removes_a_policy_once_made():
    with open(os.path.join(ROOT, "raqib2", "server", "store.py"), encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    calls = [ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
             and n.func.id in ("update", "delete") and n.args and ast.unparse(n.args[0]) == "POLICIES"]
    assert calls == []


# --- E3, decision 4: the engine judges it all, in a closed folder of that act; nothing kept on a refusal ----------

def test_switches_thresholds_and_added_rules_are_judged_by_the_engine_and_a_refusal_keeps_nothing(alpha, tmp_path):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    page = group_page()
    for data, engine_said in (
            ({"act": "threshold", "rule": "HOST-RHYTHM", "name": "k", "value": "9"}, "no longer fires"),
            ({"act": "threshold", "rule": "HOST-UNWATCHED", "name": "none_rounds", "value": "5"}, "is not editable"),
            ({"act": "switch", "rule": "NOPE-RULE", "status": "off", "reason": "x"}, "no such rule"),
            (dict(TF, act="add", fires="ls", quiet="git"), "refused by the fixture runner"),
            (dict(TF, act="add", id="lower-case"), "an id is upper-case")):
        got = act(c, page, **data)
        assert got.status_code == 400 and escaped(words.POLICY_REFUSED) in got.text, data
        assert any(engine_said in line for line in said(got)), (data, said(got))
        assert "raqib2-policy-" not in got.text and tmp_path.as_posix() not in got.text   # no path of the server's
        assert in_force(s, tenant)["number"] == 0 and s.record(tenant)[-1]["what"] == "signed in"
    home = act(c, page, act="add", id="MY-AWS", title="", when="path", values="/srv/keys, ~/.aws", severity="high",
               fires="/srv/keys/a", quiet="/srv/other/a")
    assert home.status_code == 400 and said(home) == [escaped(words.policy_home_refused(1, "MY-AWS"))]
    added = act(c, page, **dict(TF, act="add"))
    assert added.status_code == 200
    (rule,) = policy.read(s.policy(tenant, store.ALL)["document"])["added"]
    assert rule == {"fires": "terraform", "id": "MY-TF", "quiet": "ls", "severity": "high",
                    "title": "A program is run: terraform", "values": ["terraform"], "when": "program"}   # as checked
    removed = act(c, page, act="remove-rule", rule="MY-TF")
    assert removed.status_code == 400 and said(removed) == [escaped(words.policy_reason_needed(["MY-TF"]))]
    assert act(c, page, act="remove-rule", rule="MY-TF", reason="not needed").status_code == 200
    assert policy.read(s.policy(tenant, store.ALL)["document"])["added"] == []


def test_no_rule_file_is_taken_from_a_browser(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    sent = c.post(group_page(), data=dict(TF, act="add", form=form_of(c.get(group_page())), mine=PASSWORD),
                  files={"rule": ("MY-TF.yaml", b"id: MY-TF\n", "application/x-yaml")})
    assert sent.status_code == 400 and in_force(s, tenant)["number"] == 0   # a file posted: refused whole
    with open(os.path.join(ROOT, "raqib2", "server", "templates", "group.html"), encoding="ascii") as handle:
        page = handle.read()
    assert 'type="file"' not in page and "multipart" not in page
    assert "files" not in web.Console.group_act.__code__.co_names and policy.ADDED_KEYS == (
        "fires", "id", "quiet", "severity", "title", "values", "when")


def test_the_engine_judges_in_a_folder_of_its_own_made_closed_for_the_act_and_removed_after(tmp_path, monkeypatch):
    base = tmp_path / "judging"
    base.mkdir()
    seen = []
    build = policy.overlay.build

    def watched(rules, overlay=None, user_rules=None, say=None):
        home = os.path.dirname(os.path.dirname(overlay))
        seen.append((home, os.stat(home).st_mode & 0o777, sorted(os.listdir(user_rules)),
                     threading.current_thread().name))
        return build(rules, overlay=overlay, user_rules=user_rules, say=say)

    monkeypatch.setattr(policy.overlay, "build", watched)
    doc = policy.added(policy.switched(policy.empty(), "NET-TOOL", "off"), dict(TF, values=["terraform"]))
    judged, engine_said = policy.Judge(base=str(base))(doc)
    ((home, mode, rules, thread),) = seen
    assert os.path.dirname(home) == str(base) and rules == ["MY-TF"] and thread == "raqib2-policy"
    if os.name != "nt":   # a fact of POSIX: the folder is closed to every other user
        assert mode == 0o700
    assert os.listdir(str(base)) == [] and "NET-TOOL off (since -)" in engine_said["applied"]
    with pytest.raises(policy.Refused):
        policy.judge(policy.threshold(policy.empty(), "HOST-RHYTHM", "k", 9), str(base))
    assert os.listdir(str(base)) == []   # removed after a refusal too


def test_the_judging_is_bounded_off_the_loop_one_at_a_time_and_a_judging_past_its_bound_refuses(alpha,
                                                                                                monkeypatch):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    let_go, began = threading.Event(), threading.Event()

    def slow(doc, base=None):
        began.set()
        assert let_go.wait(30)   # bounded: the test lets it go below
        return policy.form(doc), {"applied": [], "off": []}

    monkeypatch.setattr(policy, "judge", slow)
    c.app.console.judge = policy.Judge(seconds=0.5)
    got = act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason="loud")
    assert began.is_set() and got.status_code == 400 and said(got) == [escaped(words.policy_bound(0.5))]
    busy = act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason="loud")
    assert busy.status_code == 400 and said(busy) == [escaped(words.policy_busy(0.5))]   # one at a time
    assert in_force(s, tenant)["number"] == 0   # nothing kept
    let_go.set()
    assert c.app.console.judge.lock.acquire(timeout=30)   # the judging ended on its own, and let the next in
    c.app.console.judge.lock.release()
    assert act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason="loud").status_code == 200


# --- E4, decision 5: each act a line in the record, and sent by the output where it is on -------------------------

def test_each_act_leaves_by_the_output_where_it_is_on(url, clock):
    s, tenant, application, c = console_of(url)
    try:
        s.output_set(tenant, fx.output_settings(), web.now(), ("alpha-admin", "output set"))
        assert act(c, "/groups", act="make", name="lab").status_code == 200
        assert act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason="loud").status_code == 200
        sent = []

        def stand(host, port, context, path, body, headers, address=None, deadline=None):
            sent.extend(json.loads(part) for part in body.split(b"\n"))
            return 200, b'{"text": "Success", "code": 0}'

        out = output.Outputs(s, lambda t, sealed: "made-up-token-0000", web.now, transport=stand, threaded=False,
                             resolver=lambda host, port, seconds: ["192.0.2.10"])
        assert out.offer(tenant, web.now())
        acts = [e["event"] for e in sent if e["event"].get("kind") == store.POLICY]
        word = in_force(s, tenant)["word"]
        assert [a["words"] for a in acts] == [
            words.finding_kind(store.POLICY) + ": by alpha-admin: " + words.record_group_made("lab", None),
            words.finding_kind(store.POLICY) + ": by alpha-admin: " + words.record_policy(
                "all", "none", word, ["NET-TOOL turned off"], "loud", "change")]
    finally:
        s.close()


# --- E5, decisions 6 and 7: the beat, the document's road, what the fleet shows ------------------------------------

def beat(client, credential, **given):
    body = dict({"beat": 60, "engine": fx.ENGINE_VERSION, "policy": "none", "blind": [], "waiting": 0, "more": False,
                 "gaps": []}, **given)
    got = client.post("/api/v1/beat", json=body, headers={"authorization": "Bearer " + credential})
    return got.status_code, got.json()


def ask(client, credential, word):
    got = client.post("/api/v1/policy", json={"policy": word}, headers={"authorization": "Bearer " + credential})
    return got.status_code, got.json()


def test_an_agent_of_0_14_0_is_answered_as_before_and_says_nothing_of_policies(alpha):
    _got, token = make_token(alpha["client"])
    one, events = enrolled(alpha["tmp"], alpha["app"], token)
    write(events, alpha["clock"], "alpha-run")
    assert one.run(once=True) == 0
    beats = [(given, status, json.loads(text)) for path, given, status, text in one.transport.said if path == "beat"]
    assert beats and agent.__name__ == "raqib2.agent"
    for given, status, answered in beats:
        assert "takes" not in given and given["policy"] == "none"
        assert status == 200 and set(answered) <= {"word", "beat", "gaps", "identity"} and "policy" not in answered
    state = alpha["store"].policy_states(alpha["tenant"], ["alpha-laptop.example"])["alpha-laptop.example"]
    assert state["said"] is None and web.policy_shown(state)["state"] == "none"


def test_the_beat_takes_what_an_endpoint_says_and_the_document_goes_to_its_own_credential_alone(url, tmp_path, clock):
    s, tenant, application, c = console_of(url)
    try:
        wire = TestClient(application, base_url=SERVER, client=("192.0.2.10", 50000))
        credentials = {}
        for name in ("held.example", "behind.example", "refused.example", "older.example", "lab.example"):
            _got, token = make_token(c)
            one, _events = enrolled(tmp_path, application, token, name=name)
            credentials[name] = one.credential()
        assert act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason="loud").status_code == 200
        p1 = in_force(s, tenant)["word"]
        assert act(c, group_page(), act="threshold", rule="HOST-RHYTHM", name="k", value="4").status_code == 200
        p2 = in_force(s, tenant)["word"]
        assert beat(wire, credentials["held.example"], takes=True, policy="none") == (
            200, {"word": "heard", "beat": 60, "gaps": 0, "policy": p2})
        status, document = ask(wire, credentials["held.example"], p2)
        assert status == 200 and document["policy"] == p2
        assert store.policy_word(2, document["document"]) == p2   # the bytes make the word
        assert policy.read(document["document"])["overlay"]["HOST-RHYTHM"] == {"thresholds": {"k": 4}}
        for asked in (p1, "none", "p9-000000000000"):   # another policy of its history, or none: not given
            assert ask(wire, credentials["held.example"], asked) == (404, {"word": "not found", "policy": p2})
        assert beat(wire, credentials["held.example"], takes=True, policy=p2, off=[
            {"rule": "NET-TOOL", "why": "off by the policy " + p2}])[1]["policy"] == p2
        assert beat(wire, credentials["behind.example"], takes=True, policy=p1)[1]["policy"] == p2
        assert beat(wire, credentials["refused.example"], takes=True, policy=p1, refused={
            "policy": p2, "why": "HOST-RHYTHM: its engine says no"})[1]["policy"] == p2
        assert act(c, "/groups", act="make", name="lab").status_code == 200
        lab = group_id(s, tenant, "lab")
        assert act(c, "/endpoint?name=lab.example", act="move", group=lab).status_code == 200
        assert beat(wire, credentials["lab.example"], takes=True)[1]["policy"] == "none"   # its own group's word
        assert ask(wire, credentials["lab.example"], p2) == (404, {"word": "not found", "policy": "none"})
        assert ask(wire, "%s.%s.%s" % (tenant, "0" * 32, "x" * 43), p2)[0] == 401   # a credential not known
        for wrong in ({"takes": "yes"}, {"off": []}, {"takes": True, "off": [{"rule": "X"}]},
                      {"takes": True, "off": [{"rule": "R-%d" % i, "why": "x"} for i in range(65)]},
                      {"takes": True, "refused": {"policy": p2, "why": "x" * 1001}}):
            assert beat(wire, credentials["held.example"], **wrong)[0] == 400, wrong
        fleet = c.get("/fleet").text
        rows = {name: fleet.split(name + "</a>", 1)[1].split("</tr>", 1)[0] for name in credentials}
        assert words.STATES["held"] in rows["held.example"] and p2 in rows["held.example"]
        assert words.STATES["behind"] in rows["behind.example"] and p1 in rows["behind.example"] and (
            p2 in rows["behind.example"])
        assert words.STATES["refused"] in rows["refused.example"] and escaped(
            "HOST-RHYTHM: its engine says no") in rows["refused.example"]
        assert words.STATES["none"] in rows["older.example"] and ">lab</a>" in rows["lab.example"]
        page = c.get("/endpoint?name=held.example").text
        assert escaped("off by the policy " + p2) in page and "loud" in page   # its engine's word, the reason given
        assert escaped(words.POLICY_TAKING_NONE) in c.get("/endpoint?name=older.example").text
        members = c.get(group_page()).text
        assert words.STATES["held"] in members and words.STATES["behind"] in members
        said_ = s.policy_states(tenant, ["held.example"])["held.example"]["said"]
        assert said_["off"] == [{"rule": "NET-TOOL", "why": "off by the policy " + p2}] and said_["refused"] is None
        assert beat(wire, credentials["held.example"])[0] == 200   # said nothing of policies: taking none again
        assert web.policy_shown(s.policy_states(tenant, ["held.example"])["held.example"])["state"] == "none"
    finally:
        s.close()


def test_what_is_shown_is_what_the_endpoint_said():
    base = {"group": store.ALL, "group_name": "all", "number": 2, "word": "p2-bbbbbbbbbbbb",
            "made": fx.at(10), "moved": None}
    said_ = {"takes": True, "word": "p2-bbbbbbbbbbbb", "since": fx.at(20), "at": fx.at(30), "off": [],
             "refused_word": None, "refused": None}
    assert web.policy_shown(dict(base, said=None))["state"] == "none"
    assert web.policy_shown(dict(base, said=dict(said_, takes=False)))["state"] == "none"
    assert web.policy_shown(dict(base, said=said_))["state"] == "held"
    behind = web.policy_shown(dict(base, moved=fx.at(15), said=dict(said_, word="p1-aaaaaaaaaaaa")))
    assert (behind["state"], behind["held"], behind["word"], behind["since"]) == (
        "behind", "p1-aaaaaaaaaaaa", "p2-bbbbbbbbbbbb", fx.at(15))
    refused = web.policy_shown(dict(base, said=dict(said_, word="p1-aaaaaaaaaaaa", refused_word="p2-bbbbbbbbbbbb",
                                                     refused="no")))
    assert refused["state"] == "refused" and refused["refused"] == {"word": "p2-bbbbbbbbbbbb", "why": "no"}
    older = web.policy_shown(dict(base, said=dict(said_, word="p1-aaaaaaaaaaaa", refused_word="p0-cccccccccccc",
                                                   refused="no")))
    assert older["state"] == "behind"   # a refusal of another policy than its group's: it is behind


# --- E6, decision 10: the page of settings ------------------------------------------------------------------------

def test_the_page_of_settings_says_every_setting_and_where_it_is_set(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    page = c.get("/settings")
    assert page.status_code == 200 and 'href="/settings"' in page.text and 'href="/groups"' in page.text
    for what, href, name in words.SETTINGS_CONSOLE:
        assert escaped(what) in page.text and 'href="%s"' % href in page.text and escaped(name) in page.text
    for what, how in words.SETTINGS_SHELL + words.SETTINGS_ALWAYS:
        assert escaped(what) in page.text and escaped(how) in page.text
    assert escaped(words.SETTINGS_ALWAYS_SAID) in page.text and escaped(words.SETTINGS_SHELL_SAID) in page.text
    s.group_add(tenant, "a1" * 16, "lab", web.now(), ("alpha-admin", "made"))
    beta = store.new_tenant_id()
    s.tenant_add(beta, "Beta organisation", web.now())
    s.group_add(beta, "b1" * 16, "beta-lab", web.now(), ("beta-admin", "made"))
    s.group_add(beta, "b2" * 16, "beta-two", web.now(), ("beta-admin", "made"))
    counted = re.search(r"%s</dt><dd>([0-9]+)</dd>" % re.escape(words.SETTINGS_GROUPS), c.get("/settings").text)
    assert counted.group(1) == "2"   # its own groups, all among them; never another organisation's


def test_the_api_s_new_route_and_the_new_pages_are_named_for_the_log():
    for path in ("/groups", "/group", "/settings", "/api/v1/policy"):
        assert path in web.PATHS
    assert [r.path for r in api.Api(None, None).routes()].count("/api/v1/policy") == 1
