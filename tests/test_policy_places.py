"""ADR-0014 Amendment E (P4.3): a policy's protected places - the document's places on both sides (E-1), the beat's
saying of them and what the server keeps of it (E-4) - on every system the gate runs on, and on every database
given. The engine is this tree's, called and not changed. The supervisor's taking of the places (E-3) is in
tests/test_service.py (Linux alone, ADR-0005 A-9); the engine's line and its record (E-2) in engine/tests/."""

import json
import os

import pytest
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib import protected
from raqib2 import agent, policy, service
from raqib2.server import api, policy as console_policy, store, web
from test_ingest import SERVER, clock, console_of, enrolled, make_token, url  # noqa: F401

LINUX = {"label": "contracts", "system": "linux", "path": "/srv/contracts"}
WINDOWS = {"label": "contracts", "system": "windows", "path": "C:\\Data\\Contracts", "names_leave": True}
NAMED = {"added": [], "agent": {}, "format": 1, "overlay": {}, "places": [LINUX, WINDOWS]}


# --- E-1: the document's places, the same form on both sides, judged by the engine's own judging -------------------

def test_e1_the_bounds_and_names_are_the_engine_s_own():
    assert policy.PLACES_MOST == console_policy.PLACES_MOST == store.PLACES_SAID_MOST == protected.PLACES_MAX
    assert policy.SAID_PLACES_MOST == protected.PLACES_MAX
    from raqib import host
    assert host.host_dir("/a-home") == os.path.join("/a-home", policy.RAQIB_DIR, policy.HOST_NAME)   # the watch's
    assert policy.PLACES_NAME == protected.PLACES_NAME == host.PROTECTED_PLACES_NAME
    assert policy.PLACES_VERSION == protected.PLACES_VERSION
    assert policy.PLACES_FILE_MOST == protected.PLACES_FILE_MAX
    assert store.PLACE_LABEL_MOST >= 4 * protected.LABEL_MAX and store.PLACES_SAID_MOST == protected.PLACES_MAX
    assert policy.PLACE_STATES == store.PLACE_STATES == (protected.WATCHED, protected.NOT_PROTECTED)
    assert policy.SYSTEMS == console_policy.SYSTEMS and console_policy.ENGINE_SYSTEM["windows"] == protected.WINDOWS
    assert policy.places_form([]) == [] and policy.own_system("linux") == "linux"
    assert policy.own_system("win32") == "windows" and policy.own_system("darwin") is None


def test_e1_a_document_that_names_no_place_keeps_its_bytes_and_its_word():
    for doc in (console_policy.empty(), dict(console_policy.empty(), places=[])):
        text = console_policy.canonical(console_policy.form(doc))
        assert text == '{"added":[],"agent":{},"format":1,"overlay":{}}' == policy.EMPTY
        assert policy.canonical(policy.form(doc)) == text
    stored = '{"added":[],"agent":{"beat":90},"format":1,"overlay":{"NET-TOOL":{"status":"off"}}}'   # one kept before
    assert console_policy.canonical(console_policy.read(stored)) == stored
    assert store.policy_word(2, stored) == policy.word_of(2, stored)


def test_e1_the_places_are_in_the_bytes_and_the_word_a_change_of_a_place_is_a_new_policy():
    formed = console_policy.form(NAMED)
    assert formed["places"] == [dict(LINUX, names_leave=False), WINDOWS]   # names_leave always said: false not said
    assert policy.form(NAMED) == formed
    text = console_policy.canonical(formed)
    assert '"names_leave":false,"path":"/srv/contracts","system":"linux"' in text
    words = {store.policy_word(1, text)}
    for change in ({"names_leave": True}, {"path": "/srv/other"}, {"label": "other"}):
        other = dict(NAMED, places=[dict(LINUX, **change), WINDOWS])
        words.add(store.policy_word(1, console_policy.canonical(console_policy.form(other))))
    assert len(words) == 4
    said = console_policy.changes(console_policy.empty(), formed)
    assert 'protected place "contracts" (linux) added: /srv/contracts; the names inside it stay on the machine' in said
    assert 'protected place "contracts" (windows) taken away' in console_policy.changes(
        formed, dict(formed, places=[formed["places"][0]]))


@pytest.mark.parametrize("place, said", [
    (dict(LINUX, path="~/contracts"), "a whole path of Linux"),
    (dict(LINUX, path="contracts"), "a whole path of Linux"),
    (dict(LINUX, path="/srv/../etc"), "written plainly"),
    (dict(WINDOWS, path="Data\\Contracts"), "a whole path of Windows"),
    (dict(WINDOWS, path="~\\Contracts"), "a whole path of Windows"),
    (dict(WINDOWS, path="/srv/contracts"), "a whole path of Windows"),   # Windows' rules, on any system
    (dict(WINDOWS, path="C:\\Data\\a*b"), "written plainly"),
    (dict(LINUX, label=""), "a label is text of 1 to 80 characters"),
    (dict(LINUX, label="x" * 81), "a label is text of 1 to 80 characters"),
])
def test_e1_a_place_the_engine_refuses_refuses_the_whole_document_on_the_console_and_on_the_endpoint(
        tmp_path, place, said):
    doc = dict(console_policy.empty(), places=[place])
    with pytest.raises(console_policy.Refused) as refused:
        console_policy.form(doc)
    assert said in refused.value.lines[0] and "the engine says" in refused.value.lines[0]
    assert policy.form(doc)   # its shape: of the form; whether a place is of a place's form is the engine's
    lines = policy.places_judged(policy.form(doc), protected)   # the endpoint's engine, as its judging's child calls it
    assert len(lines) == 1 and said in lines[0] and "its engine says" in lines[0]
    folder = tmp_path / "judging"
    folder.mkdir()
    (folder / policy.DOCUMENT).write_text(policy.canonical(policy.form(doc)), encoding="ascii")
    with pytest.raises(policy.Refused) as whole:
        policy.judged(str(folder))
    assert said in str(whole.value) and not (folder / policy.RAQIB_DIR).exists()   # nothing staged


def test_e1_two_places_of_one_system_by_one_label_or_one_path_are_refused_and_each_system_is_bounded():
    for twice in ([LINUX, dict(LINUX, path="/srv/other")], [LINUX, dict(LINUX, label="other")],
                  [WINDOWS, dict(WINDOWS, label="other", path="c:\\data\\CONTRACTS")]):
        with pytest.raises(console_policy.Refused, match="named twice"):
            console_policy.form(dict(console_policy.empty(), places=twice))
        assert "named twice" in policy.places_judged(policy.form(dict(console_policy.empty(), places=twice)), protected)[0]
    many = [dict(LINUX, label="p%d" % n, path="/srv/p%d" % n) for n in range(protected.PLACES_MAX)]
    assert len(console_policy.form(dict(console_policy.empty(), places=many))["places"]) == protected.PLACES_MAX
    windows = [dict(WINDOWS, label="w%d" % n, path="C:\\W%d" % n) for n in range(protected.PLACES_MAX)]
    assert len(console_policy.form(dict(console_policy.empty(), places=many + windows))["places"]) == 128
    past = many + [dict(LINUX, label="p64", path="/srv/p64")]
    with pytest.raises(console_policy.Refused, match="at most 64"):
        console_policy.form(dict(console_policy.empty(), places=past))
    assert "at most 64" in policy.places_judged(policy.form(dict(console_policy.empty(), places=past)), protected)[0]


def test_e1_e3_the_endpoint_s_judging_stages_its_own_system_s_places_and_counts_the_others(tmp_path):
    home = str(tmp_path / "agent")
    agent.home_made(home)
    agent.home_made(service.engine_home(home))
    folder = policy.folder_new(service.engine_home(home))
    agent.home_made(folder)
    with open(os.path.join(folder, policy.DOCUMENT), "w", encoding="ascii") as handle:
        handle.write(console_policy.canonical(console_policy.form(NAMED)))
    got = policy.judged(folder)
    mine = policy.own_system()
    assert (got["places"], got["other"]) == ((1, 1) if mine else (0, 2))
    staged = os.path.join(folder, policy.RAQIB_DIR, policy.HOST_NAME, policy.PLACES_NAME)
    with open(staged, "rb") as handle:
        written = json.loads(handle.read())
    want = [{"label": p["label"], "names_leave": p.get("names_leave", False), "path": p["path"]}
            for p in NAMED["places"] if p["system"] == mine]
    assert written == {"v": 1, "places": want}
    assert protected.judge_places(written, protected.WINDOWS if mine == "windows" else None)[1] is None
    if os.name != "nt":   # the agent's own and closed
        assert oct(os.stat(staged).st_mode & 0o777) == "0o600"
    assert got["digest"] == policy.digest_of(os.path.join(folder, policy.RAQIB_DIR))
    with open(staged, "ab") as handle:   # what was judged is named by its digest: a change is seen
        handle.write(b" ")
    assert got["digest"] != policy.digest_of(os.path.join(folder, policy.RAQIB_DIR))


def test_e3_a_home_before_places_keeps_its_digest_and_a_return_to_the_catalog_writes_an_empty_list(tmp_path):
    engine_home = str(tmp_path / "engine")
    agent.home_made(engine_home)   # closed, as the service makes it (on Windows its list cut)
    os.makedirs(os.path.join(engine_home, policy.RAQIB_DIR, policy.RULES_NAME))
    os.makedirs(os.path.join(engine_home, policy.RAQIB_DIR, policy.HOST_NAME))   # the watch's own folder
    target = os.path.join(engine_home, policy.RAQIB_DIR)
    before = policy.digest_of(target)   # as an agent before P4.3 held it
    with open(os.path.join(target, policy.HOST_NAME, "rounds.jsonl"), "w") as handle:
        handle.write("the watch's own record\n")
    assert policy.digest_of(target) == before   # the watch's own files are not what was placed
    left, linked = policy.catalog_home(engine_home)
    assert left is None and linked is None
    path = os.path.join(target, policy.HOST_NAME, policy.PLACES_NAME)
    with open(path, "rb") as handle:
        assert json.loads(handle.read()) == {"v": 1, "places": []}
    assert policy.digest_of(target) != before
    policy.judged_tree(target)
    places, why, _ident = protected.read_places(path) if os.name != "nt" else ([], None, None)
    assert (places, why) == ([], None)   # the engine's own reading takes it: no place


# --- E-4: what a beat says of each place ---------------------------------------------------------------------------

def engine_state(places, file=None):
    return {"mode": "host", "host": {"protected": {"file": file, "places": places}}}


def test_e4_each_place_is_said_by_its_label_from_the_engine_s_own_state_and_silence_is_not_watched():
    mine = [{"label": "contracts"}, {"label": "keys"}, {"label": "new"}]
    state = engine_state([{"label": "contracts", "state": "watched", "why": None},
                          {"label": "keys", "state": "not protected", "why": "not there (ENOENT) " + "x" * 400},
                          {"label": "not the policy's", "state": "watched", "why": None}])
    said, more = policy.places_said(state, mine)
    assert more == 0 and [(p["label"], p["state"]) for p in said] == [
        ("contracts", "watched"), ("keys", "not protected"), ("new", "not protected")]
    assert said[0]["why"] is None and said[1]["why"].startswith("not there (ENOENT)")
    assert len(said[1]["why"]) == policy.SAID_WHY_MOST and said[1]["why"].endswith("...")   # cut, and marked
    assert said[2]["why"] == "the engine's watch says nothing of it (yet)"
    said, _ = policy.places_said(engine_state([], file="its folder is not the watch's user's own"), mine)
    assert all(p["state"] == "not protected" and "its places file is not used" in p["why"] for p in said)
    for broken in (None, {}, {"host": {}}, {"host": {"protected": {"places": "all"}}}):
        said, _ = policy.places_said(broken, mine[:1])
        assert said[0]["state"] == "not protected" and "says nothing of the protected places" in said[0]["why"]
    said, _ = policy.places_said(None, mine[:1], unread="the engine's watch is not running")
    assert said == [{"label": "contracts", "state": "not protected",
                     "why": "the engine's watch says nothing of it: the engine's watch is not running"}]
    many = [{"label": "p%d" % n} for n in range(70)]
    said, more = policy.places_said(engine_state([]), many)
    assert len(said) == policy.SAID_PLACES_MOST and more == 6
    assert policy.places_of(NAMED, "linux") == ([LINUX], 1) and policy.places_of(NAMED, "another") == ([], 2)
    assert policy.places_of(None) == ([], 0)


def test_e4_the_places_never_cost_the_beat_cut_after_the_rules_off_and_said():
    place = {"label": "p", "state": "not protected", "why": "w" * 200}
    body = {"beat": 60, "blind": ["seen %d" % n for n in range(agent.LIST_MOST)], "gaps": [], "takes": True,
            "off": [{"rule": "R-%d" % n, "why": "o" * 200} for n in range(128)], "places": [place] * 64,
            "places_other": 2, "identity": {"host": "h" * 85000}, "refused": {"policy": "p1-0", "why": "y" * 900}}
    fitted = agent.fitted(dict(body), "0" * 64)
    assert agent.size_of(fitted) <= agent.BEAT_BODY_MOST and fitted["places_other"] == 2
    assert "off" not in fitted   # the rules off first, from the last
    assert len(fitted["refused"]["why"]) == 200   # then the refusal's reason
    assert 0 < len(fitted["places"]) < 64 and fitted["places_more"] == 64 - len(fitted["places"])
    assert len(fitted["blind"]) == agent.LIST_MOST and fitted["blind"][-2] == agent.POLICY_CUT % 128
    assert fitted["blind"][-1] == agent.PLACES_CUT % (64 - len(fitted["places"]))
    assert "identity" in fitted   # the identity is kept where the places' cut sufficed
    small = dict(body, off=[], places=[place], identity={"host": "h"})
    assert agent.fitted(dict(small), "0" * 64) == small   # within the bound: as it is
    huge = dict(body, places=[dict(place, label="q" * 5000)] * 30, off=[])
    cut = agent.fitted(huge, "0" * 64)
    assert agent.size_of(cut) <= agent.BEAT_BODY_MOST and ("places" not in cut or cut["places"])
    if "places" not in cut:   # a list emptied by its bound is not "no place": not said
        assert "places_more" not in cut


# --- E-4: what the server keeps, per endpoint; a 0.19.0 agent and a 0.19.0 console ---------------------------------

def beat(client, credential, **given):
    body = dict({"beat": 60, "engine": fx.ENGINE_VERSION, "policy": "none", "blind": [], "waiting": 0, "more": False,
                 "gaps": []}, **given)
    got = client.post("/api/v1/beat", json=body, headers={"authorization": "Bearer " + credential})
    return got.status_code, got.json()


def places_of(s, tenant, name):
    return s.policy_states(tenant, [name])[name]["places"]


def test_e4_the_server_keeps_what_each_endpoint_said_of_its_places_bounded_never_the_cost_of_its_beat(
        url, tmp_path, clock):
    s, tenant, application, c = console_of(url)
    try:
        wire = TestClient(application, base_url=SERVER, client=("192.0.2.10", 50000))
        _got, token = make_token(c)
        one, _events = enrolled(tmp_path, application, token, name="places.example")
        credential = one.credential()
        assert places_of(s, tenant, "places.example") is None   # never said: no row
        said = [{"label": "contracts", "state": "watched", "why": None},
                {"label": "keys", "state": "not protected", "why": "k" * 300}]
        assert beat(wire, credential, takes=True, places=said, places_other=1)[0] == 200
        got = places_of(s, tenant, "places.example")
        assert got["places"] == [{"label": "contracts", "state": "watched", "why": None, "cut": False},
                                 {"label": "keys", "state": "not protected", "why": "k" * store.SAID_WHY_MOST,
                                  "cut": True}]
        assert (got["more"], got["other"], got["at"]) == (0, 1, web.now())
        first = got["at"]
        clock.t += 60
        assert beat(wire, credential, takes=True, places=said, places_other=1)[0] == 200
        again = places_of(s, tenant, "places.example")
        assert again["at"] != first and dict(again, at=None) == dict(got, at=None)   # the moment alone moves
        odd = [{"label": "x" * (store.PLACE_LABEL_MOST + 1), "state": "watched"}, {"label": "a", "state": "asleep"},
               {"label": 7, "state": "watched"}, "no place", {"label": "b", "state": "not protected"}]
        many = [{"label": "p%d" % n, "state": "watched", "why": None} for n in range(store.PLACES_SAID_MOST + 3)]
        gap = [{"kind": "dropped", "detail": "a gap said beside it"}]
        status, answered = beat(wire, credential, takes=True, places=odd + many, places_more=2, places_other="x",
                                gaps=gap)
        assert status == 200 and answered["gaps"] == 1   # the beat whole: its gap taken
        got = places_of(s, tenant, "places.example")
        assert got["places"][0] == {"label": "b", "state": "not protected", "why": "the endpoint said no reason",
                                    "cut": False}
        assert len(got["places"]) == store.PLACES_SAID_MOST and got["more"] == 2 + 4 + 4 and got["other"] == 0
        for not_a_list in ({"places": "all"}, {"places": {"a": 1}}, {}):
            assert beat(wire, credential, takes=True, **not_a_list)[0] == 200
            assert places_of(s, tenant, "places.example")["places"] is None   # not said, never "no place"
        assert beat(wire, credential, takes=True, places=[], places_other=0)[0] == 200
        assert places_of(s, tenant, "places.example")["places"] == []   # said: no place
        assert beat(wire, credential, places=said)[0] == 200   # one that takes no policy says no place it watches
        assert places_of(s, tenant, "places.example")["places"] is None
    finally:
        s.close()


def test_e4_another_organisation_s_endpoint_says_its_places_to_itself_alone(url, tmp_path, clock):
    s, tenant, application, c = console_of(url)
    try:
        beta = store.new_tenant_id()
        s.tenant_add(beta, "Beta organisation", web.now())
        s.endpoint_heard(beta, "beta-endpoint.example", fx.ENGINE_VERSION, "none", [], web.now(), places={
            "places": [{"label": "beta-secret-place", "state": "watched", "why": None, "cut": False}], "more": 0,
            "other": 0})
        s.endpoint_heard(tenant, "alpha-endpoint.example", fx.ENGINE_VERSION, "none", [], web.now())
        assert s.policy_states(tenant, ["beta-endpoint.example", "alpha-endpoint.example"]) == {
            "alpha-endpoint.example": s.policy_states(tenant, ["alpha-endpoint.example"])["alpha-endpoint.example"]}
        assert "beta-secret-place" not in repr(s.policy_states(tenant, ["alpha-endpoint.example"]))
        assert "beta-secret-place" not in repr([s.copy_rows(tenant, t) for t in store.ORDER])
        assert s.policy_states(beta, ["beta-endpoint.example"])["beta-endpoint.example"]["places"]["places"][0][
            "label"] == "beta-secret-place"
        for wrong in ({"places": [], "more": 0}, {"places": [{"label": "a", "state": "x", "why": None, "cut": 0}],
                                                   "more": 0, "other": 0}, {"places": None, "more": -1, "other": 0}):
            with pytest.raises(store.StoreError):
                s.endpoint_heard(tenant, "alpha-endpoint.example", fx.ENGINE_VERSION, "none", [], web.now(),
                                 places=wrong)
    finally:
        s.close()


def test_e4_the_schema_moves_from_4_to_5_without_loss(url, tmp_path):
    with store.open_empty(url) as s:
        a = fx.fill(s, tmp_path)
        s.endpoint_heard(a["tenant"], a["endpoint"], fx.ENGINE_VERSION, "none", [], fx.at(48),
                         said={"off": [], "more": 0, "refused": None})
        before = fx.everything(s, a["tenant"])
        state = s.policy_states(a["tenant"], [a["endpoint"]])[a["endpoint"]]
    made = store._engine(url)
    with made.begin() as c:   # the store as version 4 left it: no table of version 5's, and its number
        store.PLACES_SAID.drop(c)
        c.execute(store.update(store.SCHEMA).values(version=4, copying=None))
    made.dispose()
    assert "raqib2_places_said" not in fx.held_tables(url)
    with pytest.raises(store.StoreError, match="older than this store's"):
        store.open_source(url)
    with store.open(url) as s:
        assert s.version == store.VERSION == 5 and "raqib2_places_said" in fx.held_tables(url)
        assert fx.everything(s, a["tenant"]) == before   # nothing held changed or lost
        assert s.policy_states(a["tenant"], [a["endpoint"]])[a["endpoint"]] == state and state["places"] is None


# A beat of an agent of 0.19.0 (the service's, taking policies), kept as its bytes (made-up values of its form, as its
# send_beat wrote them), and the answer it was given - held whatever the tree's agent becomes: it says nothing of
# places, and is shown as not having said
BEAT_0_19_0 = (b'{"beat":60,"engine":"0.19.0+r2.3","policy":"none","blind":[],"waiting":0,"more":false,"gaps":[],'
               b'"takes":true,"off":[],"identity":{"host":"alpha-laptop.example","system":"linux","version":"6.1.0",'
               b'"interfaces":[],"not read":[]},"local":"192.0.2.21"}')
ANSWER_0_19_0 = b'{"beat":60,"gaps":0,"identity":"kept","policy":"none","word":"heard"}'
# A beat of this agent (P4.3), as its bytes: what a console of 0.19.0 reads of it is what that console read before -
# the fields it adds (places, places_more, places_other) are ones that console does not read
BEAT_P43 = (b'{"beat":60,"engine":"0.19.0+r2.4","policy":"none","blind":[],"waiting":0,"more":false,"gaps":[],'
            b'"takes":true,"off":[],"places":[{"label":"contracts","state":"watched","why":null},{"label":"keys",'
            b'"state":"not protected","why":"not there (ENOENT)"}],"places_other":1,"places_more":0,"identity":{'
            b'"host":"alpha-laptop.example","system":"linux","version":"6.1.0","interfaces":[],"not read":[]},'
            b'"local":"192.0.2.21"}')
BEAT_READ_0_19_0 = {"beat", "engine", "policy", "waiting", "more", "file", "blind", "gaps", "identity",
                    "identity_digest", "local", "takes", "off", "refused"}


def test_e4_an_agent_of_0_19_0_is_answered_as_before_and_shown_as_not_having_said_its_places(url, tmp_path, clock):
    s, tenant, application, c = console_of(url)
    try:
        _got, token = make_token(c)
        one, _events = enrolled(tmp_path, application, token)
        wire = TestClient(application, base_url=SERVER, client=("192.0.2.21", 50000))
        headers = {"authorization": "Bearer " + one.credential(), "content-type": "application/json"}
        for _ in range(2):
            got = wire.post("/api/v1/beat", content=BEAT_0_19_0, headers=headers)
            assert (got.status_code, got.content) == (200, ANSWER_0_19_0)
        state = s.policy_states(tenant, ["alpha-laptop.example"])["alpha-laptop.example"]
        assert state["places"] is None and state["said"]["takes"] is True
        got = wire.post("/api/v1/beat", content=BEAT_P43, headers=headers)   # this agent's: taken, its places kept
        assert (got.status_code, got.content) == (200, ANSWER_0_19_0)
        kept = s.policy_states(tenant, ["alpha-laptop.example"])["alpha-laptop.example"]["places"]
        assert [p["label"] for p in kept["places"]] == ["contracts", "keys"] and kept["other"] == 1
        given = json.loads(BEAT_P43)
        assert set(given) - BEAT_READ_0_19_0 == {"places", "places_more", "places_other"}
        read = {k: v for k, v in given.items() if k in BEAT_READ_0_19_0}   # what a console of 0.19.0 reads of it
        got = wire.post("/api/v1/beat", content=json.dumps(read, separators=(",", ":")).encode("ascii"),
                        headers=headers)
        assert (got.status_code, got.content) == (200, ANSWER_0_19_0)
        assert s.policy_states(tenant, ["alpha-laptop.example"])["alpha-laptop.example"]["places"]["places"] is None
    finally:
        s.close()


def test_e4_the_beat_s_reading_of_places_takes_what_it_knows_and_refuses_nothing():
    assert api.places_of({}) is None and api.places_of({"places": "x"}) is None
    got = api.places_of({"places": [{"label": "a", "state": "watched", "why": "ignored"}], "places_more": True,
                         "places_other": -1})
    assert got == {"places": [{"label": "a", "state": "watched", "why": None, "cut": False}], "more": 0, "other": 0}
