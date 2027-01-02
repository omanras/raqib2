"""ADR-0029 Amendment L (P15.4): the Endpoints list. The store's read of the endpoints in the order of who needs
someone first, its filters, its places and its count (L-3, L-4), on SQLite and on each database that
RAQIB2_TEST_DATABASES names, each true to the judgement a page shows; the six things a row shows and the rest in
its "More" (L-1, L-2); the filters' links, the head and the pages (L-3, L-4); nothing to show (L-5); the
stylesheet's own words for the page's widths (L-6: how it looks is judged by no test); and a second customer's
endpoints on no list of the first (rule 11). Amendment M (P15.4b): no endpoint's words take a page away (M-1);
the Overview's rows by the list's own two filters (M-2); a Find that cannot be used said beside its field (M-4);
a protected place not watched in the row's sight (M-5); none heard said whatever was asked (M-7)."""

import html
import logging
import re

import pytest

import server_fixtures as fx
import test_identity
from raqib2.server import api, policy, store, web, words
from test_console_frame import about, between, body, css
from test_overview import failing, said
from test_server_web import (add_account, alpha, client, clock, escaped, fast_digests, first_run,  # noqa: F401
                             made, sign_in)

DOCUMENT = policy.canonical(policy.empty())
WHO = ("an-admin", "an act")
LAB, OTHER, BARE = "ab" * 16, "cd" * 16, "ef" * 16
HEADS = ["State", "Endpoint", "Last heard", "Policy", "Record", "Cannot see"]   # L-2


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def heard(s, tenant, name, at, beat=3600, breaks=0, policy_="none", **given):
    """An endpoint heard now; breaks: lines of it that are no event, each a break of its record."""
    s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, policy_, given.pop("blind", []), at, beat=beat, **given)
    for n in range(breaks):
        s.take(tenant, name, b'{"no event of a run": %d}' % n, at)


def takes(**given):
    return dict({"off": [], "more": 0, "refused": None}, **given)


# --- L-3: the store's read ---

def fleet_of(s, tenant):
    """Nine endpoints, by name against the order they need someone in; two of the silent hold a break too."""
    for name, beat, breaks in (("a", 3600, 0), ("b", 3600, 2), ("c", 20, 0), ("d", 3600, 0), ("e", 20, 1),
                               ("f", 3600, 1), ("g", 3600, 0), ("h", 20, 1), ("i", 20, 0)):
        heard(s, tenant, name + ".example", fx.at(0), beat=beat, breaks=breaks)


def names(rows):
    return "".join(r["name"][0] for r in rows)


def test_the_silent_come_first_then_the_broken_then_the_rest_each_by_name_as_a_page_judges_them(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        fleet_of(s, tenant)
        edge = store.millis(fx.at(0)) + 60000   # three beats of 20 s
        for past, order, silent in ((0, "befh" + "acdgi", 0), (1, "cehi" + "bf" + "adg", 4)):
            at = web.written((edge + past) / 1000.0)
            assert store.millis(at) == edge + past
            for _again in range(2):   # before the server's timer wrote their silence, and after: the same
                rows = s.endpoints(tenant, at=at)
                assert names(rows) == order, past
                assert [r["first"] for r in rows] == ["silent"] * silent + ["broken"] * (4 - silent // 2) + [
                    "rest"] * (5 - silent // 2)
                assert s.alarms(tenant, at) == {"endpoints": 9, "silent": silent, "broken": 4}
                for r in rows:   # as state_of judges it, on every page that shows one
                    assert (r["first"] == "silent") == (
                        web.state_of(r["heard"], r["quiet"], store.millis(at) / 1000.0) == "silent"), r["name"]
                s.silences(tenant, at)
        assert names(s.endpoints(tenant)) == "abcdefghi" and "first" not in s.endpoints(tenant)[0]   # as before


def test_each_filter_gives_what_it_says_of_all_there_are_and_its_count(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        fleet_of(s, tenant)
        s.group_add(tenant, LAB, "lab", fx.at(0), WHO)
        s.group_add(tenant, OTHER, "other", fx.at(0), WHO)
        for name in ("b", "c", "g"):
            s.endpoint_move(tenant, name + ".example", LAB, fx.at(0), WHO)
        at = fx.at(1, 1)
        for given, order in (({}, "cehibfadg"), ({"only": "silent"}, "cehi"), ({"only": "broken"}, "ehbf"),
                             ({"group": LAB}, "cbg"), ({"group": store.ALL}, "ehifad"), ({"group": OTHER}, ""),
                             ({"group": LAB, "only": "silent"}, "c"), ({"search": "G.EX"}, "g"),
                             ({"group": LAB, "only": "broken", "search": "example"}, "b"),
                             ({"only": "silent", "search": "a.example"}, ""), ({"only": "behind"}, "")):
            assert names(s.endpoints(tenant, at=at, **given)) == order, given
            assert s.endpoints(tenant, at=at, count=True, limit=1, **given) == len(order), given
        assert s.endpoints(tenant, count=True) == 9 and names(s.endpoints(tenant, group=LAB)) == "bcg"
        assert s.endpoints(store.new_tenant_id(), at=at, only="behind") == []
        assert s.endpoints(store.new_tenant_id(), at=at, only="behind", count=True) == 0


def test_a_place_in_the_order_gives_the_rows_past_it_or_ahead_of_it_and_none_is_passed_over(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        fleet_of(s, tenant)
        at = fx.at(1, 1)
        for given in ({}, {"only": "broken"}, {"search": "example"}):
            whole = s.endpoints(tenant, at=at, **given)
            places = [(r["first"], r["name"]) for r in whole]
            for size in (1, 2, 4, 20):
                walked, after = [], None
                while True:
                    page = s.endpoints(tenant, at=at, after=after, limit=size, **given)
                    if not page:
                        break
                    walked += page
                    after = (page[-1]["first"], page[-1]["name"])
                assert walked == whole, (given, size)
            for n, place in enumerate(places):
                assert s.endpoints(tenant, at=at, before=place, **given) == whole[:n]
                assert s.endpoints(tenant, at=at, before=place, limit=2, **given) == whole[max(0, n - 2):n]
                assert s.endpoints(tenant, at=at, before=place, count=True, **given) == n
                assert s.endpoints(tenant, at=at, after=place, count=True, **given) == len(whole) - n - 1
        s.endpoint_heard(tenant, "c.example", fx.ENGINE_VERSION, "none", [], at)   # heard since the page before
        assert names(s.endpoints(tenant, at=at, after=("silent", "c.example"))) == "ehibfacdg"   # none missed


def test_the_filter_of_a_policy_out_of_date_is_the_state_the_page_shows_in_each_group(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        s.group_add(tenant, LAB, "lab", fx.at(0), WHO)
        s.group_add(tenant, OTHER, "other", fx.at(0), WHO)
        for name in ("never-said", "takes-none", "took-once"):
            heard(s, tenant, name, fx.at(0), said=takes() if name != "never-said" else None)
        old = s.policy_add(tenant, store.ALL, 1, DOCUMENT, fx.at(1), WHO)["word"]
        now_ = s.policy_add(tenant, store.ALL, 2, DOCUMENT, fx.at(2), WHO)["word"]
        labs = s.policy_add(tenant, LAB, 1, DOCUMENT, fx.at(3), WHO)["word"]

        def refused(word, why="a made-up reason"):
            return takes(refused={"policy": word, "why": why, "cut": False})
        for name, word, spoken, group in (
                ("holds", now_, takes(), None), ("old", old, takes(), None),
                ("refuses", old, refused(now_), None), ("refused-another", old, refused(labs), None),
                ("holds-and-refused-old", now_, refused(old), None), ("lab-holds", labs, takes(), LAB),
                ("lab-old", now_, takes(), LAB), ("lab-silent", old, None, LAB),
                ("other-none", "none", takes(), OTHER), ("other-old", labs, takes(), OTHER),
                ("lost", old, takes(), OTHER)):
            heard(s, tenant, name, fx.at(4), policy_=word, said=spoken)
            if group is not None:
                s.endpoint_move(tenant, name, group, fx.at(5), WHO)
        heard(s, tenant, "took-once", fx.at(4))   # it says nothing of policies any more
        s.group_add(tenant, "ef" * 16, "gone", fx.at(5), WHO)
        s.endpoint_move(tenant, "lost", "ef" * 16, fx.at(6), WHO)
        fx.tamper(fx.store_url(s, tenant), lambda st: st.delete(st.GROUPS).where(st.GROUPS.c.id == "ef" * 16))
        at = fx.at(9)
        every = [r["name"] for r in s.endpoints(tenant, at=at)]
        state = {name: web.policy_shown(got)["state"] for name, got in s.policy_states(tenant, every).items()}
        assert set(state.values()) == {"held", "behind", "refused", "none", "lost"} and len(every) == 14
        behind = [name for name in every if state[name] == "behind"]
        assert behind == ["lab-old", "old", "other-old", "refused-another", "takes-none"]
        assert [r["name"] for r in s.endpoints(tenant, at=at, only="behind")] == behind
        assert s.endpoints(tenant, at=at, only="behind", count=True) == 5
        assert [r["name"] for r in s.endpoints(tenant, at=at, only="behind", group=OTHER)] == ["other-old"]


def test_the_read_refuses_a_filter_and_a_place_that_are_not_of_its_own_words(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        at = fx.at(1)
        for given in ({"at": at, "only": "SILENT"}, {"at": at, "only": "rest"}, {"at": at, "group": "lab"},
                      {"only": "silent"}, {"before": ("rest", "a")}, {"at": at, "after": "a"},
                      {"at": at, "after": ("held", "a")}, {"at": at, "before": ("rest", "")},
                      {"at": "now"}, {"after": ("rest", "a")}):
            with pytest.raises(store.StoreError):
                s.endpoints(tenant, **given)


# --- the page's own parts ---

def rows_of(text, table="fleet"):
    """The rows of the list, by name: cells {head: its words in sight}, more {label: its words}, and row, its
    markup; table: its class - "fleet members", the same list on a group's page (ADR-0029 U-5)."""
    table = between(text, '<table class="%s"' % table, "</table>")
    assert [html.unescape(h) for h in re.findall(r"<th [^>]*>([^<]*)</th>", table)] == HEADS
    rows = {}
    for row in re.findall(r"<tr class=\"row-[a-z]+\">.*?</tr>", table, re.S):
        assert row.count("<details") == 1
        shown, more = re.sub(r"<details.*?</details>", "", row, flags=re.S), between(row, "<dl>", "</dl>")
        cells = re.findall(r'<td data-label="([^"]*)">(.*?)</td>', shown, re.S)
        assert [head for head, _cell in cells] == HEADS   # six things, each with its label, and no more
        name = html.unescape(re.search(r'<a href="/endpoint\?name=[^"]*">([^<]*)</a>', shown).group(1))
        rows[name] = {"cells": {head: said(cell) for head, cell in cells}, "row": row, "more": {
            said(dt): said(dd) for dt, dd in re.findall(r"<dt[^>]*>(.*?)</dt><dd[^>]*>(.*?)</dd>", more, re.S)}}
    return rows


def head_of(text):
    """What the list's head says: (its heading, the words beneath it)."""
    part = between(text, '<div class="list-head">', "</div>")
    shown = re.findall(r'<p class="shown">(.*?)</p>', part, re.S)
    return html.unescape(between(part, '<h2 id="list">', "</h2>")), said(
        re.sub(r"<a .*?</a>", "", "".join(shown)))


def filters_of(text):
    """The filters: [(the link's words, its address)], and those marked."""
    nav = between(text, '<nav aria-label="%s">' % words.FLEET_FILTERS, "</nav>")
    links = re.findall(r'<a href="([^"]*)"([^>]*)>([^<]*)</a>', nav)
    assert all(('class="here"' in rest) == ('aria-current="true"' in rest) for _to, rest, _said in links)
    return [(html.unescape(said_), html.unescape(to)) for to, _rest, said_ in links], [
        html.unescape(said_) for _to, rest, said_ in links if "here" in rest]


def link(text, words_):
    """The address the head's link of those words leads to, or None; the same at the list's foot."""
    found = [html.unescape(to) for to in re.findall(r'<a href="([^"]*)">%s</a>' % words_, body(text))]
    assert len(found) in (0, 2) and len(set(found)) <= 1
    return found[0] if found else None


# --- L-1, L-2: a row ---

def test_a_row_shows_six_things_and_the_rest_in_its_more_each_value_the_page_showed_before(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    old = s.policy_add(tenant, store.ALL, 1, DOCUMENT, at(), WHO)["word"]
    word = s.policy_add(tenant, store.ALL, 2, DOCUMENT, at(), WHO)["word"]
    heard(s, tenant, "a-server.example", at(), beat=300, breaks=2, policy_=old, said=takes(),
          blind=["one thing", "another"], identity=test_identity.said(), local="192.0.2.7", origin="192.0.2.9")
    heard(s, tenant, "b-quiet.example", at(), beat=20)
    heard(s, tenant, "c-refused.example", at(), policy_=old, said=takes(
        refused={"policy": word, "why": "a <made-up> reason", "cut": False}))
    first = at()
    at.t += 185
    text = alpha["client"].get("/fleet").text
    rows = rows_of(text)
    assert list(rows) == ["b-quiet.example", "a-server.example", "c-refused.example"]   # L-3
    shown = "2026-11-28 10:00:00 +00:00"
    assert rows["a-server.example"]["cells"] == {
        "State": "Reporting", "Endpoint": "a-server.example", "Last heard": "3 min ago " + shown,
        "Policy": "Out of date", "Record": "Record broken 2 breaks",
        "Cannot see": "2 named Protected places not said"}   # V-7: it never said them
    assert rows["b-quiet.example"]["cells"] == {
        "State": "Silent", "Endpoint": "b-quiet.example", "Last heard": "3 min ago " + shown,
        "Policy": "No policy", "Record": "Record intact",
        "Cannot see": "nothing named Protected places not said"}
    assert rows["c-refused.example"]["cells"]["Policy"] == "Policy refused"
    more = rows["a-server.example"]["more"]
    assert list(more) == ["Host name", "Reaches the console from", "System", "Reports every", "Engine", "Group",
                          "Policy it holds", "Its group's policy", "Protected places"]
    assert (more["Host name"], more["Reaches the console from"], more["System"]) == (
        "alpha-host.example", "192.0.2.7", "linux")
    assert (more["Reports every"], more["Engine"], more["Group"]) == ("5 min", fx.ENGINE_VERSION, "all")
    assert more["Policy it holds"] == old and more["Its group's policy"].startswith(word + " since 2026-11-28")
    assert more["Protected places"] == "Not said"
    quiet = rows["b-quiet.example"]
    assert quiet["more"]["Last heard"] == "silent since " + shown
    assert quiet["more"]["Host name"] == words.NOT_SAID
    assert fx.told(words.silent_since, first) in quiet["row"] and "Policy it holds" not in quiet["more"]
    assert rows["c-refused.example"]["more"]["Why it refused"] == "a <made-up> reason"
    row = rows["a-server.example"]["row"]   # L-2: the exact and the older words, each as a title
    for title in (words.STATES["active"], words.STATES["behind"], words.STATES["break"], words.STATES["unsaid"],
                  words.ADDRESS, words.BEAT, words.beat(300), words.POLICY_HELD,
                  "%s: %s" % (words.SINCE, words.ago(185))):
        assert 'title="%s"' % title in row, title
    for older in (words.HEARD, words.CHAIN):
        assert '<th scope="col" title="%s">' % escaped(older) in text, older
    visible = said(re.sub(r"<summary.*?</summary>", "", body(text), flags=re.S))
    for exact in words.STATES.values():   # none in capitals in sight; the glossary and the titles hold them
        assert not re.search(r"\b%s\b" % exact, visible), exact


@pytest.mark.parametrize("seconds, short", [(0, "0 s"), (59, "59 s"), (61, "1 min"), (3599, "59 min"),
                                            (7300, "2 h"), (86400 * 4 + 5, "4 d")])
def test_a_time_ago_is_said_in_its_largest_part_alone_never_as_more_than_it_is(seconds, short):
    assert words.ago_short(seconds) == short and words.ago(seconds).startswith(short)


# --- L-3, L-4: the filters, the head and the pages ---

def test_a_silent_endpoint_past_the_first_two_hundred_by_name_is_first_on_the_default_list(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    for n in range(web.PAGE + 40):
        heard(s, tenant, "a-%03d.example" % n, at())
    heard(s, tenant, "y-broken.example", at(), breaks=1)
    heard(s, tenant, "z-silent.example", at(), beat=20)
    at.t += 61
    text = alpha["client"].get("/fleet").text
    shown = list(rows_of(text))
    assert web.PAGE == 200 == len(shown)
    assert shown[:3] == ["z-silent.example", "y-broken.example", "a-000.example"]
    assert head_of(text) == ("All endpoints, 242", "1 to 200 of 242") and link(text, words.PREVIOUS) is None
    later = alpha["client"].get(link(text, words.NEXT)).text
    assert head_of(later) == ("All endpoints, 242", "201 to 242 of 242") and link(later, words.NEXT) is None
    assert shown + list(rows_of(later)) == ["z-silent.example", "y-broken.example"] + [
        "a-%03d.example" % n for n in range(240)]   # each once
    back = alpha["client"].get(link(later, words.PREVIOUS)).text
    assert list(rows_of(back)) == shown and head_of(back) == head_of(text)


def organised(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    fleet_of_page = (("a", 3600, 0), ("b", 20, 0), ("c", 3600, 1), ("d", 20, 1), ("e", 3600, 0), ("f", 20, 0))
    s.group_add(tenant, LAB, "lab & <b>", at(), WHO)
    old = s.policy_add(tenant, store.ALL, 1, DOCUMENT, at(), WHO)["word"]
    s.policy_add(tenant, store.ALL, 2, DOCUMENT, at(), WHO)
    for name, beat, breaks in fleet_of_page:
        heard(s, tenant, name + ".example", at(), beat=beat, breaks=breaks, policy_=old,
              said=takes() if name in "ab" else None)
    for name in "bce":
        s.endpoint_move(tenant, name + ".example", LAB, at(), WHO)
    at.t += 61


def test_each_filter_is_a_link_of_its_own_marked_and_said_in_the_list_s_head(alpha):
    organised(alpha)
    c = alpha["client"]
    for query, head, order, marked in (
            ("", "All endpoints, 6", "bdfcae", ["All"]),
            ("?show=silent", "Silent endpoints, 3", "bdf", ["Silent"]),
            ("?show=broken", "Endpoints with a broken record, 2", "dc", ["Record broken"]),
            ("?show=behind", "Endpoints with a policy out of date, 2", "ba", ["Policy out of date"]),
            ("?group=" + LAB, "Endpoints in the group lab & <b>, 3", "bce", ["lab & <b>"]),
            ("?group=" + store.ALL, "Endpoints in the group all, 3", "dfa", ["all"]),
            ("?show=silent&group=" + LAB, "Silent endpoints in the group lab & <b>, 1", "b",
             ["Silent", "lab & <b>"]),
            ("?q=a.ex", "Endpoints found by a.ex, 1", "a", []),
            ("?q=.example&show=silent", "Silent endpoints found by .example, 3", "bdf", ["Silent"])):
        page = c.get("/fleet" + query)
        assert page.status_code == 200, query
        rows = rows_of(page.text)
        assert "".join(n[0] for n in rows) == order and head_of(page.text)[0] == head, query
        assert head_of(page.text)[1] == "1 to %d of %d" % (len(order), len(order)), query
        links, here = filters_of(page.text)
        assert here == marked and [w_ for w_, _to in links] == [
            "All", "Silent", "Record broken", "Policy out of date", "Rules not the policy's", "all",   # AR-3
            "lab & <b>"], query
        assert links[0][1] == "/fleet"   # one link that clears them all
        assert "<b>" not in page.text
        form = between(page.text, '<form method="get" action="/fleet" class="search">', "</form>")   # the Find
        kept = dict(re.findall(r'<input type="hidden" name="([a-z]+)" value="([^"]*)">', form))
        assert kept == {k: v for k, v in (one.split("=") for one in query[1:].split("&") if one) if k != "q"}
        assert words.SEARCH_LABEL in form and ">%s</button>" % words.FLEET_FIND in form
        assert "<script" not in page.text and " style=" not in page.text
    links = dict(filters_of(c.get("/fleet?q=example&group=" + LAB).text)[0])
    both = c.get(links["Silent"]).text   # what was chosen stays chosen
    assert list(rows_of(both)) == ["b.example"]
    assert head_of(both)[0] == "Silent endpoints in the group lab & <b> found by example, 1"


def test_the_pages_keep_the_filter_and_say_which_rows_of_how_many_are_shown_both_ways(alpha, monkeypatch):
    organised(alpha)
    monkeypatch.setattr(web, "PAGE", 2)
    c = alpha["client"]
    for query, order in (("", "bdfcae"), ("?show=silent", "bdf"), ("?q=.example&group=" + LAB, "bce")):
        text, seen, heads = c.get("/fleet" + query).text, "", []
        while True:
            seen += "".join(n[0] for n in rows_of(text))
            heads.append(head_of(text)[1])
            onwards = link(text, words.NEXT)
            if onwards is None:
                break
            text = c.get(onwards).text
        total = len(order)
        assert seen == order and heads == ["%d to %d of %d" % (n + 1, min(n + 2, total), total)
                                           for n in range(0, total, 2)], query
        for wanted in heads[-2::-1]:
            text = c.get(link(text, words.PREVIOUS)).text
            assert head_of(text)[1] == wanted, query
        assert link(text, words.PREVIOUS) is None and filters_of(text)[1] == filters_of(c.get(
            "/fleet" + query).text)[1]
    for lost in ("?after=z&among=rest", "?after=b.example", "?before=b.example&among=silent",
                 "?after=&among=rest"):
        assert head_of(c.get("/fleet" + lost).text) == ("All endpoints, 6", "1 to 2 of 6"), lost   # its start
    assert words.fleet_range(1, 200, 1240) == "1 to 200 of 1,240"   # L-4's own
    assert words.fleet_count(words.fleet_list("silent"), 3) == "Silent endpoints, 3"


def test_an_unknown_filter_is_refused_in_words_and_nothing_of_it_reaches_the_read(alpha, monkeypatch):
    organised(alpha)
    asked, real = [], store.Store.endpoints
    monkeypatch.setattr(store.Store, "endpoints", lambda self, *given, **named: asked.append(named) or real(
        self, *given, **named))
    for query in ("?show=made-up", "?show=rest", "?show=SILENT", "?group=" + OTHER, "?group=lab", "?group=%00",
                  "?after=a.example&among=made-up", "?show=silent&group=made-up", "?show=silent' or '1'='1"):
        page = alpha["client"].get("/fleet" + query)
        assert page.status_code == 400 and escaped(words.FLEET_FILTER_UNKNOWN) in body(page.text), query
        assert "made-up" not in page.text and "or &#39;1" not in page.text and OTHER not in page.text
        assert '<table class="fleet"' not in page.text and 'id="list"' not in page.text   # no list, none said
        assert filters_of(page.text)[1] == [] and escaped(words.fleet_silent(3, 6)) in page.text
    assert asked == []
    assert alpha["client"].get("/fleet?show=silent").status_code == 200
    assert {tuple(sorted(k for k, v in named.items() if v is not None)) for named in asked} == {
        ("at", "limit", "only")} and {named["only"] for named in asked} == {"silent"}


def test_a_count_not_read_is_said_never_a_number_and_the_rows_and_the_links_stand(alpha, monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    organised(alpha)
    monkeypatch.setattr(web, "PAGE", 2)
    c, real = alpha["client"], store.Store.endpoints
    whole = c.get("/fleet?show=silent").text

    def uncounted(fault):
        def read(self, *given, **named):
            if named.get("count"):
                raise fault
            return real(self, *given, **named)
        return read
    monkeypatch.setattr(store.Store, "endpoints", uncounted(store.StoreError("a detail of the store")))
    for _again in range(2):
        page = c.get("/fleet?show=silent")
        assert page.status_code == 200 and "a detail" not in page.text
        assert head_of(page.text) == ("Silent endpoints", "")   # no number, neither nought
        assert escaped(words.FLEET_COUNT_UNREAD) in between(page.text, '<div class="list-head">', "</div>")
        assert list(rows_of(page.text)) == list(rows_of(whole)) == ["b.example", "d.example"]
        assert link(page.text, words.NEXT) == link(whole, words.NEXT)
    later = c.get(link(whole, words.NEXT)).text   # where ahead of the rows is not known either
    assert head_of(later) == ("Silent endpoints", "") and list(rows_of(later)) == ["f.example"]
    lines = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert lines == [words.LOG_FLEET_COUNT_UNREAD % "StoreError"] and alpha["tenant"] not in lines[0]
    monkeypatch.setattr(store.Store, "endpoints", uncounted(store.Busy(store.BUSY_SAID)))   # as every page
    page = c.get("/fleet?show=silent")
    assert page.status_code == 503 and escaped(words.STORE_BUSY) in page.text


# --- L-5: nothing to show ---

def empty_of(text):
    table = between(text, '<table class="fleet"', "</table>")
    assert [html.unescape(h) for h in re.findall(r"<th [^>]*>([^<]*)</th>", table)] == HEADS   # its head stays
    cell = between(table, '<td colspan="6" class="none">', "</td>")
    return said(cell), [html.unescape(to) for to in re.findall(r'<a href="([^"]*)"', cell)]


def test_an_empty_list_keeps_its_head_says_why_and_gives_one_link_and_never_that_all_is_well(alpha):
    c = alpha["client"]
    text = c.get("/fleet").text
    assert empty_of(text) == ("%s %s %s" % (words.PLAIN["never"], words.FLEET_EMPTY, words.TITLES["enrolment"]),
                              ["/enrolment"])
    assert head_of(text) == ("All endpoints, 0", "")
    for query in ("?show=silent", "?q=none-such", "?show=made-up", "?group=" + OTHER,
                  "?q=" + "x" * 201):   # M-7
        page = c.get("/fleet" + query)
        heard_none = re.findall(r'<p class="notice alarm" role="alert"><span class="state state-never"[^>]*>'
                                r'([^<]*)</span> ([^<]*) <a href="([^"]*)">', body(page.text))
        assert heard_none == [(words.PLAIN["never"], words.FLEET_EMPTY, "/enrolment")], query
        assert page.status_code == (200 if query in ("?show=silent", "?q=none-such") else 400), query
    heard(alpha["store"], alpha["tenant"], "a.example", alpha["clock"]())
    for query, why in (("?show=silent", words.FLEET_NONE_MATCH), ("?show=broken", words.FLEET_NONE_MATCH),
                       ("?show=behind", words.FLEET_NONE_MATCH), ("?q=none-such", words.SEARCH_NONE),
                       ("?q=a.example&show=silent", words.FLEET_NONE_FOUND)):
        text = c.get("/fleet" + query).text
        assert empty_of(text) == ("%s %s" % (why, words.FLEET_CLEAR), ["/fleet"]), query
        assert head_of(text)[0].endswith(", 0") and link(text, words.NEXT) is None, query
    assert escaped(words.FLEET_ORDER) in about(text)


# --- L-6: the page's widths, by the stylesheet's own words; how it looks is judged by the Table ---

def test_no_row_runs_past_the_page_by_the_stylesheet_s_own_widths_and_a_narrow_row_is_a_block():
    text = css()
    rem = float(re.search(r"html \{ font-size: ([0-9.]+)px; \}", text).group(1))
    side = float(re.search(r"\.frame \{ display: grid; grid-template-columns: ([0-9.]+)rem", text).group(1))
    wide = float(re.search(r"\.main \{[^}]*padding: [0-9.]+rem ([0-9.]+)rem", text).group(1))
    narrow = float(re.search(r"  \.main \{ padding: [0-9.]+rem ([0-9.]+)rem", text).group(1))
    bound = float(re.search(r"@container \(max-width: ([0-9.]+)rem\) \{\n  \.fleet-list", text).group(1)) * rem
    assert 799 - 2 * narrow * rem <= bound < 1366 - (side + 2 * wide) * rem   # below 800 a block, 1366 a table
    assert 420 - 2 * narrow * rem <= bound
    assert "main .fleet-list table { display: table; table-layout: fixed; width: 100%;" in text   # never wider
    assert ".fleet td { overflow-wrap: anywhere; }" in text   # a long name breaks, and is never cut
    fixed = sum(float(width) * (2 if "," in one else 1) for one, width in re.findall(
        r"\n(\.fleet th:nth-child[^{]*)\{ width: ([0-9.]+)rem; \}", text)) * rem
    assert 1366 - (side + 2 * wide) * rem - fixed > 200   # what is left for the name
    assert bound - fixed > 150   # nor is the name's column pressed to nothing in the narrowest table
    block = text.split("@container (max-width: 63rem) {", 1)[1].split("\n}", 1)[0]
    assert ".fleet tr, .fleet td { display: block; }" in block and "content: attr(data-label)" in block
    part = text.split("/* the Endpoints list (ADR-0029 Amendment L)", 1)[1].split("/* the pages before", 1)[0]
    whole = ".row-more .whole { white-space: nowrap; }"   # M-8: an address on one line, and a time as one piece
    assert whole in part and "text-overflow" not in part and "nowrap" not in part.replace(whole, "")
    assert ".row-more time { display: inline-block; }" in part
    assert ".row-more .whole { white-space: normal; }" in part.split("34rem) {", 1)[1]
    over = float(re.search(r"\.row-more dl \{[^}]*width: calc\(100% \+ ([0-9.]+)rem\)", part).group(1))
    heard_ = float(re.search(r"\.fleet th:nth-child\(3\) \{ width: ([0-9.]+)rem; \}", part).group(1))
    assert over == heard_ and ".row-more dl { width: auto; }" in block   # opened: across the next column alone
    flow = part.split("@media (max-width: 1099px) {", 1)[1]   # M-8: the groups in the page's flow, not over it
    assert re.search(r"\.choose > ul \{ position: static; width: auto; max-width: none;", flow)


# --- rule 11 ---

def test_a_second_customer_s_endpoints_are_on_no_list_of_the_first(url, clock):
    s, code, application = made(url)
    try:
        a = client(application)
        assert first_run(a, code).status_code == 200
        one, two = s.tenant_named("Alpha organisation"), store.new_tenant_id()
        s.tenant_add(two, "Beta organisation", clock())
        add_account(s, two, "beta-admin", "administrator")
        b = client(application)
        for c, name in ((a, "alpha"), (b, "beta")):
            assert sign_in(c, name.capitalize() + " organisation", name + "-admin").status_code == 303
        s.group_add(two, LAB, "beta-lab", clock(), WHO)
        s.policy_add(two, store.ALL, 1, DOCUMENT, clock(), WHO)
        heard(s, one, "alpha-one.example", clock())
        for n in range(3):
            heard(s, two, "beta-%d.example" % n, clock(), beat=20, breaks=1, said=takes())
        s.endpoint_move(two, "beta-1.example", LAB, clock(), WHO)
        clock.t += 61
        for query, held in (("", 1), ("?show=silent", 0), ("?show=broken", 0), ("?show=behind", 0),
                            ("?q=beta", 0), ("?group=" + store.ALL, 1),
                            ("?after=beta-0.example&among=silent", 1),
                            ("?before=beta-2.example&among=silent", 1)):
            text = a.get("/fleet" + query).text
            assert head_of(text)[0].endswith(", %d" % held), query
            assert "beta-" not in text.replace("found by beta, 0", "").replace('value="beta"', "").replace(
                "q=beta", ""), query
        text = b.get("/fleet").text
        assert list(rows_of(text)) == ["beta-%d.example" % n for n in range(3)] and "alpha-" not in text
        assert head_of(b.get("/fleet?group=" + LAB).text)[0] == "Endpoints in the group beta-lab, 1"
        asked = a.get("/fleet?group=" + LAB)   # another customer's group is as one that does not exist
        assert asked.status_code == 400 and "beta-" not in asked.text and LAB not in asked.text
    finally:
        s.close()


# --- L-7: the Overview's rows ---

def needing(text):
    """The endpoints of the Overview's rows, in their order, and the lines beneath them: (words, address)."""
    part = between(text, 'aria-labelledby="needs"', "</section>")
    return "".join(re.findall(r'<li class="need".*?<a href="/endpoint\?name=([a-z])', part, re.S)), [
        (html.unescape(line), html.unescape(to)) for to, line in re.findall(
            r'<li><a href="([^"]*)">([^<]*)</a></li>', part)]


def test_the_overview_s_rows_are_the_first_of_the_list_s_own_two_filters_and_the_rest_a_link_to_them(
        alpha, monkeypatch):
    """M-2: of all the endpoints, though more are silent than one page reads; and what the page says of it."""
    organised(alpha)
    c = alpha["client"]
    for size, rows, more in ((200, "bdfdc", []), (3, "bdfdc", []), (2, "bddc", [
            ("1 more silent endpoint", "/fleet?show=silent")])):
        monkeypatch.setattr(web, "PAGE", size)
        text = c.get("/overview").text
        assert needing(text) == (rows, more), size
        for query in ("silent", "broken"):
            listed = "".join(n[0] for n in rows_of(c.get("/fleet?show=" + query).text))
            assert listed in rows, query   # the same endpoints in the same order as that list's first page
    monkeypatch.setattr(web, "PAGE", 200)
    monkeypatch.setattr(web, "NEEDS_MOST", 3)
    assert needing(c.get("/overview").text) == ("bdf", [
        ("2 broken records not shown here", "/fleet?show=broken")])
    monkeypatch.setattr(web, "NEEDS_MOST", 2)
    text = c.get("/overview").text
    assert needing(text) == ("bd", [("1 more silent endpoint", "/fleet?show=silent"),
                                    ("2 broken records not shown here", "/fleet?show=broken")])
    assert escaped(words.overview_bounds(200)) in about(text)
    assert "first of the Endpoints page's two lists of them" in words.overview_bounds(200)
    monkeypatch.setattr(web, "PAGE", 2)   # and where the counts of all are not read, the lines say of how many
    failing(monkeypatch, "alarms")
    assert escaped(words.attention_first_alone(2)) in c.get("/overview").text


def test_past_two_hundred_silent_endpoints_a_broken_one_that_reports_is_still_read_and_counted(alpha):
    """M-2, the review's own: more silent endpoints than one page reads."""
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    for n in range(web.PAGE + 5):
        heard(s, tenant, "s-%03d.example" % n, at(), beat=20)
    heard(s, tenant, "a-broken.example", at(), breaks=1)
    at.t += 61
    text = alpha["client"].get("/overview").text
    assert needing(text) == ("s" * 8, [("197 more silent endpoints", "/fleet?show=silent"),
                                       ("1 broken record not shown here", "/fleet?show=broken")])
    assert [n for n in rows_of(alpha["client"].get("/fleet?show=broken").text)] == ["a-broken.example"]


@pytest.mark.parametrize("which, rows, more", [
    ("silent", "dc", ("3 silent endpoints not shown here", "/fleet?show=silent")),
    ("broken", "bdf", ("2 broken records not shown here", "/fleet?show=broken"))])
def test_one_of_the_overview_s_two_reads_failing_is_said_and_the_other_stands_and_a_busy_one_ends_the_page(
        alpha, monkeypatch, which, rows, more):
    """O-1 (the review of P15.4b, SHOULD 6)."""
    organised(alpha)
    asked, real, fault = [], store.Store.endpoints, [store.StoreError("a detail of the store")]

    def read(self, *given, **named):
        asked.append(named.get("only"))
        if named.get("only") == which:
            raise fault[0]
        return real(self, *given, **named)
    monkeypatch.setattr(store.Store, "endpoints", read)
    page = alpha["client"].get("/overview")
    assert page.status_code == 200 and "a detail" not in page.text and asked == [None, "silent", "broken"]
    assert needing(page.text) == (rows, [more])   # what was not read is counted, as a link to its list
    assert escaped(words.ATTENTION_SILENT_UNREAD) in between(page.text, 'aria-labelledby="needs"', "</section>")
    del asked[:]
    fault[0] = store.Busy(store.BUSY_SAID)
    page = alpha["client"].get("/overview")
    assert page.status_code == 503 and escaped(words.STORE_BUSY) in page.text
    assert asked == [None, "silent", "broken"][:2 if which == "silent" else 3]   # at that wait, and no further


# --- M-1: no endpoint's words take a page away ---

def test_every_page_answers_whatever_an_endpoint_says_of_its_policy_silent_or_not(alpha, monkeypatch):
    """M-1, the must: what an endpoint says it holds, what it refused and that the rules in force are not the
    policy's, in a group kept, in another, in one of no policy and in one not kept - on the list, on its group's
    page and on its own. O-1 (the review of P15.4b, SHOULD 2): an agent that takes policies and holds none, no
    list of rules off, and a reason cut, among them. P-5 (that of P15.5, SHOULD 4): a refusal and that saying in
    one beat, and a refusal of the word a group of no policy has in force. AR-1, AR-2 (P16.4): that saying is a
    state of its own, whatever word it holds and whether or not its group is kept; the row says it once."""
    monkeypatch.setattr(web, "PAGE", 1000)   # each of them on one page of each list
    s, tenant, at, c = alpha["store"], alpha["tenant"], alpha["clock"], alpha["client"]
    old = s.policy_add(tenant, store.ALL, 1, DOCUMENT, at(), WHO)["word"]
    word = s.policy_add(tenant, store.ALL, 2, DOCUMENT, at(), WHO)["word"]
    s.group_add(tenant, LAB, "lab", at(), WHO)
    s.group_add(tenant, OTHER, "gone", at(), WHO)
    s.group_add(tenant, BARE, "bare", at(), WHO)   # O-1: a group of no policy
    labs = [s.policy_add(tenant, LAB, n, DOCUMENT, at(), WHO)["word"] for n in (1, 2, 3)][-1]
    assert len({old, word, labs, store.NO_POLICY}) == 4
    whys = {"plain": "its engine says no", "own": store.NOT_POLICY_SAID + "a made-up <why>",
            "before": store.NOT_POLICY_BEFORE + ": a made-up <why>"}
    made_ = {}
    ways = [(None, None, False, True), (None, None, False, False)] + [   # the word refused, how, cut, a list
        (of, kind, False, True) for of in (old, word, labs, store.NO_POLICY) for kind in whys] + [
        (word, kind, True, True) for kind in whys] + [(word, "both", False, True)]
    for group in (store.ALL, LAB, OTHER, BARE):
        for holds in (old, word, labs, store.NO_POLICY, None):   # NO_POLICY: it takes policies and holds none
            for of, kind, cut, listed in ways if holds else ways[:1]:   # None: it says nothing of policies
                given = {"off": []} if listed else {}
                if kind == "both":   # the two in one beat: the refusal of another word, and the saying of this
                    given.update(refused={"policy": old, "why": whys["plain"]},
                                 not_policy={"policy": of, "why": whys["own"]})
                elif of:   # as the beat's own reading takes it (api.said_of), by either of its two fields
                    given["not_policy" if kind == "own" else "refused"] = {
                        "policy": of, "why": whys[kind] + "z" * (store.REASON if cut else 0)}
                name = "e-%03d.example" % len(made_)
                made_[name] = (group, holds, of, kind, cut, listed)
                heard(s, tenant, name, at(), beat=20 if len(made_) % 2 else 3600, policy_=holds or "none",
                      said=api.said_of(given) if holds else None)
                if group != store.ALL:
                    s.endpoint_move(tenant, name, group, at(), WHO)
    fx.tamper(fx.store_url(s, tenant), lambda st: st.delete(st.GROUPS).where(st.GROUPS.c.id == OTHER))
    assert len(made_) == 4 * (4 * (2 + 4 * 3 + 3 + 1) + 1)
    states = {n: web.policy_shown(got) for n, got in s.policy_states(tenant, list(made_)).items()}
    in_force = {store.ALL: word, LAB: labs, BARE: store.NO_POLICY}
    says = {n for n, (_group, _holds, _of, kind, *_rest) in made_.items() if kind in ("own", "before", "both")}
    for name, p in states.items():   # AR-1: that saying first, whatever it holds; the others by their words
        group, holds, of, _kind, *_rest = made_[name]
        assert p["state"] == (
            "not_policy" if name in says else "lost" if group == OTHER else "none" if holds is None else
            "held" if holds == in_force[group] else "refused" if of == in_force[group] else "behind"), made_[name]
        assert (p["not_policy"] is not None) == (name in says) and p["kept"] == (group != OTHER), made_[name]
        assert p["state"] != "refused" or p["refused"] is not None, made_[name]   # the must's class: none is left
    in_each = [sum(1 for n in says if made_[n][0] == group) for group in (store.ALL, LAB, BARE, OTHER)]
    assert in_each == [4 * (4 * 2 + 2 + 1)] * 4   # each saying, of each word, holding each of the four
    for past in (0, 61):
        at.t += past
        fleet = rows_of(c.get("/fleet").text)
        assert set(fleet) == set(made_)
        assert sum(1 for r in fleet.values() if r["cells"]["State"] == "Silent") == (146 if past else 0)
        members = {}
        for group in (store.ALL, LAB, BARE):
            page = c.get("/group?id=" + group)
            assert page.status_code == 200
            members.update(rows_of(page.text, "fleet members"))   # ADR-0029 U-5: the list's own row
        assert set(members) == {n for n, (group, *_rest) in made_.items() if group != OTHER}
        refusals = {}   # how many stand beside each state
        for name, p in states.items():
            page = c.get("/endpoint?name=" + name)
            assert page.status_code == 200, (name, made_[name])
            row = fleet[name]
            assert row["cells"]["Policy"].startswith(words.PLAIN[p["state"]]), made_[name]
            _group, holds, of, _kind, cut, listed = made_[name]
            assert (escaped(words.POLICY_WHY_CUT) in page.text) == cut, made_[name]   # its own page says it
            for shown, unsaid in ((page.text, words.POLICY_SAID_OFF_NOT_SAID),
                                  (row["row"], words.POLICY_OFF_NOT_SAID_SHORT)):
                assert (escaped(unsaid) in shown) == (holds is not None and not listed), made_[name]
            in_group = members[name]["row"] if name in members else None
            for shown, where in ((row["row"], "list"), (page.text, "own"), (in_group, "group")):
                if shown is None:   # its group is not kept: it has no page
                    continue
                told_ = p["not_policy"] is not None   # what it said, as its own page says it
                assert (escaped(words.NOT_POLICY_SHOWN) in shown) == told_, (where, made_[name])
                assert ("a made-up &lt;why&gt;" in shown) == told_ and "<why>" not in shown, made_[name]
            if p["not_policy"] is not None:   # AR-2: in sight once, the state; and the two words, each by its name
                assert row["cells"]["Policy"] == "%s Policy it holds: %s %s" % (
                    words.PLAIN["not_policy"], holds, "Its group's policy: " + in_force[_group] if p["kept"] else
                    words.PLAIN["lost"]), made_[name]
                assert row["more"][words.NOT_POLICY_SHOWN] == "%s %s%s" % (
                    p["not_policy"]["word"], p["not_policy"]["why"], " " + words.POLICY_WHY_CUT if cut else "")
                assert '<span title="%s"><span class="state state-alarm">' % escaped(
                    words.STATES["not_policy"]) in row["row"]   # O-1: in the alarm's ink
            assert ("Why it refused" in row["more"]) == (p["refused"] is not None)
            beside = p["refused"] is not None and p["state"] != "refused"   # ADR-0029 R-6: a refusal kept beside
            shown = p["refused"] and words.refused_shown(p["refused"]["word"])   # a state that says none
            refusals[p["state"]] = refusals.get(p["state"], 0) + beside
            assert (shown is not None and "Alarm " + shown in row["cells"]["Policy"]) == beside, made_[name]
            if beside:
                assert '<span class="also tone-alarm"><span title="ALARM">' in row["row"], made_[name]
            if name in members:   # U-5: each thing the list says of it, and with them when it said it
                own = members[name]
                assert own["cells"] == row["cells"], made_[name]
                last = own["more"].pop(words.POLICY_LAST_SAID, None)
                assert own["more"] == row["more"] and (last is not None) == (holds is not None), made_[name]
            for shown_ in (row["row"], page.text, in_group):   # R-6: cut, and said as cut, wherever shown
                assert shown_ is None or (escaped(words.POLICY_WHY_CUT) in shown_) == cut, made_[name]
        assert refusals.pop("refused") == refusals.pop("none") == refusals.pop("not_policy") == 0
        assert set(refusals) == {"held", "behind", "lost"} and all(refusals.values()), refusals


# --- M-4: a Find that cannot be used ---

ARABIC = chr(0x645)


@pytest.mark.parametrize("typed, why", [
    ("x" * 201, words.find_too_long(201, 200)), (ARABIC * 101, words.find_too_long(202, 200)),
    ("a\tb", words.FIND_NOT_TEXT), ("a\x00b", words.FIND_NOT_TEXT),
    ("y" * 300 + "\x1b" + "z", words.find_too_long(302, 200))])
def test_a_find_that_cannot_be_used_is_said_beside_its_field_and_never_as_the_whole_list(
        alpha, monkeypatch, typed, why):
    organised(alpha)
    c, asked, real = alpha["client"], [], store.Store.endpoints
    monkeypatch.setattr(store.Store, "endpoints", lambda self, *given, **named: asked.append(named) or real(
        self, *given, **named))
    for more, marked in (({}, []), ({"show": "silent", "group": LAB}, ["Silent", "lab & <b>"]),
                         ({"after": "b.example", "among": "silent"}, []),   # O-1: whatever place it carries
                         ({"show": "silent", "before": "f.example", "among": "silent"}, ["Silent"])):
        page = c.get("/fleet", params=dict(more, q=typed))
        assert page.status_code == 400 and asked == []   # nothing was looked for
        form = between(page.text, '<form method="get" action="/fleet" class="search">', "</form>")
        assert 'role="alert"' in form and escaped(why) in form and 'aria-invalid="true"' in form
        field = html.unescape(re.search(r'name="q" type="search" value="([^"]*)"', form).group(1))
        assert field == re.sub(r"[\x00-\x1f]", "\ufffd", typed)   # kept as typed, whole
        assert 'id="list"' not in page.text and '<table class="fleet"' not in page.text
        assert words.fleet_list() not in said(body(page.text))
        assert escaped(words.fleet_silent(3, 6)) in page.text   # what is said of all stands
        links, here = filters_of(page.text)
        assert here == marked and all("q=" not in to for _words, to in links)   # each leads to a list
        assert re.findall(r'type="hidden" name="([a-z]+)"', form) == [k for k in more if k in ("show", "group")]


def test_the_words_of_a_find_too_long_are_plain():
    assert words.find_too_long(302, 200).startswith(
        "Too long to find by: it takes 302 places, and the field holds 200. ")   # O-1


def test_the_field_of_find_has_one_bound_and_what_fits_in_it_is_looked_for(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    longest = ARABIC * 100
    assert len(longest.encode("utf-8")) == store.NAME == 200
    heard(s, tenant, longest, alpha["clock"]())
    text = c.get("/fleet", params={"q": longest}).text
    assert list(rows_of(text)) == [longest] and "maxlength" not in between(
        text, '<form method="get" action="/fleet" class="search">', "</form>")   # the field cuts nothing unsaid
    for blank in ("", "  "):   # nothing typed: the whole list, as before
        assert head_of(c.get("/fleet", params={"q": blank}).text)[0] == "All endpoints, 1"


# --- M-5: a protected place not watched ---

def test_a_place_not_watched_stands_in_sight_in_cannot_see_with_its_mark_and_never_in_quiet_ink(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]

    def said_(*states):
        return {"places": [{"label": "p-%d" % n, "state": state, "why": None if state == "watched" else "a why",
                            "cut": False} for n, state in enumerate(states)], "more": 0, "other": 0}
    heard(s, tenant, "a-two.example", at(), said=takes(), blind=["a thing"], places=said_(
        "watched", "not protected", "not protected"))
    heard(s, tenant, "b-whole.example", at(), said=takes(), places=said_("watched"))
    heard(s, tenant, "c-unsaid.example", at(), said=takes())
    text = alpha["client"].get("/fleet").text
    rows = rows_of(text)
    seen = {name: row["cells"]["Cannot see"] for name, row in rows.items()}
    assert seen == {"a-two.example": "1 named Places not watched: 2", "b-whole.example": "nothing named",
                    "c-unsaid.example": "nothing named " + words.PLACES_UNSAID_SHOWN}
    told = re.search(r'<td data-label="Cannot see">(.*?)</td>', rows["c-unsaid.example"]["row"], re.S).group(1)
    assert '<span title="%s"><span class="state state-unsaid">%s</span></span>' % (   # V-7: in sight, its mark
        escaped(words.STATES["unsaid"]), words.PLACES_UNSAID_SHOWN) in told
    cell = re.search(r'<td data-label="Cannot see">(.*?)</td>', rows["a-two.example"]["row"], re.S).group(1)
    assert '<span title="%s"><span class="state state-unwatched">' % words.STATES["unwatched"] in cell
    assert "quiet" not in cell   # nor inside "More" alone: that says it too
    assert rows["a-two.example"]["more"]["Protected places"] == words.places_unwatched_count(2)
    assert escaped(words.fleet_unwatched(1, 3)) in text
