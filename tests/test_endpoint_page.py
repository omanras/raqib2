"""ADR-0029 Amendment R (P15.6): the page of one endpoint. Its head - what it is and how it stands at a
glance, each alarm that stands for it from its own cause, and nothing said where none does (R-2); its two acts,
closed, their forms and guards as they were (R-3); the links and the sections, in the order they are used, each
older word still on the page, and an empty section one line that says why (R-4); its lines, read as an alert's
row, and the addresses that lead to them (R-5); a reason cut said as cut (R-6); the Overview's words of a
severity and the frame's side (R-7); the stylesheet's own words for the page's widths (R-8: how it looks is
judged by no test); and a second customer's endpoint never opened by the first (rule 11). On SQLite and on each
database that RAQIB2_TEST_DATABASES names."""

import html
import re

import pytest

import server_fixtures as fx
import test_identity
from raqib2 import agent
from raqib2.server import policy, store, web, words
from test_alarms_stored import chained, send
from test_console_frame import about, between, body, css
from test_overview import VERDICT, needs, said
from test_server_web import (PASSWORD, add_account, client, clock, escaped, fast_digests,  # noqa: F401
                             first_run, form_of, made, sign_in)

DOCUMENT = policy.canonical(policy.empty())
WHO = ("an-admin", "an act")
LAB, GONE = "ab" * 16, "cd" * 16
NAME = "a-server.example"
SECTIONS = [("alerts", "Alerts"), ("cannot-see", "Cannot see"), ("machine", "Machine"), ("policy", "Policy"),
            ("runs", "Runs"), ("lines", "Lines")]   # R-4
SHOWN = "2026-11-28 10:00:00 +00:00"
WHOLE = {"places": [], "more": 0, "other": 0}   # it said its places, and that it holds none


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


@pytest.fixture
def alpha(url, clock):  # noqa: F811
    """A console on each database the tests are given, signed in as its administrator."""
    s, code, application = made(url)
    c = client(application)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    yield {"store": s, "tenant": s.tenant_named("Alpha organisation"), "app": application, "client": c,
           "clock": clock}
    s.close()


def takes(**given):
    return dict({"off": [], "more": 0, "refused": None}, **given)


def heard(alpha, name=NAME, beat=3600, policy_="none", tenant=None, **given):
    alpha["store"].endpoint_heard(tenant or alpha["tenant"], name, fx.ENGINE_VERSION, policy_,
                                  given.pop("blind", []), alpha["clock"](), beat=beat, **given)


def opened(alpha, name=NAME, **asked):
    page = alpha["client"].get("/endpoint", params=dict({"name": name}, **asked))
    assert page.status_code == 200, (name, asked)
    return page.text


def at_once(text):
    """The page's head, whole."""
    return between(text, '<section class="at-once" aria-labelledby="name">', "</section>")


def glance(text):
    """What the head says at a glance: {its label: its words}, in their order."""
    row = between(at_once(text), '<dl class="glance-row">', "</dl>")
    return {said(dt): said(dd) for dt, dd in re.findall(r"<dt[^>]*>(.*?)</dt><dd>(.*?)</dd>", row, re.S)}


def standing(text):
    """The alarms in the head: [(its words, where it leads)]; None where there is no such part."""
    if 'class="standing"' not in text:
        return None
    found = re.findall(r'<li><span title="ALARM"><span class="state state-alarm">Alarm</span></span> '
                       r'<a href="([^"]*)">([^<]*)</a></li>', at_once(text))
    assert len(found) == between(text, '<ul class="standing">', "</ul>").count("<li>")
    return [(html.unescape(line), to) for to, line in found]


def section(text, key):
    return between(text, '<section class="part" id="%s" aria-labelledby="%s-head">' % (key, key), "</section>")


def rows_of(text, key, heads):
    """The rows of a section's list: [(its words in sight by its column's head, its "More", its markup)]."""
    part = section(text, key)
    assert [html.unescape(h) for h in re.findall(r"<th [^>]*>([^<]*)</th>", part)] == heads
    rows = []
    for row in re.findall(r'<tr class="[a-z-]*">.*?</tr>', part, re.S):
        shown = re.sub(r"<details.*?</details>", "", row, flags=re.S)
        cells = re.findall(r'<td data-label="([^"]*)">(.*?)</td>', shown, re.S)
        assert [head for head, _cell in cells] == heads
        rows.append(({head: said(cell) for head, cell in cells}, {said(dt): said(dd) for dt, dd in re.findall(
            r"<dt[^>]*>(.*?)</dt><dd[^>]*>(.*?)</dd>", between(row, "<dl>", "</dl>"), re.S)}, row))
    return rows


LINES = ["What it is", "What happened", "Received"]


# --- R-2: the head ---

def test_the_head_says_at_a_glance_what_it_is_when_it_was_heard_its_group_its_policy_and_its_record(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    old = s.policy_add(tenant, store.ALL, 1, DOCUMENT, at(), WHO)["word"]
    s.policy_add(tenant, store.ALL, 2, DOCUMENT, at(), WHO)
    heard(alpha, policy_=old, said=takes(), places=WHOLE)
    for n in range(2):
        s.take(tenant, NAME, b'{"no event of a run": %d}' % n, at())
    heard(alpha, "b-quiet.example", beat=20, places=WHOLE)
    first = at()
    at.t += 185
    text = opened(alpha)
    assert body(text).lstrip().startswith('<section class="at-once"')   # nothing stands before it
    assert '<h2 id="name" title="Name">a-server.example</h2>' in at_once(text)
    assert glance(text) == {"State": "Reporting", "Last heard": "3 min ago " + SHOWN, "Group": "all",
                            "Policy": "Out of date", "Record": "Record broken 2 breaks"}
    assert list(glance(text)) == ["State", "Last heard", "Group", "Policy", "Record"]
    head = at_once(text)
    assert '<a href="/group?id=%s">all</a>' % store.ALL in head
    assert '<a href="/timeline?name=a-server.example">%s</a>' % words.TIMELINE_OPEN in head
    for exact in ("ACTIVE", "BEHIND", "BREAK", words.HEARD, words.CHAIN,
                  "%s: %s" % (words.SINCE, words.ago(185))):
        assert 'title="%s"' % escaped(exact) in head, exact   # the exact and the older words, one step away
    quiet = opened(alpha, "b-quiet.example")
    assert glance(quiet) == {"State": "Silent", "Last heard": "3 min ago silent since " + SHOWN, "Group": "all",
                             "Policy": "No policy", "Record": "Record intact"}
    assert fx.told(words.silent_since, first) in at_once(quiet)
    for one in (text, quiet):   # none in capitals in sight, whatever a line of it says
        visible = said(re.sub(r"<details.*?</details>", "", body(one), flags=re.S))
        for exact in words.STATES.values():
            assert not re.search(r"\b%s\b" % exact, visible), exact


def test_each_alarm_that_stands_is_one_line_that_leads_to_its_section_and_where_none_does_nothing_is_said(
        alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    s.group_add(tenant, GONE, "gone", at(), WHO)
    old = s.policy_add(tenant, store.ALL, 1, DOCUMENT, at(), WHO)["word"]
    word = s.policy_add(tenant, store.ALL, 2, DOCUMENT, at(), WHO)["word"]

    def no(of, why="its engine says no", cut=False):
        return takes(refused={"policy": of, "why": why, "cut": cut})
    whole = {"policy_": word, "said": takes(), "places": WHOLE}
    refused = {"policy_": old, "said": no(word), "places": WHOLE}
    ways = {   # the endpoint: (what it said, its lines, each with where it leads, the words said there)
        "none": (whole, None, None),
        "file": (dict(whole, file="not there: a made-up <file>"), [(words.STANDING_FILE, "#machine")],
                 "not there: a made-up <file>"),
        "own": (dict(whole, policy_=old, said=no(word, store.NOT_POLICY_SAID + "a made-up why")),
                [(words.NOT_POLICY_SHOWN, "#policy")], "a made-up why"),
        "unsaid": (dict(whole, places=None), [(words.STANDING_PLACES, "#cannot-see")],
                   words.PLACES_NOT_SAID),
        "lost": (dict(whole), [(words.STANDING_LOST, "#policy")], words.POLICY_LOST),
        "refused": (refused, [(words.refused_shown(word), "#policy")], "its engine says no"),
        "refused-before": (dict(whole, said=no(old, "y" * 9, True)), [(words.refused_shown(old), "#policy")],
                           "y" * 9 + " " + words.POLICY_WHY_CUT),
        "every": (dict(refused, places=None, file="replaced"), [
            (words.STANDING_FILE, "#machine"), (words.STANDING_PLACES, "#cannot-see"),
            (words.refused_shown(word), "#policy")], "its engine says no")}
    for name, (given, _lines, _whole) in ways.items():
        heard(alpha, name, **given)
    s.endpoint_move(tenant, "lost", GONE, at(), WHO)
    fx.tamper(fx.store_url(s, tenant), lambda st: st.delete(st.GROUPS).where(st.GROUPS.c.id == GONE))
    for name, (_given, lines, whole_) in ways.items():
        text = opened(alpha, name)
        assert standing(text) == lines, name
        for _line, to in lines or ():
            assert section(text, to[1:])   # it is on the page
        if lines:
            assert whole_ in said(section(text, lines[-1][1][1:])), name   # and there it is said in full
        assert not VERDICT.search(said(text.split("<body>")[1])), name   # Amendment G: no line of calm
    head = said(at_once(opened(alpha, "none")).split('<div class="acts">')[0])   # nothing is said of none
    assert head == ("none Its timeline State Reporting Last heard 0 s ago %s Group all Policy Up to date "
                    "Record Record intact" % SHOWN)
    assert glance(opened(alpha, "refused-before"))["Policy"] == "Up to date"   # R-6: beside that state
    assert glance(opened(alpha, "lost"))["Group"] == words.GROUP_NOT_KEPT
    assert ".standing a { color: var(--alarm);" in css()   # in the alarm's ink


# --- R-3: its acts ---

def forms(text):
    """Each form of the head: (the closed part's own words, its opening tag, its fields as they stand)."""
    found = re.findall(r'<details class="opens">\n<summary>([^<]*)</summary>\n(.*?)</details>', at_once(text),
                       re.S)
    return [(said_, re.search(r"<form [^>]*>", part).group(0), re.findall(
        r'<(?:input|select)[^>]*? name="([a-z]+)"', part), part) for said_, part in found]


def test_its_two_acts_are_closed_parts_of_the_head_with_the_fields_the_words_and_the_guards_they_had(alpha):
    s, tenant, c, at = alpha["store"], alpha["tenant"], alpha["client"], alpha["clock"]
    s.group_add(tenant, LAB, "lab <b>", at(), WHO)
    heard(alpha)
    mark = store.digest_of("a made-up token")
    s.token_add(tenant, mark, web.written(at.t + 3600), 2, at(), WHO)
    s.enrol(tenant, mark, "b-enrolled.example", "linux", fx.ENGINE_VERSION, "cd" * 16, "ef" * 32, at(), WHO)
    here = "/endpoint?name=b-enrolled.example"
    text = c.get(here).text
    withdraw, move = forms(text)
    assert withdraw[:3] == (words.WITHDRAW_CREDENTIAL, '<form method="post" action="%s" class="stack">' % here,
                            ["form"])
    assert '<p>%s</p><button type="submit">%s</button>' % (   # U-3: beside its button
        escaped(words.WITHDRAW_SAYS), words.WITHDRAW_CREDENTIAL) in withdraw[3]
    assert move[:2] == (words.MOVE_ENDPOINT, withdraw[1])
    assert move[2] == ["form", "act", "group", "reason", "mine", "code"]
    for kept in ('<input type="hidden" name="act" value="move">',
                 '<option value="%s">lab &lt;b&gt;</option>' % LAB,
                 '<input name="reason" maxlength="1000" autocomplete="off">',
                 '<input type="password" name="mine" autocomplete="current-password">',
                 '<input name="code" autocomplete="one-time-code" spellcheck="false">', words.MOVE_DO):
        assert kept in move[3], kept
    assert set(re.findall(r"<details[^>]*>", at_once(text))) == {'<details class="opens">'}   # closed, each
    assert text.count("<form ") == 3 and "<form" not in body(text).split("</section>", 1)[1]   # and signing out
    assert [f[0] for f in forms(opened(alpha))] == [words.MOVE_ENDPOINT]   # never enrolled: none to withdraw
    # the guards: the form's own value, the right, the own password
    assert c.post(here, data={"form": "x" * 43}).status_code == 403
    assert c.post(here, data={"form": form_of(c.get(here)), "act": "made-up"}).status_code == 400
    refused = c.post(here, data={"form": form_of(c.get(here)), "act": "move", "group": LAB, "mine": "not it"})
    assert refused.status_code == 403 and escaped(words.OWN_PASSWORD_WRONG) in refused.text
    assert s.endpoint_policy(tenant, "b-enrolled.example")["group"] == store.ALL
    for role in ("analyst", "auditor"):
        add_account(s, tenant, "alpha-" + role, role)
        other = client(alpha["app"])
        assert sign_in(other, "Alpha organisation", "alpha-" + role).status_code == 303
        page = other.get(here)
        assert forms(page.text) == [] and 'class="acts"' not in page.text, role   # to whom they were shown
        for data in ({}, {"act": "move", "group": LAB, "mine": PASSWORD}):
            assert other.post(here, data=dict(data, form=form_of(page))).status_code == 403, role
    done = c.post(here, data={"form": form_of(c.get(here)), "act": "move", "group": LAB, "mine": PASSWORD})
    assert done.status_code == 200 and glance(done.text)["Group"] == "lab <b>"
    assert escaped(words.moved("lab <b>")) in done.text
    gone = c.post(here, data={"form": form_of(c.get(here))})
    assert gone.status_code == 200 and escaped(words.CREDENTIAL_WITHDRAWN) in gone.text
    assert [f[0] for f in forms(gone.text)] == [words.MOVE_ENDPOINT]


# --- R-4: the links and the sections ---

def told_whole(alpha, name=NAME):
    """An endpoint that said something of everything the page can show."""
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    old = s.policy_add(tenant, store.ALL, 1, DOCUMENT, at(), WHO)["word"]
    word = s.policy_add(tenant, store.ALL, 2, DOCUMENT, at(), WHO)["word"]
    road = {"answered": 9, "refused": 2, "busy": 1, "slow": 3, "gone": 4, "fault": 1}
    heard(alpha, name, beat=300, policy_=old, blind=["one thing <b>", "another"], waiting=7, more=True,
          file="replaced", origin="192.0.2.9", local="192.0.2.7",
          identity=test_identity.said(nots=["the interface wg0: not read"], macs=("00:00:5e:00:53:01", None)),
          said=takes(off=[{"rule": "R-1", "why": "off by it", "cut": True}], more=3, refused={
              "policy": word, "why": "its engine says no", "cut": True}),
          places={"places": [{"label": "p-0", "state": "watched", "why": None, "cut": False},
                             {"label": "p-1", "state": "not protected", "why": "a why", "cut": True}],
                  "more": 2, "other": 1},
          notices={"made": 3, "policy": 1, "nobody": 2, "since": at(), "before": 4, "road": road})
    s.gap_add(tenant, name, "a made-up gap", at())
    send(s, tenant, name, "sent-1", chained("run-1", ["watch", "finding", "hole"], said={
        1: {"severity": "high", "summary": "a high thing"}, 2: {"severity": "hole", "summary": "a hole"}}))
    return old, word, road


def test_a_row_of_links_leads_to_each_section_in_the_order_they_are_used_and_no_older_word_is_lost(alpha):
    old, word, road = told_whole(alpha)
    text = opened(alpha)
    links = between(text, '<nav class="links" aria-label="%s">' % words.SECTIONS_SAID, "</nav>")
    assert re.findall(r'<a href="#([^"]*)">([^<]*)</a>', links) == SECTIONS == list(words.SECTIONS)
    assert re.findall(r'<section class="part" id="([^"]*)"', text) == [key for key, _head in SECTIONS]
    assert re.findall(r'<h2 id="([a-z-]*)-head"[^>]*>([^<]*)</h2>', text) == SECTIONS
    assert text.index('class="at-once"') < text.index(links) < text.index('id="alerts"')
    ids = re.findall(r' id="([^"]*)"', text)
    assert len(ids) == len(set(ids)) and 'class="card"' not in text   # no box about a box
    whole = html.unescape(text)
    for older in ("SAID", "NAME", "STATE", "HEARD", "BEAT", "ENGINE", "POLICY", "WAITING", "FILE", "ENROLLED",
                  "NEVER_ENROLLED", "POLICY_ON_ENDPOINT", "GROUP", "POLICY_GROUP_WORD", "POLICY_STATE",
                  "POLICY_REFUSAL", "POLICY_LAST_SAID", "POLICY_SAID_OFF", "POLICY_RULE", "DETAIL",
                  "POLICY_REASON_GIVEN", "PLACES_ON_ENDPOINT", "PLACE_LABEL", "PLACE_STATE", "PLACE_REASON",
                  "NOTICES_ENDPOINT", "NOTICES_ENDPOINT_SAYS", "ROAD_HEADING", "ROAD_SAYS", "CANNOT_SEE",
                  "IDENTITY", "HOST_NAME", "OS", "VERSION", "IDENTITY_AT", "INTERFACES", "INTERFACE", "DEVICE",
                  "HARDWARE", "IPV4", "IPV6", "NOT_READ_SAID", "HEARD_FROM", "HEARD_FROM_SAYS", "ORIGIN",
                  "ADDRESS", "ORIGIN_AT", "SERVER_FINDINGS", "AT_SERVER", "LAST_HEARD", "RUNS", "RUNS_SAID",
                  "RUN", "BEGUN", "RUN_COUNTED", "HELD_WHOLE", "ONLY_COUNTED", "CHAIN_VALUE", "EVENTS",
                  "ON_THE_ENDPOINT", "SEQ", "RECEIVED", "CHAIN", "KIND", "SEVERITY", "RULE", "SUMMARY",
                  "SUBJECT", "TIME", "TECHNIQUES", "TECHNIQUES_SAID", "READ_NOT_RECORDED", "POLICY_WHY_CUT"):
        assert getattr(words, older) in whole, older
    for fixed in ("SERVER_FINDINGS", "HEARD_FROM_SAYS", "NOTICES_ENDPOINT_SAYS", "ROAD_SAYS", "RUNS_SAID",
                  "ON_THE_ENDPOINT", "LINES_SAID"):   # A-6: alike for every customer, one step away
        line = escaped(getattr(words, fixed))
        assert line in about(text) and line not in body(text), fixed
    for key, held in (   # what each section holds, by R-4
            ("alerts", ["Gap in the engine's file", "a made-up gap"]),
            ("cannot-see", ["p-0 Watched", "p-1 Not protected a why " + words.POLICY_WHY_CUT,
                            words.places_more(2), words.places_other(1), "2 named", "one thing <b>",
                            "the interface wg0: not read"]),
            ("machine", ["alpha-host.example", "Ubuntu 26.04 LTS (kernel 7.0.0)", fx.ENGINE_VERSION, "5 min",
                         words.more_than(7), "Alarm replaced", "00:00:5e:00:53:01", "192.0.2.10",
                         "2001:db8::10", "192.0.2.9", "192.0.2.7", words.NEVER_ENROLLED,
                         words.notices_policy(1),
                         words.notices_nobody(2), words.notices_before(4), words.road_said(road)]),
            ("policy", [old, word + " its engine says no " + words.POLICY_WHY_CUT, "Policy refused",
                        "R-1 off by it " + words.POLICY_WHY_CUT, words.said_more(3, store.SAID_OFF_MOST)]),
            ("runs", ["sent-1"]), ("lines", ["a high thing", "a hole"])):
        for one in held:
            assert one in said(section(text, key)), (key, one)
    assert 'title="%s"' % words.beat(300) in section(text, "machine")
    assert standing(text) == [(words.standing_lines(2), "#lines"), (words.STANDING_FILE, "#machine"),   # U-6
                              (words.standing_unprotected(1), "#cannot-see"),
                              (words.refused_shown(word), "#policy"), (words.standing_nobody(2), "#machine")]


def test_the_server_s_own_findings_stand_in_the_alerts_list_s_row_without_the_endpoint(alpha):
    heard(alpha)
    alpha["store"].gap_add(alpha["tenant"], NAME, "a made-up gap", alpha["clock"]())
    ((cells, more, row),) = rows_of(opened(alpha), "alerts", ["What it is", "When", "What was said"])
    assert cells == {"What it is": "Gap in the engine's file", "When": "0 s ago " + SHOWN,
                     "What was said": "a made-up gap"}
    assert list(more) == ["Number", "Last heard before", "Reports every"] and "/endpoint?" not in row
    assert 'title="ALARM: %s"' % escaped(words.finding_kind(store.GAP)) in row


def test_a_section_with_nothing_in_it_is_one_line_that_says_why_and_no_box(alpha):
    heard(alpha, places=WHOLE)
    text = opened(alpha)
    for key, line in (("alerts", words.SERVER_FINDINGS_NONE), ("runs", words.RUNS_NONE),
                      ("cannot-see", words.PLACES_SAID_NONE + " " + words.BLIND_NONE),
                      ("lines", words.EVENTS_NONE)):
        part = section(text, key)
        assert said(part.split("</h2>", 1)[1]) == line, key
        assert part.count("<p") == 1 and "<table" not in part, key
        assert "notice" not in part and "state-" not in part and "mark" not in part, key   # no state's colour
    machine = said(section(text, "machine"))
    for line in (words.IDENTITY_NONE, words.ORIGIN_NONE, words.NEVER_ENROLLED, words.NOTICES_UNSAID):
        assert line in machine
    assert words.POLICY_TAKING_NONE in said(section(text, "policy"))
    heard(alpha, "b-server.example")   # what was not said is never read as nothing: rule 4
    assert words.PLACES_NOT_SAID in said(section(opened(alpha, "b-server.example"), "cannot-see"))
    assert words.PLACES_SAID_NONE not in opened(alpha, "b-server.example")


# --- R-5: its lines, and the addresses that lead to them ---

def test_a_line_reads_as_an_alert_s_row_does_and_one_that_is_no_alarm_says_its_kind_in_quiet_ink(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    heard(alpha)
    said_ = {1: {"severity": "high", "summary": "a high thing", "rule": {"id": "R-HIGH"},
                 "subject": {"path": "/a"}},
             2: {"severity": "hole", "summary": "a hole"},
             3: {"severity": "info", "alarm": False, "summary": "a blind spot"},
             4: {"severity": "high", "alarm": False, "summary": "one settled"}, 5: {"a": 1}}
    lines = chained("run-1", ["watch", "finding", "hole", "hole", "source-finding", "a-kind-nobody-knows"],
                    said=said_)
    send(s, tenant, NAME, "sent-1", lines)
    entries = [agent.digest_entry(line) for line in chained("run-2", ["watch", "note", "note"])]
    send(s, tenant, NAME, "sent-2", [entries[0], entries[2]])   # one never came: a break, and its digest alone
    s.take(tenant, NAME, b"no json at all", at())
    rows = rows_of(opened(alpha), "lines", LINES)[::-1]   # the newest first
    digest = words.digest_only(entries[2]["sha256"], entries[2]["n"])
    assert [(cells["What it is"], cells["What happened"]) for cells, _more, _row in rows] == [
        ("Alarm High", "a high thing R-HIGH"), ("Hole in capture", "a hole"), ("hole", "a blind spot"),
        ("source-finding", "one settled"),
        ("a-kind-nobody-knows", "The line gives no summary. It begins: " + lines[5].decode("ascii")),
        ("No kind given Record broken", digest),
        ("No kind given Record broken", "The line gives no summary. It begins: no json at all")]
    for n, (cells, more, row) in enumerate(rows):
        assert re.fullmatch(r"0 s ago 2026-11-28 10:0[01]:0[01] \+00:00", cells["Received"])
        assert more["Number"] == str(n + 1) and '<a class="open"' not in row
        quiet = re.search(r'<span class="quiet" title="Kind">([^<]*)</span>', row)
        assert (quiet is not None) == (n > 1)
        assert quiet is None or quiet.group(1) == cells["What it is"].split(" Record")[0]
        assert "state-alarm" not in row or n < 2   # nothing that is no alarm wears its mark
        assert row.startswith('<tr class="%s">' % ("row-alarm" if n < 2 else "row-break" if n > 4 else ""))
    assert rows[3][1]["Severity"] == "high" and rows[2][1]["Severity"] == "info"   # what it gave, in its "More"
    assert rows[5][1]["Record"].startswith("Record broken ") and rows[5][1]["Kind"] == "-"
    assert rows[6][1][words.LINE] == "no json at all" and rows[5][1][words.LINE] == digest
    assert words.endpoint_breaks(2) in html.unescape(section(opened(alpha), "lines"))


def test_the_links_of_the_page_s_own_lines_and_runs_open_it_at_their_section_and_no_other_address_moved(
        alpha, monkeypatch):
    s, tenant = alpha["store"], alpha["tenant"]
    heard(alpha)
    for n in range(4):
        send(s, tenant, NAME, "sent-%d" % n, chained("run-%d" % n, ["finding"], said={
            0: {"summary": "n-%d" % n}}))
    monkeypatch.setattr(web, "PAGE", 3)
    here, seqs = "/endpoint?name=a-server.example", [r["seq"] for r in s.events(tenant)]

    def links(text, key):
        return [(html.unescape(to), line) for to, line in re.findall(
            r'<a href="(/endpoint[^"]*)">([^<]*)</a>', section(text, key))]
    first = opened(alpha)
    assert links(first, "lines") == [("%s&before=%d#lines" % (here, seqs[1]), words.OLDER)]
    assert links(first, "runs") == [(here + "&runs=3#runs", words.OLDER)]
    older = alpha["client"].get(links(first, "lines")[0][0]).text
    assert [cells["What happened"] for cells, _more, _row in rows_of(older, "lines", LINES)] == ["n-0"]
    assert links(older, "lines") == [(here + "#lines", words.NEWER)]
    runs = alpha["client"].get(links(first, "runs")[0][0]).text
    held = [set(re.findall(r">(sent-[0-9])<", section(text, "runs"))) for text in (first, runs)]
    assert [len(h) for h in held] == [3, 1] and len(held[0] | held[1]) == 4   # each once, and none passed over
    assert links(runs, "runs") == [(here + "#runs", words.NEWER)]
    past = opened(alpha, before=1, runs=9)   # past the end of either: never that it holds none
    for key, line in (("lines", words.LINES_NONE_OLDER), ("runs", words.RUNS_NONE_OLDER)):
        assert said(section(past, key).split("</h2>")[1]) == "%s %s" % (line, words.NEWER)
        assert links(past, key) == [("%s#%s" % (here, key), words.NEWER)]
    assert words.EVENTS_NONE not in past and words.RUNS_NONE not in past
    assert 'action="%s"' % here in first   # an act's address holds no mark
    assert web.endpoint_at("a b&c", web.LINES_AT, before=7) == "/endpoint?name=a+b%26c&before=7#lines"
    assert web.endpoint_at("a b&c") == "/endpoint?name=a+b%26c"
    assert {web.LINES_AT, web.RUNS_AT} < {key for key, _head in words.SECTIONS}


# --- R-6: a reason that was cut ---

def test_a_reason_that_was_cut_is_said_as_cut_beside_a_place_not_watched_too(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    place = {"names_leave": False, "system": "linux"}
    document = policy.canonical(dict(policy.empty(), places=[
        dict(place, label="p-%d" % n, path="/srv/p-%d" % n) for n in range(3)]))
    word = s.policy_add(tenant, store.ALL, 1, document, at(), WHO)["word"]
    heard(alpha, policy_=word, said=takes(), identity=test_identity.said(), places={
        "more": 0, "other": 0, "places": [
            {"label": "p-0", "state": "not protected", "why": "a long why", "cut": True},
            {"label": "p-1", "state": "not protected", "why": "a short why", "cut": False}]})
    table = between(opened(alpha), '<table class="fleet own places-unwatched">', "</table>")
    found = [[said(cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
             for row in re.findall(r"<tr class[^>]*>(.*?)</tr>", table, re.S)]
    assert found == [["p-0", "/srv/p-0", "Not watched there a long why " + words.POLICY_WHY_CUT],
                     ["p-1", "/srv/p-1", "Not watched there a short why"],
                     ["p-2", "/srv/p-2", "Not watched there " + words.PLACE_NOT_SAID_WHY]]


# --- R-7: one console, one word; and the frame's side ---

def test_the_overview_words_a_severity_as_the_alerts_list_does(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    heard(alpha)
    sent = dict({"high": "High", "medium": "Medium", "low": "Low"}, **dict.fromkeys(
        ("info", "High", " low"), "Other severity"))
    sent[None] = "Other severity"
    for n, severity in enumerate(sent):   # one at a time: each is the newest as it is read
        send(s, tenant, NAME, "sent-%d" % n, chained("run-%d" % n, ["finding"], said={
            0: {"summary": "line-%d" % n, "severity": severity}}))
        text, listed = c.get("/overview").text, c.get("/findings").text
        latest = between(text, '<section class="card latest" aria-labelledby="latest">', "</section>")
        (newest,) = re.findall(r'</span> ([^<]*)</span>\s*<span class="what">line-%d<' % n, latest)
        cell = re.search(r'<td data-label="What it is">(.*?)</td>', listed, re.S).group(1)
        assert newest == sent[severity] and said(cell) == "Alarm " + newest, severity
        for word, *_rest, line, _open, _title in needs(text):   # and among what needs attention
            of = re.match("line-([0-9]) ", line)
            assert word == sent[list(sent)[int(of.group(1))]], line
    send(s, tenant, NAME, "sent-h", chained("run-h", ["hole"], said={
        0: {"summary": "a hole", "severity": "hole"}}))
    assert needs(c.get("/overview").text)[-1][0] == words.ATTENTION_HOLE   # a hole's own word, as before


def test_the_frame_s_side_stands_the_page_s_whole_height_and_the_narrow_page_and_paper_are_as_they_were():
    text = css()
    screen, rest = text.split("@media (max-width: 799px) {", 1)
    narrow, paper = rest.split("@media print", 1)
    ground = re.search(r"\.frame:before \{([^}]*)\}", screen).group(1)   # a cell of its own
    for rule in ('content: "";', "grid-area: 1 / 1;", "background: var(--rail);",
                 "border-inline-end: 1px solid"):
        assert rule in ground, rule
    assert "height" not in ground and "align-self" not in ground   # it stretches, as a cell does
    assert ".side { grid-area: 1 / 1; }" in screen and ".main { grid-area: 1 / 2; }" in screen
    side = re.search(r"\n\.side \{\n([^}]*)\}", screen).group(1)
    assert "position: sticky;" in side and "height: 100vh;" in side   # the list itself stays in sight
    assert ".frame:before { content: none; }" in narrow and ".main { grid-area: 2 / 1; }" in narrow
    assert "position: static;" in narrow and ".frame:before { content: none; }" in paper


# --- R-8: it fits the page, by the stylesheet's own words ---

def test_each_table_of_the_page_is_the_lists_own_and_becomes_blocks_where_its_columns_cannot_stand(alpha):
    told_whole(alpha)
    text = opened(alpha)
    tables = re.findall(r'(<div class="fleet-list">\n)?<table class="([^"]*)"', text)
    assert [name for _around, name in tables] == [
        "fleet alerts own from-server", "fleet own places-said", "fleet own interfaces", "fleet own said-off",
        "fleet own runs", "fleet alerts own from-endpoints"]
    assert all(around for around, _name in tables)
    for table in re.findall(r"<table.*?</table>", text, re.S):   # each cell of a block is named
        heads = re.findall(r"<th [^>]*>([^<]*)</th>", table)
        for row in re.findall(r"<tr[^>]*>(<td.*?)</tr>|<tr[^>]*>\n(<td.*?)</tr>", table, re.S):
            assert re.findall(r'<td data-label="([^"]*)"', "".join(row)) == heads, heads
    style = css()
    rem = float(re.search(r"html \{ font-size: ([0-9.]+)px; \}", style).group(1))
    side = float(re.search(r"\.frame \{ display: grid; grid-template-columns: ([0-9.]+)rem", style).group(1))
    wide = float(re.search(r"\.main \{[^}]*padding: [0-9.]+rem ([0-9.]+)rem", style).group(1))
    part = between(style, "/* an endpoint's page (ADR-0029 Amendment R)", "@media (max-width: 799px)")
    block = float(re.search(r"@container \(max-width: ([0-9.]+)rem\)", part).group(1))
    assert block == 63 < 1366 / rem - side - 2 * wide
    assert ".own th:nth-child(n) { width: auto; }" in part
    fixed = dict.fromkeys(("from-server", "from-endpoints", "interfaces", "runs", "places-said",
                           "groups", "places", "added", "catalog", "history",   # U-5: a group's among them
                           "accounts", "read-tokens", "record",   # AA-2: and those of the administration
                           "cases", "case-runs", "case-acts", "collected",   # AD-8: and of Investigate
                           "operators", "operator-codes"), 0)   # AG-7: and of the provider's page
    for chosen, width in re.findall(r"\n(\.own\.[^{]*)\{ width: ([0-9.]+)rem; \}", part):
        for one in chosen.split(","):
            fixed[re.match(r"\s*\.own\.([a-z-]+) th", one).group(1)] += float(width)
    assert all(0 < width < block - 15 for width in fixed.values()), fixed   # what is left for the longest
    assert block - fixed["interfaces"] - 1.6 > 39 * 0.6 * 0.9 * 0.94   # the longest address, whole on its line
    assert ".part .whole { white-space: nowrap; }" in part and ".part time { display: inline-block; }" in part
    assert "text-overflow" not in part and "overflow: hidden" not in part   # nothing is cut
    assert '<span class="whole">2001:db8::10</span>' in text and '<dd class="mono whole">192.0.2.9</dd>' in text
    assert "<script" not in text and " style=" not in text and "://" not in body(text)


# --- ADR-0029 U-6: what the review of this page carried ---

NOTICES = {"made": 3, "policy": 1, "nobody": 0, "since": "2026-11-28T10:00:00.000Z", "before": 0, "road": None}


def test_a_place_not_protected_a_notice_to_nobody_and_the_newest_lines_alarms_stand_in_the_head(alpha):
    """Each from its own cause, and none where it is not; the alarms are the newest lines', whatever place of
    them the page shows, and "Alerts" says them above lines that hold them."""
    s, tenant = alpha["store"], alpha["tenant"]
    bare = {"label": "p-1", "state": "not protected", "why": "a why", "cut": False}
    kept = {"label": "p-0", "state": "watched", "why": None, "cut": False}
    for name, places, nobody, wanted in (
            ("a.example", [kept], 0, None),
            ("b.example", [kept, bare], 0, [("1 place not protected, as it said", "#cannot-see")]),
            ("c.example", [bare, dict(bare, label="p-2")], 1, [
                ("2 places not protected, as it said", "#cannot-see"),
                ("1 finding told to nobody", "#machine")])):
        heard(alpha, name, said=takes(), places=dict(WHOLE, places=places),
              notices=dict(NOTICES, nobody=nobody))
        assert standing(opened(alpha, name)) == wanted, name
    heard(alpha, places=WHOLE)
    send(s, tenant, NAME, "sent-1", chained("run-1", ["finding", "hole", "finding"]))
    text = opened(alpha)
    assert standing(text) == [("3 alarms among its newest lines", "#lines")]
    alerts = said(section(text, "alerts").split("</h2>")[1])
    assert alerts == words.SERVER_FINDINGS_NONE + " Alarm 3 alarms among its newest lines"   # both, or neither
    assert '<a href="#lines">3 alarms among its newest lines</a>' in section(text, "alerts")
    past = opened(alpha, before=1)   # a place past them all: they are the newest lines' still
    assert standing(past) == standing(text) and words.LINES_NONE_OLDER in html.unescape(past)
    heard(alpha, "d.example", places=WHOLE)   # none: no line of it, and no nought
    assert "among its newest lines" not in opened(alpha, "d.example")


def test_the_server_s_findings_cut_at_what_a_page_shows_say_so(alpha, monkeypatch):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    monkeypatch.setattr(web, "PAGE", 2)
    heard(alpha, places=WHOLE)
    for n in range(2):
        s.gap_add(tenant, NAME, "gap-%d" % n, at())
    assert "The newest 2 of" not in opened(alpha)   # as many as are shown: nothing is cut
    s.gap_add(tenant, NAME, "gap-2", at())
    part = section(opened(alpha), "alerts")
    assert escaped(words.server_cut(2)) in part and '<a href="/findings">' in part
    assert "gap-0" not in part and "gap-1" in part and "gap-2" in part


def test_the_notice_the_move_gives_stands_in_sight_and_a_refused_act_s_part_is_open_on_its_answer(alpha):
    """S-2, U-3: J-2 holds over R-3."""
    s, tenant, c, at = alpha["store"], alpha["tenant"], alpha["client"], alpha["clock"]
    s.group_add(tenant, LAB, "lab", at(), WHO)
    s.policy_add(tenant, LAB, 1, policy.canonical(dict(policy.empty(), places=[
        {"label": "p-0", "names_leave": False, "path": "/srv/p-0", "system": "linux"}])), at(), WHO)
    heard(alpha)   # its agent says nothing of its places
    head = at_once(opened(alpha))
    notice = '<p class="notice alarm">%s</p>' % escaped(words.move_unsaid_says(["lab"]))
    assert notice in head and notice not in "".join(re.findall(r"<details.*?</details>", head, re.S))
    here = "/endpoint?name=" + NAME
    refused = c.post(here, data={"form": form_of(c.get(here)), "act": "move", "group": LAB, "mine": "not it"})
    assert refused.status_code == 403
    assert re.findall(r"<details class=\"opens\"[^>]*>", refused.text) == ['<details class="opens" open>']
    done = c.post(here, data={"form": form_of(c.get(here)), "act": "move", "group": LAB, "mine": PASSWORD})
    assert done.status_code == 200 and '<details class="opens" open>' not in done.text


def test_a_mark_of_direction_in_what_an_endpoint_sent_moves_nothing_beside_it(alpha):
    """A text with a character that can turn a line stands in an element of its own, which the stylesheet sets
    as a line of its own; the text is as it came; one with none stands as it did."""
    turned, letters = "\u202ea why\u2069", chr(0x639) + chr(0x642) + chr(0x62F)
    heard(alpha, blind=[turned], places=dict(WHOLE, places=[
        {"label": letters, "state": "not protected", "why": turned, "cut": True}]))
    send(alpha["store"], alpha["tenant"], NAME, "sent-1", chained("run-1", ["finding"] * 2, said={
        0: {"summary": turned, "severity": "high\u202e"}, 1: {"summary": "a plain one", "severity": "high "}}))
    text = opened(alpha)
    apart = '<bdi class="sent">%s</bdi>'
    assert apart % letters + "</td>" in text and "<li>%s</li>" % (apart % turned) in text
    assert '%s %s</td>' % (apart % turned, words.POLICY_WHY_CUT) in text   # the reason's cut, beside it
    why = escaped(' (%s)' % words.SEVERITY_UNSEEN)
    assert '<dd class="as-came">&#34;%s&#34;%s</dd>' % (apart % "high\u202e", why) in text
    assert '<dd class="as-came">&#34;high &#34;%s</dd>' % why in text   # no mark: as it was
    assert '<td data-label="What happened">a plain one' in text
    assert re.search(r"\n\.sent \{ display: inline-block; max-width: 100%;", css())
    assert web.sent_shown("a b <c>") == "a b <c>" and web.sent_shown(None) is None
    assert web.sent_shown(letters + "<b>").__html__() == apart % (letters + "&lt;b&gt;")


def test_a_character_that_shows_is_judged_as_showing_though_it_is_a_mark_of_format():
    for shown_ in (0x600, 0x605, 0x6DD, 0x70F, 0x8E2, 0x110BD, 0x110CD):
        assert web.shows(chr(shown_)) and web.label_of(chr(shown_)) == chr(shown_), hex(shown_)
        assert web.summary_of({"summary": chr(shown_)}) == chr(shown_)
    for not_shown in (0x200B, 0x200E, 0x202E, 0x2066, 0xFEFF, 0x61C, 0x13430, 0x1D173, 0xE0001):
        assert not web.shows(chr(not_shown)), hex(not_shown)
    assert "a space at an end, two spaces together" in words.ALERTS_FILTERS_SAID


# --- rule 11 ---

def test_a_second_customer_s_endpoint_is_not_opened_by_the_first_nor_anything_of_it_shown(alpha):
    s, one, at = alpha["store"], alpha["tenant"], alpha["clock"]
    two = store.new_tenant_id()
    s.tenant_add(two, "Beta organisation", at())
    add_account(s, two, "beta-admin", "administrator")
    b = client(alpha["app"])
    assert sign_in(b, "Beta organisation", "beta-admin").status_code == 303
    for tenant, name in ((one, "alpha"), (two, "beta")):
        s.group_add(tenant, LAB, name + "-group", at(), WHO)
        for endpoint in ("same.example", name + ".example"):
            heard(alpha, endpoint, tenant=tenant, blind=[name + "-blind"], file=name + "-file",
                  identity=test_identity.said(host=name + "-host"), places={"more": 0, "other": 0, "places": [
                      {"label": name + "-place", "state": "watched", "why": None, "cut": False}]})
            s.endpoint_move(tenant, endpoint, LAB, at(), WHO)
            s.gap_add(tenant, endpoint, name + "-gap", at())
            run = "%s-%s" % (name, endpoint.split(".")[0])
            send(s, tenant, endpoint, "sent-" + run, chained(run, ["finding"] * 2, said={
                n: {"summary": "%s-line-%d" % (name, n)} for n in range(2)}))
    for c, own, other in ((alpha["client"], "alpha", "beta"), (b, "beta", "alpha")):
        for place in ("", "&before=2", "&before=99", "&runs=1", "#lines"):
            page = c.get("/endpoint?name=same.example" + place)
            assert page.status_code == 200 and own + "-host" in page.text, (own, place)
            assert other + "-" not in page.text, (own, place)
        assert c.get("/endpoint?name=%s.example" % own).status_code == 200
        for place in ("", "&before=1", "&runs=0", "#lines"):
            refused = c.get("/endpoint?name=%s.example%s" % (other, place))
            assert refused.status_code == 404 and other not in refused.text, (own, place)
        token = form_of(c.get("/endpoint?name=same.example"))
        for data in ({}, {"act": "move", "group": LAB, "mine": PASSWORD}):
            assert c.post("/endpoint?name=%s.example" % other, data=dict(data, form=token)).status_code == 404
