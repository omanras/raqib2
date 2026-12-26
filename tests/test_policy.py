"""ADR-0012, the server's side (P3.2): groups, policies judged by the engine before they are kept, the record's lines
and the output, the beat's answer and the document's road, what the fleet shows, and the page of settings. The app
runs in process under starlette's test client; the engine is this tree's, called and not changed. The tests of the
store and of the pages run on SQLite and on each database RAQIB2_TEST_DATABASES names; none skips."""

import ast
import hashlib
import json
import os
import re
import sys
import time
import types

import pytest
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2 import agent
from raqib2.server import api, output, policy, store, web, words
from test_ingest import (PASSWORD, SERVER, add_account, alpha, clock, console_of, enrolled,  # noqa: F401
                         fast_digests, form_of, make_token, page_client, sign_in, url, write)
from test_server_provider import act as provider_act, provider_installation
import test_ingest  # noqa: E402


def console_of(url_, *args, **kwargs):  # noqa: F811 - ADR-0023 K-8 q-2: on a database server a policy is judged in
    """the installation's own folder, the state's: the console is given one there, as install-server.sh gives it."""
    return test_ingest.console_of(url_, *args, state=fx.state_of(url_), **kwargs)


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
    with store.open(url) as s:
        a = fx.fill(s, tmp_path)
        s.output_set(a["tenant"], fx.output_settings(), fx.at(50), (a["who"], "alpha act output"))
        before = fx.everything(s, a["tenant"])
    made = store._engine(fx.stores_of(url)[0])
    with made.begin() as c:   # the store as version 3 left it: none of version 4's tables, and its number
        for table in (store.PLACES_SAID, store.POLICY_SAID, store.POLICIES, store.MEMBERS, store.GROUPS):
            table.drop(c)   # and version 5's (ADR-0014 E-4): the steps run one after the other
        c.execute(store.update(store.SCHEMA).values(version=3, copying=None))
    made.dispose()
    assert set(fx.held_tables(url)) & {"raqib2_groups", "raqib2_members", "raqib2_policies"} == set()
    with store.open_source(url) as s:   # ADR-0023: its customer not served
        assert set(s.not_served().values()) == {"older"}
    fx.moved(url)   # ADR-0017 A-1: the one road
    with store.open(url) as s:
        assert s.version == store.VERSION == 13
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
            "location"] == "/overview"
        assert op.get("/groups").status_code == 200
        assert provider_act(op, clock, "/groups", key, act="make", name="lab").status_code == 403
        assert op.post("/provider", data={"form": form, "act": "leave"}).headers["location"] == "/provider"
        clock.t += web.STEP
        inside = provider_act(op, clock, "/provider", key, act="enter", role="administrator", tenant=alpha_,
                              reason="the customer's ticket 7")
        assert inside.headers["location"] == "/overview"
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
        assert lines[-1] == words.record_policy("lab", "none", there["word"], ["NET-TOOL"], ["NET-TOOL turned off"],
                                                "the next stage", "copy", p3["word"], "all")
        assert words.record_policy("all", p2, p3["word"], [], ["HOST-RHYTHM k = as its YAML says"], None, "back",
                                   p1) in lines
        acts = [f for f in s.findings(tenant) if f["kind"] == store.POLICY]   # A-4: an alarm where a rule goes off
        assert [f["alarm"] for f in acts] == [1, 0, 0, 0, 1]   # p1 off; p2 a threshold; back; lab made; lab's copy
        with pytest.raises(store.Stale):   # judged against the one before the one in force: nothing kept
            s.policy_add(tenant, store.ALL, 3, EMPTY, web.now(), ("a", "act"))
        shown = c.get(page).text
        assert p3["word"] in shown and escaped("too loud here") in shown and escaped(held["document"]) in shown
    finally:
        s.close()


def test_no_code_of_the_store_changes_or_removes_a_policy_once_made():
    with open(os.path.join(ROOT, "raqib2", "server", "store.py"), encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    calls = [ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.Call) and (
        (isinstance(n.func, ast.Name) and n.func.id in ("update", "delete") and n.args and
         ast.unparse(n.args[0]) == "POLICIES") or
        (isinstance(n.func, ast.Attribute) and n.func.attr in ("update", "delete") and
         ast.unparse(n.func.value) == "POLICIES"))]
    assert calls == [] and "POLICIES.update" not in ast.unparse(tree) and "POLICIES.delete" not in ast.unparse(tree)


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
    many = act(c, page, **dict(TF, act="add", values=", ".join("tool%d" % n for n in range(33))))   # A-5: the
    assert many.status_code == 400 and any("33 given: at most 32" in line for line in said(many))    # engine's bound
    long_ = act(c, page, **dict(TF, act="add", values="terraform," + "x" * policy.VALUES_TEXT_MOST))
    assert long_.status_code == 400 and said(long_) == [escaped(words.field_too_long(
        words.FORM_VALUES, policy.VALUES_TEXT_MOST))]   # A-5: a field past its bound refused, never cut
    added = act(c, page, **dict(TF, act="add", values="Terraform.exe"))
    assert added.status_code == 200
    (rule,) = policy.read(s.policy(tenant, store.ALL)["document"])["added"]
    assert rule == {"fires": "terraform", "id": "MY-TF", "quiet": "ls", "severity": "high",   # checked, its names
                    "title": "A program is run: terraform, terraform.exe, Terraform.exe",     # as typed (A-5)
                    "values": ["Terraform.exe"], "when": "program"}
    removed = act(c, page, act="remove-rule", rule="MY-TF")
    assert removed.status_code == 400 and said(removed) == [escaped(words.policy_reason_needed(["MY-TF"]))]
    same = act(c, page, act="back", number="1", reason="x")   # the document in force: refused, no new policy
    assert same.status_code == 400 and said(same) == [escaped(words.POLICY_UNCHANGED)]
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


def test_the_engine_judges_in_a_child_of_the_server_s_own_python_in_a_folder_closed_for_the_act(tmp_path):
    """A-1: the child is the server's own interpreter, isolated, no shell; the folder is made by the server (0700)
    under the place given, the child's working folder, and removed by the server after."""
    base = tmp_path / "judging"
    base.mkdir()
    command = policy.child_command(policy.code_folders())
    assert command[:4] == [policy.sys.executable, "-I", "-B", "-c"] and "shell" not in policy.Judge.run.__code__.co_names
    doc = policy.added(policy.switched(policy.empty(), "NET-TOOL", "off"), dict(TF, values=["terraform"]))
    judged, engine_said = policy.Judge(base=str(base))(doc)
    assert judged["added"][0]["title"] == "A program is run: terraform" and "NET-TOOL off (since -)" in engine_said[
        "applied"] and os.listdir(str(base)) == []
    with pytest.raises(policy.Refused, match="no longer fires"):
        policy.Judge(base=str(base))(policy.threshold(policy.empty(), "HOST-RHYTHM", "k", 9))
    assert os.listdir(str(base)) == []   # removed after a refusal too
    seen = [sys.executable, "-I", "-c", "import json, os; print(json.dumps({'answer': 'refused', 'lines': ["
            "oct(os.stat('.').st_mode & 0o777), os.getcwd(), sorted(os.environ)]}))"]
    with pytest.raises(policy.Refused) as told:
        policy.Judge(base=str(base), command=lambda folders: seen)(doc)
    mode, where, names = told.value.lines
    # the folder as the system names it whole: a child on Windows may say a short name of the same folder
    assert os.path.realpath(os.path.dirname(where)) == os.path.realpath(str(base)) and os.listdir(str(base)) == []
    assert "RAQIB2_TEST_DATABASES" not in names and "RAQIB2_DB" not in names   # nothing of the server's given
    if os.name != "nt":   # a fact of POSIX: the folder is closed to every other user
        assert mode == "0o700"
    with pytest.raises(policy.Refused) as told:   # no place given: the system's place for temporary folders
        policy.Judge(command=lambda folders: seen)(doc)
    assert os.path.realpath(os.path.dirname(told.value.lines[1])) == os.path.realpath(policy.tempfile.gettempdir())
    assert not os.path.exists(told.value.lines[1])


SLOW = ("import os, sys, time; open('slow', 'w').write(str(os.getpid())); sys.stdout.flush(); "
        "time.sleep(600)")   # a child that does not answer within its bound (ended by the server, bounded)


def bounded_child(monkeypatch, clock):
    """ADR-0023 T-1: the judging's child is a real one, and its wait's bound is of the test's own clock: once the child
    is seen to run, all of that bound passes there. Returns the children made."""
    made = []

    class Child(policy.subprocess.Popen):
        over = False

        def wait(self, timeout=None):
            if self.over or timeout is None:
                return super().wait(fx.HUNG)
            fx.until(lambda: os.path.exists(os.path.join(self.home, "slow")), "the child's beginning")
            clock.moved(timeout)
            raise policy.subprocess.TimeoutExpired(self.args, timeout)

        def kill(self):
            self.over = True
            super().kill()

    def begun(*args, **kwargs):
        made.append(Child(*args, **kwargs))
        made[-1].home = kwargs["cwd"]
        return made[-1]
    monkeypatch.setattr(policy, "subprocess", types.SimpleNamespace(**dict(vars(policy.subprocess), Popen=begun)))
    return made


def test_a_judging_past_its_bound_is_ended_its_folder_removed_and_one_runs_at_a_time(tmp_path, monkeypatch):
    base = tmp_path / "judging"
    base.mkdir()
    judge = policy.Judge(seconds=1, base=str(base), command=lambda folders: [sys.executable, "-I", "-c", SLOW])
    clock_ = fx.OwnClock()
    with monkeypatch.context() as m:
        made = bounded_child(m, clock_)
        with pytest.raises(policy.Ended) as told:
            judge(policy.switched(policy.empty(), "NET-TOOL", "off"))
    assert told.value.lines == [words.policy_bound(1)]
    assert clock_.at == 1 and len(made) == 1 and made[0].poll() is not None   # T-1: waited for its bound, no more, and
    #                                                                           ended there by the server
    assert os.listdir(str(base)) == []   # its folder removed by the server
    assert judge.lock.acquire(blocking=False)   # it holds nothing after
    with pytest.raises(policy.Busy) as busy:   # one at a time: a change that finds one running refused at once
        judge(policy.empty())
    assert busy.value.lines == [words.POLICY_BUSY] and "organisation" not in words.POLICY_BUSY
    judge.lock.release()
    left = []
    stuck = policy.Judge(base=str(base), command=lambda folders: [sys.executable, "-I", "-c", "print('{}')"],
                         left=lambda path, said_: left.append((path, said_)))
    original = policy.removed_folder
    try:
        policy.removed_folder = lambda home: (original(home), "PermissionError")[1]   # as a removal that failed
        with pytest.raises(policy.Refused):
            stuck(policy.empty())
    finally:
        policy.removed_folder = original
    assert len(left) == 1 and left[0][1] == "PermissionError"   # A-5: told to the server's log
    unstarted = policy.Judge(base=str(base), command=lambda folders: [str(base / "no-such-interpreter")])
    with pytest.raises(policy.Refused) as told:   # a child that cannot be started: said by its kind, nothing kept
        unstarted(policy.empty())
    assert told.value.lines == [words.policy_fault("FileNotFoundError")] and os.listdir(str(base)) == []


def test_a_judging_ended_at_its_bound_is_a_finding_and_a_log_line_and_busy_is_said_at_once(alpha, caplog):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    console_ = c.app.console
    console_.judge = policy.Judge(seconds=1, base=str(alpha["tmp"]), command=lambda folders: [
        sys.executable, "-I", "-c", SLOW])
    with caplog.at_level("ERROR", logger="raqib2.server.web"):
        got = act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason="loud")
    assert got.status_code == 400 and said(got) == [escaped(words.policy_bound(1))]
    (ended,) = [f for f in s.findings(tenant) if f["kind"] == store.JUDGING]
    assert ended["alarm"] == 0 and ended["detail"] == words.judging_ended_said(1, "alpha-admin")
    assert words.LOG_JUDGING_ENDED % 1 in caplog.text and tenant not in caplog.text
    assert in_force(s, tenant)["number"] == 0 and not [p for p in os.listdir(str(alpha["tmp"]))
                                                       if p.startswith("raqib2-policy-")]
    assert console_.judge.lock.acquire(blocking=False)   # as if another organisation's judging ran now
    try:
        busy = act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason="loud")
        assert busy.status_code == 400 and said(busy) == [escaped(words.POLICY_BUSY)]
    finally:
        console_.judge.lock.release()
    asked = []
    console_.judge = lambda doc: asked.append(doc) or (doc, {"applied": [], "off": []})
    nothing = act(c, group_page(), act="switch", rule="NET-TOOL", status="on", reason="x")   # on already
    assert nothing.status_code == 400 and said(nothing) == [escaped(words.POLICY_UNCHANGED)] and asked == []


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
                "all", "none", word, ["NET-TOOL"], ["NET-TOOL turned off"], "loud", "change")]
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


# A-8: a beat of an agent of 0.14.0, kept as its bytes (made-up values of its form, as its send_beat wrote them: its
# keys in its order, compact JSON), and the answer it was given, as its bytes - held whatever the tree's agent becomes
BEAT_0_14_0 = (b'{"beat":60,"engine":"0.19.0+r2.1","policy":"none","blind":[],"waiting":0,"more":false,"gaps":[],'
               b'"identity":{"host":"alpha-laptop.example","system":"linux","version":"6.1.0","interfaces":[{"name":'
               b'"eth0","mac":"02:00:5e:10:00:01","device":true,"ipv4":["192.0.2.21"],"ipv6":[]}],"not read":[]},'
               b'"local":"192.0.2.21"}')
ANSWER_0_14_0 = b'{"beat":60,"gaps":0,"identity":"kept","word":"heard"}'


def test_an_agent_of_0_14_0_is_answered_as_before_and_says_nothing_of_policies(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    _got, token = make_token(c)
    one, _events = enrolled(alpha["tmp"], alpha["app"], token)
    wire = TestClient(alpha["app"], base_url=SERVER, client=("192.0.2.21", 50000))
    headers = {"authorization": "Bearer " + one.credential(), "content-type": "application/json"}
    got = wire.post("/api/v1/beat", content=BEAT_0_14_0, headers=headers)
    assert (got.status_code, got.content) == (200, ANSWER_0_14_0)
    assert act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason="loud").status_code == 200
    again = wire.post("/api/v1/beat", content=BEAT_0_14_0, headers=headers)   # a policy in force now: the same
    assert (again.status_code, again.content) == (200, ANSWER_0_14_0)
    state = s.policy_states(tenant, ["alpha-laptop.example"])["alpha-laptop.example"]
    assert state["said"] is None and web.policy_shown(state)["state"] == "none"


def test_the_beat_takes_what_an_endpoint_says_and_the_document_goes_to_its_own_credential_alone(url, tmp_path, clock):
    s, tenant, application, c = console_of(url)
    try:
        wire = TestClient(application, base_url=SERVER, client=("192.0.2.10", 50000))
        credentials = {}
        for name in ("held.example", "behind.example", "refused.example", "older.example", "lab.example",
                     "said.example"):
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
        assert beat(wire, credentials["behind.example"], takes=True, policy=p1, off=[
            {"rule": "NET-TOOL", "why": "off by the policy " + p1}])[1]["policy"] == p2
        assert beat(wire, credentials["refused.example"], takes=True, policy=p1, refused={
            "policy": p2, "why": "HOST-RHYTHM: its engine says no"})[1]["policy"] == p2
        assert act(c, "/groups", act="make", name="lab").status_code == 200
        lab = group_id(s, tenant, "lab")
        assert act(c, "/endpoint?name=lab.example", act="move", group=lab).status_code == 200
        assert beat(wire, credentials["lab.example"], takes=True)[1]["policy"] == "none"   # its own group's word
        assert ask(wire, credentials["lab.example"], p2) == (404, {"word": "not found", "policy": "none"})
        assert ask(wire, "%s.%s.%s" % (tenant, "0" * 32, "x" * 43), p2)[0] == 401   # a credential not known
        # A-6: the reasons beside its rules off are those of the policy whose word it holds
        assert act(c, group_page(), act="switch", rule="NET-TOOL", status="on").status_code == 200
        assert act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason="quieter").status_code == 200
        behind = c.get("/endpoint?name=behind.example").text
        assert ">loud</td>" in behind and ">quieter</td>" not in behind
        assert beat(wire, credentials["held.example"], takes=True, policy="p7-000000000000", off=[
            {"rule": "NET-TOOL", "why": "off"}])[0] == 200
        assert escaped(words.POLICY_REASONS_NOT_KEPT) in c.get("/endpoint?name=held.example").text
        assert beat(wire, credentials["held.example"], takes=True, policy=p2, off=[
            {"rule": "NET-TOOL", "why": "off by the policy " + p2}])[0] == 200
        fleet = c.get("/fleet").text
        rows = {name: fleet.split(name + "</a>", 1)[1].split("</tr>", 1)[0] for name in credentials}
        assert words.STATES["behind"] in rows["held.example"] and p2 in rows["held.example"]   # p4 in force now
        assert words.STATES["behind"] in rows["behind.example"] and p1 in rows["behind.example"]
        assert words.STATES["none"] in rows["older.example"] and ">lab</a>" in rows["lab.example"]
        assert escaped(words.POLICY_TAKING_NONE) in c.get("/endpoint?name=older.example").text
        assert beat(wire, credentials["refused.example"], takes=True, policy=p1, refused={
            "policy": in_force(s, tenant)["word"], "why": "HOST-RHYTHM: its engine says no"})[0] == 200
        refused_row = c.get("/fleet").text.split("refused.example</a>", 1)[1].split("</tr>", 1)[0]
        assert words.STATES["refused"] in refused_row and escaped("HOST-RHYTHM: its engine says no") in refused_row
        members = c.get(group_page()).text   # A-6: when each last said it, and whether it is silent
        assert words.STATES["active"] in members and words.STATES["behind"] in members and web.now() in members
        assert beat(wire, credentials["held.example"])[0] == 200   # said nothing of policies: taking none again
        assert web.policy_shown(s.policy_states(tenant, ["held.example"])["held.example"])["state"] == "none"
    finally:
        s.close()


def test_what_an_endpoint_says_of_its_policy_never_costs_its_beat(url, tmp_path, clock):
    """A-3: up to 128 rules off kept, the rest counted and said; a reason past its bound cut and marked cut; no list
    said is shown as not said; a part not of its form left out - and the beat's own parts taken all the same."""
    s, tenant, application, c = console_of(url)
    try:
        wire = TestClient(application, base_url=SERVER, client=("192.0.2.10", 50000))
        _got, token = make_token(c)
        one, _events = enrolled(tmp_path, application, token, name="said.example")
        credential = one.credential()
        off = [{"rule": "R-%d" % n, "why": "off"} for n in range(store.SAID_OFF_MOST + 1)] + [{"rule": 7}]
        off[0]["why"] = "x" * 300
        gap = [{"kind": "dropped", "detail": "a gap said beside it"}]
        got = beat(wire, credential, takes=True, off=off, gaps=gap,
                   refused={"policy": "p2-bbbbbbbbbbbb", "why": "y" * 1500})
        assert got[0] == 200 and got[1]["gaps"] == 1   # the beat whole: its gap taken
        said_ = s.policy_states(tenant, ["said.example"])["said.example"]["said"]
        assert len(said_["off"]) == store.SAID_OFF_MOST and said_["more"] == 2
        assert said_["off"][0] == {"rule": "R-0", "why": "x" * store.SAID_WHY_MOST, "cut": True}
        assert said_["refused"] == "y" * store.REASON and said_["refused_cut"] is True
        page = c.get("/endpoint?name=said.example").text
        assert escaped(words.said_more(2, store.SAID_OFF_MOST)) in page and escaped(words.POLICY_WHY_CUT) in page
        assert beat(wire, credential, takes=True)[0] == 200   # no list said: not said, never none off
        assert s.policy_states(tenant, ["said.example"])["said.example"]["said"]["off"] is None
        page = c.get("/endpoint?name=said.example").text
        assert escaped(words.POLICY_SAID_OFF_NOT_SAID) in page and escaped(words.POLICY_SAID_OFF_NONE) not in page
        for odd in ({"off": "all of them"}, {"off": [], "refused": "no"}, {"refused": {"policy": 3, "why": "x"}}):
            assert beat(wire, credential, takes=True, **odd)[0] == 200, odd
        assert beat(wire, credential, takes="yes", off=[{"rule": "X", "why": "y"}])[0] == 200   # not taking: none
        assert s.policy_states(tenant, ["said.example"])["said.example"]["said"]["takes"] is False
    finally:
        s.close()


def test_an_endpoint_whose_group_is_not_kept_is_shown_so_given_no_policy_and_a_finding_said(url, tmp_path, clock):
    """A-6: nothing falls back to `all`."""
    s, tenant, application, c = console_of(url)
    try:
        wire = TestClient(application, base_url=SERVER, client=("192.0.2.10", 50000))
        _got, token = make_token(c)
        one, _events = enrolled(tmp_path, application, token, name="lost.example")
        assert act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason="loud").status_code == 200
        word = in_force(s, tenant)["word"]
        assert act(c, "/groups", act="make", name="lab").status_code == 200
        lab = group_id(s, tenant, "lab")
        assert act(c, "/endpoint?name=lost.example", act="move", group=lab).status_code == 200
        fx.tamper(url, lambda st: st.delete(st.GROUPS).where(st.GROUPS.c.id == lab))   # as one who holds the database
        for _n in range(2):
            status, answered = beat(wire, one.credential(), takes=True, policy=word)
            assert status == 200 and "policy" not in answered   # given no policy: not `all`'s
        assert ask(wire, one.credential(), word) == (404, {"word": "not found"})
        (lost,) = [f for f in s.findings(tenant) if f["kind"] == store.GROUP_LOST]   # once for its move
        assert lost["alarm"] == 1 and lost["endpoint"] == "lost.example"
        assert words.STATES["lost"] in c.get("/fleet").text
        assert escaped(words.POLICY_LOST) in c.get("/endpoint?name=lost.example").text
        assert s.endpoint_policy(tenant, "lost.example")["kept"] is False and in_force(s, tenant)["endpoints"] == 0
        assert act(c, "/endpoint?name=lost.example", act="move", group=store.ALL).status_code == 200
        assert beat(wire, one.credential(), takes=True, policy=word)[1]["policy"] == word
    finally:
        s.close()


def test_what_is_shown_is_what_the_endpoint_said():
    base = {"group": store.ALL, "group_name": "all", "number": 2, "word": "p2-bbbbbbbbbbbb", "kept": True,
            "made": fx.at(10), "moved": None, "heard": None, "quiet": None}
    said_ = {"takes": True, "word": "p2-bbbbbbbbbbbb", "since": fx.at(20), "at": fx.at(30), "off": [], "more": 0,
             "refused_word": None, "refused": None, "refused_cut": False}
    assert web.policy_shown(dict(base, said=None))["state"] == "none"
    assert web.policy_shown(dict(base, said=dict(said_, takes=False)))["state"] == "none"
    assert web.policy_shown(dict(base, said=said_))["state"] == "held"
    behind = web.policy_shown(dict(base, moved=fx.at(15), said=dict(said_, word="p1-aaaaaaaaaaaa")))
    assert (behind["state"], behind["held"], behind["word"], behind["since"]) == (
        "behind", "p1-aaaaaaaaaaaa", "p2-bbbbbbbbbbbb", fx.at(15))
    refused = web.policy_shown(dict(base, said=dict(said_, word="p1-aaaaaaaaaaaa", refused_word="p2-bbbbbbbbbbbb",
                                                     refused="no")))
    assert refused["state"] == "refused" and refused["refused"] == {"word": "p2-bbbbbbbbbbbb", "why": "no",
                                                                    "cut": False}
    older = web.policy_shown(dict(base, said=dict(said_, word="p1-aaaaaaaaaaaa", refused_word="p0-cccccccccccc",
                                                   refused="no")))
    assert older["state"] == "behind"   # a refusal of another policy than its group's: it is behind
    lost = web.policy_shown(dict(base, kept=False, group_name=None, number=0, word=None, said=said_))
    assert lost["state"] == "lost" and lost["href"] is None


def test_a_policy_made_on_one_no_longer_in_force_is_refused_and_the_page_says_so(alpha):
    """A-2: one read of the policy in force serves the change; the store refuses, keeping nothing, where another
    was made in the meantime - here by another administrator while the engine judged."""
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    console_ = c.app.console
    other = policy.canonical(policy.switched(policy.empty(), "NET-TOOL", "off"))

    def meanwhile(doc):
        s.policy_add(tenant, store.ALL, 1, other, web.now(), ("alpha-other", "the other's act"), reason="theirs",
                     offs={"NET-TOOL": "theirs"})
        return policy.form(doc), {"applied": [], "off": []}

    console_.judge = meanwhile
    got = act(c, group_page(), act="threshold", rule="HOST-RHYTHM", name="k", value="4")
    assert got.status_code == 409 and escaped(words.POLICY_STALE) in got.text
    held = s.policy(tenant, store.ALL)
    assert (held["number"], held["document"], held["maker"]) == (1, other, "alpha-other")   # theirs kept, not undone
    assert s.record(tenant)[-1]["what"] == "the other's act" and len(s.policies(tenant, store.ALL)) == 1


def test_an_act_s_finding_says_where_it_is_cut_and_names_the_holes_before_the_reason(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    reason = "r" * store.REASON
    assert act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason=reason).status_code == 200
    (finding,) = [f for f in s.findings(tenant) if f["kind"] == store.POLICY]
    assert finding["alarm"] == 1 and finding["detail"].endswith(store.CUT)
    assert len(finding["detail"].encode("utf-8")) <= store.REASON
    head = "by alpha-admin: policy of the group all: none, then %s (a change); turned off or removed: NET-TOOL; " \
           "reason: " % in_force(s, tenant)["word"]
    assert finding["detail"].startswith(head)   # who, the group, both words, the rules off, before the reason
    assert reason in s.record(tenant)[-1]["what"]   # the record holds the whole line


def test_group_names_are_one_whatever_their_case_and_a_tenant_holds_at_most_groups_most(url, clock):
    s, tenant, application, c = console_of(url)
    try:
        assert act(c, "/groups", act="make", name="lab").status_code == 200
        for name in ("Lab", "LAB", "All", "ALL"):
            got = act(c, "/groups", act="make", name=name)
            assert got.status_code == 400 and escaped(words.GROUP_HELD) in got.text, name
        lab = group_id(s, tenant, "lab")
        assert act(c, group_page(lab), act="rename", name="LAB").status_code == 200   # itself, in another case
        assert [g["name"] for g in s.group_list(tenant)] == ["all", "LAB"]
        assert act(c, group_page(lab), act="rename", name="All").status_code == 400
        long_name = act(c, "/groups", act="make", name="n" * (store.NAME + 1))
        assert long_name.status_code == 400 and escaped(words.field_too_long(words.GROUP_NAME, store.NAME)) in (
            long_name.text)
        for n in range(store.GROUPS_MOST - 2):
            s.group_add(tenant, "%032x" % (n + 1), "group %d" % n, web.now(), ("alpha-admin", "made"))
        assert len(s.group_list(tenant)) == store.GROUPS_MOST
        with pytest.raises(store.StoreError, match="the most"):
            s.group_add(tenant, "%032x" % 999, "one more", web.now(), ("alpha-admin", "made"))
        got = act(c, "/groups", act="make", name="one more")
        assert got.status_code == 400 and escaped(words.GROUP_HELD) in got.text
    finally:
        s.close()


# --- E6, decision 10: the page of settings ------------------------------------------------------------------------

def test_the_page_of_settings_says_every_setting_and_where_it_is_set(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    page = c.get("/settings")
    assert page.status_code == 200 and 'href="/settings"' in page.text and 'href="/groups"' in page.text
    for what, href, name in words.SETTINGS_CONSOLE:
        assert escaped(what) in page.text and 'href="%s"' % href in page.text and escaped(name) in page.text
    for what, how in words.SETTINGS_ALWAYS:
        assert escaped(what) in page.text and escaped(how) in page.text
    assert escaped(words.SETTINGS_ALWAYS_SAID) in page.text
    for what in words.SETTINGS_INSTALLATION:   # ADR-0013: brought to the console, on the installation's own page
        assert escaped(what) in page.text
    assert escaped(words.SETTINGS_INSTALLATION_SAID) in page.text and 'href="/installation"' in page.text
    s.group_add(tenant, "a1" * 16, "lab", web.now(), ("alpha-admin", "made"))
    beta = store.new_tenant_id()
    s.tenant_add(beta, "Beta organisation", web.now())
    s.group_add(beta, "b1" * 16, "beta-lab", web.now(), ("beta-admin", "made"))
    s.group_add(beta, "b2" * 16, "beta-two", web.now(), ("beta-admin", "made"))
    counted = re.search(r"%s</dt><dd>([0-9]+)</dd>" % re.escape(words.SETTINGS_GROUPS), c.get("/settings").text)
    assert counted.group(1) == "2"   # its own groups, all among them; never another organisation's


def test_a_beat_and_the_document_s_road_read_their_own_endpoint_s_group_alone():
    """A-6: never the whole tenant's groups and counts at each beat."""
    with open(os.path.join(ROOT, "raqib2", "server", "api.py"), encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    for function in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name in ("beat", "policy_of")]:
        called = {n.func.attr for n in ast.walk(function) if isinstance(n, ast.Call) and isinstance(
            n.func, ast.Attribute) and ast.unparse(n.func.value) == "self.store"}
        assert "endpoint_policy" in called and not called & {"policy_states", "group_list"}, function.name


def test_the_api_s_new_route_and_the_new_pages_are_named_for_the_log():
    for path in ("/groups", "/group", "/settings", "/api/v1/policy"):
        assert path in web.PATHS
    assert [r.path for r in api.Api(None, None).routes()].count("/api/v1/policy") == 1


# --- ADR-0012 C-13 (P3.3b): the judging's child and its folder said truly; what was said written when it changed ---

def test_a_judging_ended_whose_folder_could_not_be_removed_says_so_and_a_child_not_seen_ended_is_logged(
        alpha, caplog, monkeypatch):
    """C-13 (G-1, G-2): the finding says the folder removed only where it was; a child not seen ended after it was
    ended is a line of the server's log."""
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    console_ = c.app.console
    original = policy.removed_folder
    monkeypatch.setattr(policy, "removed_folder", lambda home: (original(home), "PermissionError")[1])
    console_.judge = policy.Judge(seconds=1, base=str(alpha["tmp"]), command=lambda folders: [
        sys.executable, "-I", "-c", SLOW], left=lambda path, said_: None)
    with caplog.at_level("ERROR", logger="raqib2.server.web"):
        got = act(c, group_page(), act="switch", rule="NET-TOOL", status="off", reason="loud")
    assert got.status_code == 400
    (ended,) = [f for f in s.findings(tenant) if f["kind"] == store.JUDGING]
    assert ended["detail"] == words.judging_ended_said(1, "alpha-admin", False) and "could NOT be removed" in (
        ended["detail"])
    assert words.LOG_JUDGING_ENDED_LEFT % 1 in caplog.text
    monkeypatch.setattr(policy, "removed_folder", original)
    told, killed = [], []
    monkeypatch.setattr(policy, "KILL_SECONDS", 0.5)
    monkeypatch.setattr(policy.subprocess.Popen, "kill", lambda self: killed.append(self))   # a kill not seen
    judge = policy.Judge(seconds=1, base=str(alpha["tmp"]), command=lambda folders: [sys.executable, "-I", "-c", SLOW],
                         unended=told.append)
    try:
        with pytest.raises(policy.Ended):
            judge(policy.switched(policy.empty(), "NET-TOOL", "off"))
    finally:
        monkeypatch.undo()
        for process in killed:
            process.kill()
            process.wait(30)
    assert told == [1]


def test_an_answer_lacking_what_it_must_hold_is_a_fault_and_the_child_s_output_is_read_inside_a_bound(tmp_path):
    """C-13 (G-3)."""
    base = tmp_path / "judging"
    base.mkdir()
    lacking = policy.Judge(base=str(base), command=lambda folders: [
        sys.executable, "-I", "-c", "import json, sys; sys.stdin.read(); print(json.dumps({'answer': 'judged'}))"])
    with pytest.raises(policy.Refused) as told:
        lacking(policy.empty())
    assert told.value.lines == [words.POLICY_ANSWER_LACKING]
    flood = policy.Judge(base=str(base), command=lambda folders: [
        sys.executable, "-I", "-c", "import sys; sys.stdin.read(); w = sys.stdout.write\n"
        "for _ in range(160): w('x' * 65536)\n"])   # ten mebibytes, past its bound: read and dropped
    with pytest.raises(policy.Refused) as told:
        flood(policy.empty())
    assert told.value.lines == [words.policy_no_answer(0)] and os.listdir(str(base)) == []


def test_what_an_endpoint_said_of_its_policy_is_written_again_only_where_it_changed(url, tmp_path, clock,
                                                                                   monkeypatch):
    """C-13 (G-7): a beat that says what the last said moves its moment alone."""
    s, tenant, application, c = console_of(url)
    try:
        s.endpoint_heard(tenant, "ep1.example", fx.ENGINE_VERSION, "none", [], web.now())
        said_ = {"off": [{"rule": "NET-TOOL", "why": "off by the policy p1-0123456789ab", "cut": False}], "more": 0,
                 "refused": None}
        written, real = [], store.update

        class Seen:   # the store's own update of the said row, its columns seen
            def __init__(self, made):
                self.made = made

            def where(self, *given):
                return Seen(self.made.where(*given))

            def values(self, **given):
                written.append(sorted(given))
                return self.made.values(**given)
        monkeypatch.setattr(store, "update", lambda table: Seen(real(table)) if table is store.POLICY_SAID else
                            real(table))
        for n in range(3):
            clock.t += 60
            s.endpoint_heard(tenant, "ep1.example", fx.ENGINE_VERSION, "p1-0123456789ab", [], web.now(),
                             said=said_)
        held = s.policy_states(tenant, ["ep1.example"])["ep1.example"]["said"]
        assert held["at"] == web.now() and held["off"] == said_["off"]
        assert written == [["at"], ["at"]]   # the first beat writes it whole; the two after, the moment alone
        clock.t += 60
        s.endpoint_heard(tenant, "ep1.example", fx.ENGINE_VERSION, "p1-0123456789ab", [], web.now(),
                         said=dict(said_, off=[]))
        assert s.policy_states(tenant, ["ep1.example"])["ep1.example"]["said"]["off"] == []   # changed: written
        assert len(written[-1]) > 1
    finally:
        s.close()
