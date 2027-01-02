"""ADR-0029 Amendment AR (P16.4): rules not the policy's, a state of its own. An endpoint says it in the agent's own
words or in those of an agent of 0.20.0, holding its group's word or another, its group kept or not: one reading of
it in the list's row, on its own page, in the Overview's count, in its group's line and in the reading API, all from
one store; those truly behind, refused, lost or taking none beside them, as before (AR-1, AR-2, AR-4, AR-6). The
store's filter and store.not_the_policys held to each other, letter by letter, and "behind" to what is left (AR-3);
the filtered list's pages and its count. On SQLite and on each database that RAQIB2_TEST_DATABASES names. How a page
looks is judged by no test."""

import html
import re

import pytest

import server_fixtures as fx
from raqib2 import service
from raqib2.server import api, store, web, words
from test_console_frame import between
from test_endpoint_page import WHO, alpha, glance, heard, opened, section, standing, url  # noqa: F401
from test_endpoints_list import DOCUMENT, filters_of, head_of, link, rows_of
from test_groups_page import groups
from test_overview import said
from test_reading import api_client, asked, made_token
from test_server_web import clock, escaped, fast_digests  # noqa: F401

LAB, GONE = "ab" * 16, "cd" * 16
OWN = service.NOT_POLICY % "a made-up reason"
OLDER = service.FOLDER_ANOTHER % "a made-up reason"   # an agent of 0.20.0: in its refusal's place, no field of its own
LETTER = OWN.replace("the rules", "the Rules", 1)   # the case of one letter alone
CHANGED = store.CATALOG_SAID + "its home" + store.ANOTHER_SAID + "a made-up reason)"   # ADR-0013: another saying
ROW, FILTER = words.PLAIN["not_policy"], "/fleet?show=not_policy"
SAYS = {   # the endpoint: (its group, the word it holds, the word it names, the fields of its beat that say it)
    "a-holds": ("all", "new", "new", {"not_policy": OWN}),
    "b-another": ("all", "old", "old", {"not_policy": OWN}),
    "c-names": ("all", "old", "new", {"not_policy": OWN}),   # its group's word named: read as a refusal before
    "d-older": ("all", "new", "new", {"refused": OLDER}),
    "e-older-another": ("all", "old", "old", {"refused": OLDER}),
    "f-whole-beat": ("all", "old", "old", {"refused": OLDER, "not_policy": OWN}),   # as this agent's beat holds it
    "g-lab": ("lab", "labs", "labs", {"not_policy": OWN}),
    "h-gone": ("gone", "new", "new", {"not_policy": OWN}),
    "i-gone-older": ("gone", "old", "old", {"refused": OLDER})}
OTHERS = {   # and, last, the state each reads
    "m-held": ("all", "new", None, {}, "held"),
    "n-behind": ("all", "old", None, {}, "behind"),
    "o-refused": ("all", "old", "new", {"refused": "its engine says no"}, "refused"),
    "p-none": ("all", None, None, {}, "none"),
    "q-lost": ("gone", "new", None, {}, "lost"),
    "r-letter": ("all", "old", "old", {"refused": LETTER}, "behind"),
    "s-letter": ("all", "old", "new", {"refused": LETTER}, "refused"),
    "t-changed": ("all", "new", "old", {"refused": CHANGED}, "held"),
    "u-once": ("all", "old", "old", {"not_policy": OWN}, "none")}   # it said so, and says nothing of policies now


def stocked(alpha):  # noqa: F811
    """One store that holds each of them: {a word's name here: the word}; the group "gone" taken from it."""
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    given = {"old": s.policy_add(tenant, store.ALL, 1, DOCUMENT, at(), WHO)["word"],
             "new": s.policy_add(tenant, store.ALL, 2, DOCUMENT, at(), WHO)["word"]}
    s.group_add(tenant, LAB, "lab", at(), WHO)
    s.group_add(tenant, GONE, "gone", at(), WHO)
    given["labs"] = [s.policy_add(tenant, LAB, n, DOCUMENT, at(), WHO)["word"] for n in (1, 2, 3)][-1]
    assert len(set(given.values())) == 3
    for name, (group, holds, of, fields, *_state) in dict(SAYS, **OTHERS).items():
        beat = dict({"off": []}, **{field: {"policy": given[of], "why": why} for field, why in fields.items()})
        heard(alpha, name, policy_=given[holds] if holds else "none", said=api.said_of(beat) if holds else None)
        if group != "all":
            s.endpoint_move(tenant, name, {"lab": LAB, "gone": GONE}[group], at(), WHO)
    heard(alpha, "u-once")
    fx.tamper(fx.store_url(s, tenant), lambda st: st.delete(st.GROUPS).where(st.GROUPS.c.id == GONE))
    return given


def test_each_way_an_endpoint_says_it_reads_one_state_on_every_page_in_the_filter_and_in_the_reading_api(
        alpha):  # noqa: F811
    given, c = stocked(alpha), alpha["client"]
    in_force = {"all": given["new"], "lab": given["labs"], "gone": None}
    fleet = rows_of(c.get("/fleet").text)
    assert list(fleet) == sorted(list(SAYS) + list(OTHERS))
    members = {"all": rows_of(c.get("/group?id=" + store.ALL).text, "fleet members"),
               "lab": rows_of(c.get("/group?id=" + LAB).text, "fleet members")}
    exact = '<span title="%s"><span class="state state-alarm">%s</span></span>' % (
        escaped(words.STATES["not_policy"]), escaped(ROW))
    reader = api_client(alpha["app"])
    token, _id = made_token(alpha["store"], alpha["tenant"])
    read = {row["name"]: row for row in asked(reader, token, "endpoints").json()["rows"]}
    for name, (group, holds, of, _fields) in SAYS.items():
        kept, lost = in_force[group], words.PLAIN["lost"]
        for row in [fleet[name]] + ([members[group][name]] if kept else []):   # AR-2: once in sight, with the words
            assert row["cells"]["Policy"] == "%s %s: %s %s" % (
                ROW, words.ROW_HOLDS, given[holds], "%s: %s" % (words.POLICY_GROUP_WORD, kept) if kept else lost), name
            assert row["row"].count(exact) == 1 and words.NOT_POLICY_SHOWN in row["more"], name
            assert row["more"][words.NOT_POLICY_SHOWN].startswith(given[of] + " "), name   # what it said, whole
            assert row["more"]["Group"] == (group if kept else words.GROUP_NOT_KEPT), name
        text = opened(alpha, name)
        assert glance(text)["Policy"] == ROW and exact in text, name
        assert glance(text)["Group"] == (group if kept else words.GROUP_NOT_KEPT), name
        assert standing(text)[:-1 if not kept else None] == [
            (words.NOT_POLICY_SHOWN, "#policy"), (words.STANDING_PLACES, "#cannot-see")], name
        assert (standing(text)[-1] == (words.STANDING_LOST, "#policy")) == (kept is None), name
        policy_ = said(section(text, "policy"))
        for words_ in ("%s %s" % (words.POLICY_GROUP_WORD, kept or words.GROUP_NOT_KEPT),
                       "%s %s since 2026-11-28 10:00:00 +00:00" % (words.ROW_HOLDS, given[holds]), "a made-up reason"):
            assert words_ in policy_, (name, words_)
        assert words.POLICY_SINCE not in policy_, name   # since when of its word, never as if of the state
        assert (words.POLICY_LOST in policy_) == (kept is None), name   # by what is kept, and not by the state
        assert read[name]["policy"] == {"state": "rules not the policy's", "held": given[holds],   # AR-4
                                        "in_force": kept or words.READ_GROUP_NOT_KEPT}, name
        one = asked(reader, token, "endpoints", {"endpoint": name}).json()["rows"]
        assert [row["policy"]["state"] for row in one] == ["rules not the policy's"], name
    for name, (group, _holds, _of, _fields, state) in OTHERS.items():   # as before
        assert fleet[name]["cells"]["Policy"].startswith(words.PLAIN[state]), name
        assert ROW not in fleet[name]["cells"]["Policy"] and glance(opened(alpha, name))["Policy"] == (
            words.PLAIN[state]), name
        assert read[name]["policy"]["state"] == words.READ_POLICY_STATES[state], name
    # AR-3: the filter finds each of them, and "behind" none; each count opens the list it counts
    text = c.get(FILTER).text
    assert list(rows_of(text)) == sorted(SAYS)
    assert head_of(text) == ("Endpoints that say the rules in force are not the policy's, 9", "1 to 9 of 9")
    assert filters_of(text)[1] == [ROW] and dict(filters_of(text)[0])[ROW] == FILTER
    assert list(rows_of(c.get("/fleet?show=behind").text)) == ["n-behind", "r-letter"]
    policies = between(c.get("/overview").text, '<p class="policies">', "</p>")
    assert said(policies) == ("Policy: 9 say its rules in force are not the policy's, 2 up to date, 2 out of date, "
                              "2 refused it, 2 report none, 1 in a group that is missing.")
    assert re.findall(r'<a href="([^"]*)" title="([^"]*)">', policies)[0] == (
        FILTER, escaped(words.STATES["not_policy"]))
    assert set(re.findall(r'<a href="([^"]*)"', policies)[1:]) == {"/fleet"}   # N-4, for this state alone
    rows = groups(c.get("/groups").text)
    for group, id_, count, line in (
            ("all", store.ALL, 6, "6 say its rules in force are not the policy's 2 refused it 2 out of date "
                                  "2 report none 2 up to date"),
            ("lab", LAB, 1, "1 says its rules in force are not the policy's")):
        assert rows[group][0][3] == line
        to, = re.findall(r'<a href="([^"]*)"><span title="%s">' % escaped(words.STATES["not_policy"]),
                         rows[group][2])
        assert html.unescape(to) == "%s&group=%s" % (FILTER, id_)
        counted = c.get(html.unescape(to)).text
        assert list(rows_of(counted)) == [name for name, one in SAYS.items() if one[0] == group]
        assert head_of(counted)[0].endswith(" in the group %s, %d" % (group, count))


def test_the_store_s_filter_and_not_the_policys_judge_every_saying_alike_to_the_letter(url):  # noqa: F811
    """AR-3: both openings whole, cut, put off their place, and with each letter of them in the other case; a saying
    the database holds as no text; and, in one database, another organisation's endpoints of the same names, of
    other sayings (rule 11)."""
    sayings = [OWN, OLDER, CHANGED, "its engine says no"]
    for opening in (store.NOT_POLICY_SAID, store.NOT_POLICY_BEFORE):
        sayings += [opening, opening + "x", opening[:-1], " " + opening, "x" + opening, opening.upper(),
                    opening.replace(" ", "_", 1), opening.replace(" ", "%", 1), opening[1:]]
        sayings += [opening[:n] + opening[n].swapcase() + opening[n + 1:] + "a why" for n in range(len(opening))
                    if opening[n].isalpha()]
    spoken = {"e-%03d" % n: why for n, why in enumerate(sayings)}
    with fx.single(url) as s:
        both, at = [store.new_tenant_id() for _n in range(2)], fx.at(9)
        for tenant, name in zip(both, ("Alpha organisation", "Beta organisation")):
            s.tenant_add(tenant, name, fx.at(0))
            old, new = [s.policy_add(tenant, store.ALL, n, DOCUMENT, fx.at(n), WHO)["word"] for n in (1, 2)]
            for endpoint, why in spoken.items() if tenant == both[0] else [
                    ("e-000", "its engine says no"), ("e-003", OWN)]:
                s.endpoint_heard(tenant, endpoint, fx.ENGINE_VERSION, old, [], fx.at(4), beat=3600, said={
                    "off": [], "more": 0, "refused": {"policy": old, "why": why, "cut": False}})

        def found(tenant, only):
            rows = [r["name"] for r in s.endpoints(tenant, at=at, only=only, limit=store.BATCH_MOST)]
            assert s.endpoints(tenant, at=at, only=only, count=True) == len(rows), only
            return rows

        def state(tenant, names):
            return {n: web.policy_shown(got)["state"] for n, got in s.policy_states(tenant, names).items()}
        says = [name for name, why in spoken.items() if store.not_the_policys(why)]
        assert [spoken[name] for name in says] == [OWN, OLDER] + [
            opening + more for opening in (store.NOT_POLICY_SAID, store.NOT_POLICY_BEFORE) for more in ("", "x")]
        assert found(both[0], "not_policy") == says
        assert found(both[0], "behind") == [name for name in spoken if name not in says]
        states = state(both[0], list(spoken))
        assert {name for name, one in states.items() if one == "not_policy"} == set(says)
        assert set(states.values()) == {"not_policy", "behind"}
        assert found(both[1], "not_policy") == ["e-003"] and found(both[1], "behind") == ["e-000"]   # rule 11
        # as one who holds the database could leave it: no saying beside the word, and no word beside the saying
        key = store.name_key("e-000")
        for values in ({"refused": None}, {"refused": OWN, "refused_word": None}, {
                "refused": OWN, "refused_word": old, "takes": 0}):
            fx.tamper(url, lambda st: st.update(st.POLICY_SAID).where(
                st.POLICY_SAID.c.endpoint_key == key, st.POLICY_SAID.c.tenant == both[0]).values(**values))
            one = state(both[0], ["e-000"])["e-000"]
            assert one == ("behind" if "takes" not in values else "none")
            assert ("e-000" in found(both[0], "behind")) == (one == "behind"), values
            assert found(both[0], "not_policy") == says[1:], values


def test_the_filtered_list_keeps_its_filter_over_its_pages_and_says_how_many_it_holds(
        alpha, monkeypatch):  # noqa: F811
    c = alpha["client"]
    assert escaped(words.FLEET_EMPTY) in c.get(FILTER).text   # none heard: said, whatever was asked
    heard(alpha, "z-held")
    empty = c.get(FILTER).text
    assert words.FLEET_NONE_MATCH in empty and head_of(empty) == (words.FLEET_SHOWN["not_policy"][1] + ", 0", "")
    stocked(alpha)
    heard(alpha, "y-silent", beat=20, policy_="none", said=api.said_of({"not_policy": {"policy": "none", "why": OWN}}))
    alpha["clock"].t += 61
    monkeypatch.setattr(web, "PAGE", 4)
    order, text, seen = ["y-silent"] + sorted(SAYS), c.get(FILTER).text, []
    while True:
        rows = list(rows_of(text))
        assert head_of(text) == ("%s, 10" % words.FLEET_SHOWN["not_policy"][1],
                                 "%d to %d of 10" % (len(seen) + 1, len(seen) + len(rows)))
        seen += rows
        if link(text, words.NEXT) is None:
            break
        text = c.get(link(text, words.NEXT)).text
    assert seen == order   # the silent first, as on the whole list; each once
    assert list(rows_of(c.get(link(text, words.PREVIOUS)).text)) == order[4:8]
    text = c.get(FILTER + "&q=older").text
    assert list(rows_of(text)) == ["d-older", "e-older-another", "i-gone-older"]
    assert c.get(FILTER.upper().replace("/FLEET?SHOW", "/fleet?show")).status_code == 400   # its own word alone


def test_what_an_endpoint_sent_as_its_word_moves_nothing_that_stands_beside_it_in_the_row(alpha):  # noqa: F811
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    word = s.policy_add(tenant, store.ALL, 1, DOCUMENT, at(), WHO)["word"]
    turned = "p1-" + chr(0x202E) + "<b>"
    heard(alpha, "a-turned", policy_=turned, said=api.said_of({"not_policy": {"policy": turned, "why": OWN}}))
    row = rows_of(alpha["client"].get("/fleet").text)["a-turned"]
    shown = re.sub(r"<details.*?</details>", "", row["row"], flags=re.S)
    assert '<span class="mono"><bdi class="sent">p1-%s&lt;b&gt;</bdi></span>' % chr(0x202E) in shown
    assert '<span class="mono">%s</span>' % word in shown and "<b>" not in shown


def test_the_state_has_its_words_its_mark_and_the_api_s_value_beside_the_five_it_had():
    assert words.READ_POLICY_STATES == {
        "held": "held", "behind": "behind", "refused": "refused", "none": "takes none", "lost": "lost",
        "not_policy": store.NOT_POLICY}   # AR-4: the word the same API gives the server's finding of it
    assert set(words.FLEET_SHOWN) == set(store.ENDPOINTS_ONLY) == {"silent", "broken", "behind", "not_policy"}
    for table in (words.STATES, words.PLAIN, words.MEANINGS, words.MARKS):
        assert set(words.READ_POLICY_STATES) <= set(table)
    assert words.MARKS["not_policy"] == words.MARKS["alarm"] == "alarm"
    assert ("alarm", ROW, "RULES NOT THE POLICY'S", words.MEANINGS["not_policy"]) in words.GLOSSARY
