"""ADR-0029 Amendment U (P15.7), U-4, U-5 and U-7: Groups and policies. The list - a group in a row, with its
endpoints as the link to their list, its policy's word and what its endpoints say of it, counted by the read
the Endpoints list makes, and said as not read where it was not; making a group, one closed part. A group's
page - its head and each alarm that stands for it, from its own cause; its sections in the order they are
used, each older word still on the page; its endpoints in the Endpoints list's own row; each act a closed
part of its own section, holding the fields it had, open on the answer that refuses it, and no alarm inside
one. And a second customer's group neither opened nor changed by the first (rule 11). On SQLite and on each
database that RAQIB2_TEST_DATABASES names. How the pages look is judged by no test."""

import html
import logging
import re

import pytest

import server_fixtures as fx
from raqib2.server import policy, store, web, words
from test_console_frame import about, between, body, css
from test_endpoint_page import WHO, alpha, heard, takes, url  # noqa: F401
from test_endpoints_list import rows_of
from test_overview import VERDICT, said
from test_server_web import (PASSWORD, add_account, client, clock, escaped, fast_digests,  # noqa: F401
                             form_of, sign_in)

LAB, HELD, GONE = "ab" * 16, "cd" * 16, "ef" * 16
PLACE = {"label": "deeds", "names_leave": False, "path": "/srv/deeds", "system": "linux"}
RULE = {"id": "MY-OLD", "title": "", "when": "program", "values": ["vagrant"], "severity": "high",
        "fires": "vagrant", "quiet": "ls"}
SECTIONS = [("endpoints", "Endpoints"), ("policy", "Policy"), ("places", "Protected places"),
            ("notices", "Notices"), ("remove", "Remove the group")]   # U-5
WATCHED = {"places": [{"label": "deeds", "state": "watched", "why": None, "cut": False}], "more": 0, "other": 0}
UNSAID = {"places": [], "more": 0, "other": 0}


ENDS = ["reason", "mine", "code"]   # of every act's fields, the last


def group_at(gid):
    return "/group?id=" + gid


def document(**more):
    return policy.canonical(policy.form(dict(policy.empty(), **more)))


def judging(alpha, tmp_path):
    """The console's own closed folder: on a database server a policy is judged there (K-8 q-2), and a console
    that was given none makes no policy."""
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    alpha["app"].console.state = str(state)


def section(text, key):
    return between(text, '<section class="part%s" id="%s" aria-labelledby="%s-head">' % (
        " apart" if key == "remove" else "", key, key), "</section>")


def head(text):
    return between(text, '<section class="at-once" aria-labelledby="name">', "</section>")


def standing(text):
    """The alarms of the head: [(the mark's word, the line, where it leads)]; None where no such part is."""
    if 'class="standing"' not in text:
        return None
    return [(said(mark), html.unescape(line), to) for mark, to, line in re.findall(
        r'<li>(<span title.*?</span></span>) <a class="tone-[a-z]+" href="([^"]*)">([^<]*)</a></li>',
        head(text))]


def acts(part):
    """The acts of a part of the page: [(its mark, whether it is open, its head, its fields, its text)]."""
    return [(act, bool(open_), html.unescape(summary), re.findall(
        r'<(?:input|select)[^>]*? name="([a-z]+)"', text), text) for act, open_, summary, text in re.findall(
            r'<details class="opens" id="act-([a-z-]+)"( open)?>\n<summary>([^<]*)</summary>(.*?)</details>',
            part, re.S)]


def groups(text):
    """The rows of the list: {name: (its cells in sight, its "More", its markup)}."""
    table = between(text, '<table class="fleet own groups" aria-labelledby="list">', "</table>")
    heads = [html.unescape(h) for h in re.findall(r"<th [^>]*>([^<]*)</th>", table)]
    assert heads == ["Group", "Endpoints", "Policy in force", "What its endpoints say of it"]
    rows = {}
    for row in re.findall(r"<tr>\n.*?</tr>", table, re.S):
        shown = re.sub(r"<details.*?</details>", "", row, flags=re.S)
        cells = re.findall(r'<td data-label="([^"]*)">(.*?)</td>', shown, re.S)
        assert [name for name, _cell in cells] == heads
        rows[said(cells[0][1])] = ([said(cell) for _name, cell in cells], {
            said(dt): said(dd) for dt, dd in re.findall(r"<dt[^>]*>(.*?)</dt><dd>(.*?)</dd>", row, re.S)}, row)
    return rows


def stocked(alpha):  # noqa: F811
    """`all` with endpoints that stand each way with its second policy; a group of none; one with a policy."""
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    first = s.policy_add(tenant, store.ALL, 1, document(), at(), WHO)["word"]
    second = document(places=[PLACE], added=[RULE], overlay={"NET-TOOL": {"status": "off"}})
    word = s.policy_add(tenant, store.ALL, 2, second, at(), WHO, reason="a made-up reason",
                        offs={"NET-TOOL": "too loud <b>"})["word"]
    s.group_add(tenant, LAB, "lab <b>", at(), WHO)
    s.group_add(tenant, HELD, "held", at(), WHO)
    s.policy_add(tenant, HELD, 1, document(), at(), WHO)
    heard(alpha, "a-held.example", policy_=word, said=takes(), places=WATCHED)
    heard(alpha, "b-behind.example", policy_=first, said=takes(), places=UNSAID)
    heard(alpha, "c-refused.example", policy_=first, places=UNSAID, said=takes(
        refused={"policy": word, "why": "its engine says no", "cut": False}))
    heard(alpha, "d-older.example")   # its agent says nothing of policies
    heard(alpha, "e-kept.example", policy_=word, places=WATCHED, said=takes(
        refused={"policy": first, "why": "it said no before", "cut": False}))
    return first, word


# --- U-4: the list ---

def test_a_row_is_a_group_with_its_endpoints_its_policy_and_what_they_say_of_it(alpha):  # noqa: F811
    _first, word = stocked(alpha)
    c = alpha["client"]
    text = c.get("/groups").text
    assert between(text, '<h2 id="list">', "</h2>") == "Groups, 3"
    rows = groups(text)
    assert list(rows) == ["all", "held", "lab <b>"]
    cells, more, row = rows["all"]
    assert cells[1:] == ["5", word + " 0 s ago", "1 refused it 1 out of date 1 report none 2 up to date"]
    assert '<a href="%s">all</a>' % group_at(store.ALL) in row
    assert '<a href="/fleet?group=%s">5</a>' % store.ALL in row
    for state in ("refused", "behind", "none", "held"):   # each with its mark, and the exact word one step away
        assert '<span title="%s"><span class="state state-%s">' % (words.STATES[state], state) in row, state
    assert list(more) == ["In force since", "Group made", "Group made by"]
    assert more["In force since"] == "2026-11-28 10:00:00 +00:00" and more["Group made by"] == "-"
    cells, more, row = rows["lab <b>"]
    assert cells[1:] == ["0", "none", words.GROUPS_SAID_NONE]
    assert more["In force since"] == words.GROUP_POLICY_NEVER and more["Group made by"] == "an-admin"
    assert "lab <b>" not in text and 'title="%s"' % words.GROUP_NAME in text   # the older head is the title
    # the numbers are the Endpoints list's own, by the addresses they lead to
    fleet = rows_of(c.get("/fleet?group=" + store.ALL).text)
    assert len(fleet) == 5 and [said(r["cells"]["Policy"]).split(" Alarm")[0] for r in fleet.values()].count(
        "Up to date") == 2
    (behind,) = re.findall(r'<a href="(/fleet\?show=behind[^"]*)">', text)
    assert list(rows_of(c.get(html.unescape(behind)).text)) == ["b-behind.example"]
    assert not VERDICT.search(said(body(text)))
    for fixed in ("GROUPS_INTRO", "POLICY_STATES_SAID"):
        assert escaped(getattr(words, fixed)) in about(text)


def test_one_that_says_its_rules_are_not_the_policy_s_is_counted_apart_and_never_up_to_date(
        alpha):  # noqa: F811
    first, word = stocked(alpha)
    for name, why in (("f-changed.example", store.NOT_POLICY_SAID),
                      ("g-changed.example", store.NOT_POLICY_BEFORE)):
        heard(alpha, name, policy_=word, places=WATCHED, said=takes(
            refused={"policy": word, "why": why + "a <made-up> why", "cut": False}))
    c, all_ = alpha["client"], group_at(store.ALL)
    for path in ("/groups", all_, "/fleet"):
        assert c.get(path).status_code == 200
    cells, _more, row = groups(c.get("/groups").text)["all"]   # V-4: first, the alarm's mark; e-kept as before
    assert cells[3] == ("2 say its rules in force are not the policy's 1 refused it 1 out of date "
                        "1 report none 2 up to date")
    assert '<span title="%s"><span class="state state-alarm">2 say its rules' % words.STATES["alarm"] in row
    assert ("Alarm", words.group_refused(4), "#endpoints") in standing(c.get(all_).text)
    alpha["store"].endpoint_move(alpha["tenant"], "g-changed.example", HELD, alpha["clock"](), WHO)
    rows = groups(c.get("/groups").text)   # one alone; and W-3: apart whatever word it holds, not out of date
    assert rows["all"][0][3].startswith("1 says its rules in force are not the policy's 1 refused it")
    assert rows["held"][0][3] == "1 says its rules in force are not the policy's"
    heard(alpha, "h-older.example", policy_=first, said=takes(   # an older word; and one that names it refused
        refused={"policy": word, "why": store.NOT_POLICY_SAID + "a why", "cut": False}))
    heard(alpha, "i-other.example", policy_=first, said=takes(
        refused={"policy": first, "why": store.NOT_POLICY_BEFORE + "a why", "cut": False}))
    assert groups(c.get("/groups").text)["all"][0][3] == (
        "3 say its rules in force are not the policy's 1 refused it 1 out of date 1 report none 2 up to date")
    glance = said(between(c.get("/overview").text, '<p class="policies">', "</p>"))   # and on the Overview
    assert glance == ("Policy: 4 say its rules in force are not the policy's, 2 up to date, 1 out of date, "
                      "1 refused it, 1 report none.")


def test_making_a_group_is_one_closed_part_at_the_head_open_on_the_answer_that_refuses_it(alpha):  # noqa: F811
    c = alpha["client"]
    text = c.get("/groups").text
    part = between(text, '<div class="acts">', "</div>\n<div class=\"fleet-list\">")
    assert part.count("<details") == 1 and '<details class="opens">\n<summary>Make a group</summary>' in part
    assert re.findall(r'<input[^>]*? name="([a-z]+)"', part) == ["form", "act", "name"] + ENDS
    assert text.index('id="list"') < text.index(part) < text.index("<table")
    form = {"form": form_of(c.get("/groups")), "act": "make", "name": "lab"}
    refused = c.post("/groups", data=dict(form, mine="not it"))
    assert refused.status_code == 403 and '<details class="opens" open>\n<summary>Make a group' in refused.text
    answer = '<p class="notice %s answer" role="status">%s</p>'
    assert answer % ("alarm", escaped(words.OWN_PASSWORD_WRONG)) in refused.text
    done = c.post("/groups", data=dict(form, mine=PASSWORD))
    assert done.status_code == 200 and answer % ("calm", escaped(words.group_made("lab"))) in done.text
    assert '<details class="opens" open>' not in done.text and "lab" in groups(done.text)
    for rule in (r"\.answer\.calm:before \{ border-radius: 50%; background: var\(--seen\)",   # its mark
                 r"\.answer\.alarm:before \{ background: var\(--alarm\); clip-path"):
        assert re.search(rule, css()), rule
    for role in ("analyst", "auditor"):
        add_account(alpha["store"], alpha["tenant"], "alpha-" + role, role)
        other = client(alpha["app"])
        assert sign_in(other, "Alpha organisation", "alpha-" + role).status_code == 303
        page = other.get("/groups").text
        assert "<form" not in body(page) and escaped(words.GROUPS_READ_ONLY) in page and groups(page), role


def test_what_the_endpoints_say_that_could_not_be_read_is_said_and_a_busy_store_ends_the_page(
        alpha, monkeypatch, caplog):  # noqa: F811
    stocked(alpha)
    caplog.set_level(logging.INFO, logger="raqib2.server.web")

    def failing(exc):
        def read(self, *_given, **_named):
            raise exc
        for held in (store.Store, store.Directory):
            if "places_overview" in vars(held):
                monkeypatch.setattr(held, "places_overview", read)
    failing(store.StoreError("a failure of Alpha organisation"))
    for _ in range(2):
        text = alpha["client"].get("/groups").text
        assert escaped(words.GROUPS_SAY_UNREAD) in body(text)
        assert {cells[3] for cells, _more, _row in groups(text).values()} == {words.NOT_READ}   # never nought
    lines = [r.getMessage() for r in caplog.records if r.getMessage() == words.LOG_GROUPS_UNREAD % "StoreError"]
    assert len(lines) == 1 and "Alpha" not in lines[0]
    failing(store.Busy(store.BUSY_SAID))
    busy = alpha["client"].get("/groups")
    assert busy.status_code == 503 and escaped(words.STORE_BUSY) in busy.text


# --- U-5: a group's page ---

def test_the_head_says_the_group_its_endpoints_and_the_word_in_force_and_each_alarm_from_its_cause(
        alpha):  # noqa: F811
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    _first, word = stocked(alpha)
    s.take(tenant, "a-held.example", b'{"no event of a run": 1}', at())
    at.t += 125
    c = alpha["client"]
    text = c.get(group_at(store.ALL)).text
    glance = between(head(text), '<dl class="glance-row">', "</dl>")
    assert [said(part) for part in re.findall(r"<div>(.*?)</div>", glance, re.S)] == [
        "Endpoints 5", "Policy in force " + word, "In force since 2 min ago 2026-11-28 10:00:00 +00:00"]
    assert '<a href="/fleet?group=%s"' % store.ALL in glance
    assert body(text).lstrip().startswith('<section class="at-once"')
    assert standing(text) == [
        ("Alarm", words.group_refused(2), "#endpoints"),
        ("Record broken", "1 endpoint of this group has a broken record", "#endpoints"),
        ("Places not watched", words.group_unwatched(3, 5), "#endpoints")]
    heard(alpha, "f-quiet.example", beat=20, policy_=word, said=takes(), places=WATCHED)
    at.t += 125
    assert ("Silent", "1 endpoint of this group is silent", "#endpoints") in standing(
        c.get(group_at(store.ALL)).text)
    strange = policy.canonical(dict(policy.empty(), overlay={"NO-SUCH": {"status": "off"}}))
    s.policy_add(tenant, HELD, 2, strange, at(), WHO)
    held = c.get(group_at(HELD)).text
    assert standing(held) == [("Alarm", "1 entry of its policy names no rule this console knows", "#policy")]
    assert "NO-SUCH" in said(section(held, "policy"))   # and there it is said whole
    lab = c.get(group_at(LAB)).text   # none stands: nothing is said there, and no word of calm
    assert standing(lab) is None and not VERDICT.search(said(lab.split("<body>")[1]))
    assert said(head(lab)).startswith(
        "lab <b> Endpoints 0 Policy in force none In force since no policy was made")


OLDER = """ENDPOINT FACTOR_ASKED FORM_FIRES FORM_ID FORM_QUIET FORM_SEVERITY FORM_TITLE FORM_VALUES
FORM_WHEN GROUP_ENDPOINTS GROUP_MEMBERS GROUP_POLICY GROUP_POLICY_MADE HEARD_STATE KIND LABELS_MARKS_SAYS
MAKER NOTICES_LESS_SAYS NOTICES_LEVEL NOTICES_PLACES NOTICES_SAYS NOTICES_SET NOTICES_SET_DO OWN_PASSWORD
PLACES_COLUMN PLACES_COUNTS_SAID PLACES_TITLE PLACE_ADD PLACE_ADD_DID PLACE_CHANGE PLACE_CHANGE_DID
PLACE_COST_SAYS PLACE_LABEL PLACE_LABEL_CHANGE_SAYS PLACE_NAMES PLACE_NAMES_KEPT PLACE_NAMES_LEAVE
PLACE_NAMES_SAYS PLACE_PATH PLACE_REMOVE PLACE_REMOVE_DID PLACE_SYSTEM PLACE_SYSTEMS_SAYS PLACE_WATCHED_SAYS
PLACE_WHICH PLACE_WINDOWS_SAYS POLICY_ADD POLICY_ADDED POLICY_ADD_DO POLICY_ADD_SAYS POLICY_BACK_DID
POLICY_BEAT POLICY_BEAT_OWN POLICY_CATALOG POLICY_COPY POLICY_COPY_DO POLICY_COPY_TO POLICY_DOCUMENT
POLICY_FIXED POLICY_FROM POLICY_HISTORY POLICY_KIND POLICY_LAST_SAID POLICY_OFF POLICY_REASON_GIVEN
POLICY_REFUSAL POLICY_REMOVE_RULE POLICY_REMOVE_RULE_DO POLICY_RULE POLICY_RULE_OFF POLICY_RULE_ON
POLICY_SET_BEAT POLICY_SET_BEAT_DO POLICY_STATE POLICY_STATES_SAID POLICY_STATUS POLICY_SWITCH
POLICY_SWITCH_DO POLICY_SWITCH_OFF POLICY_SWITCH_ON POLICY_THRESHOLD POLICY_THRESHOLDS POLICY_THRESHOLD_DO
POLICY_THRESHOLD_NAME POLICY_THRESHOLD_VALUE POLICY_WORD REASON REASON_FIELD SEVERITY""".split()


def test_the_links_lead_to_the_sections_in_the_order_they_are_used_and_no_word_is_lost(alpha):  # noqa: F811
    _first, word = stocked(alpha)
    text = alpha["client"].get(group_at(store.ALL)).text
    links = between(text, '<nav class="links" aria-label="%s">' % words.SECTIONS_SAID, "</nav>")
    unsaid = rows_of(text, "fleet members")["d-older.example"]["cells"]["Cannot see"]   # V-7
    assert unsaid.endswith(words.PLACES_UNSAID_SHOWN)
    assert re.findall(r'<a href="#([^"]*)">([^<]*)</a>', links) == SECTIONS == list(words.GROUP_SECTIONS)
    assert re.findall(r'<section class="part[a-z ]*" id="([^"]*)"', text) == [key for key, _head in SECTIONS]
    assert re.findall(r'<h2 id="([a-z]*)-head"[^>]*>([^<]*)</h2>', text) == SECTIONS
    ids = re.findall(r' id="([^"]*)"', text)
    assert len(ids) == len(set(ids)) and 'class="card"' not in text and "<script" not in text
    whole = html.unescape(text)
    for older in OLDER:
        assert getattr(words, older) in whole, older
    for fixed in ("POLICY_STATES_SAID", "PLACES_COUNTS_SAID", "PLACE_WATCHED_SAYS", "PLACE_NAMES_SAYS",
                  "PLACE_COST_SAYS", "PLACE_WINDOWS_SAYS", "PLACE_SYSTEMS_SAYS"):   # A-6: alike for all
        line = escaped(getattr(words, fixed))
        assert line in about(text) and line not in body(text), fixed
    policy_ = said(section(text, "policy"))
    for one in (word, "2026-11-28 10:00:00 +00:00", "an-admin", "a made-up reason", "NET-TOOL too loud <b>",
                "MY-OLD", "vagrant", "The engine's rules: 18 on, 1 off", '"path":"/srv/deeds"', "a change"):
        assert one in policy_, one
    assert "deeds Linux /srv/deeds kept on the machine" in said(section(text, "places"))
    assert words.notices_said(policy.setting_of(policy.empty())) in said(section(text, "notices"))
    shown = section(text, "policy").split("<h3>Change the policy</h3>")[0]   # what is off and why: in sight
    assert "too loud" in re.sub(r"<details.*?</details>", "", shown, flags=re.S)


def test_a_section_with_nothing_in_it_is_one_line_that_says_why(alpha):  # noqa: F811
    stocked(alpha)
    text = alpha["client"].get(group_at(LAB)).text
    for key, lines in (("endpoints", [words.GROUP_MEMBERS_NONE]), ("places", [words.PLACES_NONE]),
                       ("policy", [words.POLICY_NONE, words.POLICY_OFF_NONE, words.POLICY_ADDED_NONE,
                                   words.POLICY_HISTORY_NONE])):
        part = section(text, key)
        for line in lines:
            assert re.search(r"<p>%s" % re.escape(escaped(line)), part), line
        assert "<table" not in re.sub(r"<details.*?</details>", "", part, flags=re.S), key
    for gid, why in ((store.ALL, words.GROUP_ALL_SAYS), (LAB, words.GROUP_REMOVE_LAST)):
        assert escaped(why) in section(alpha["client"].get(group_at(gid)).text, "remove")
    alpha["store"].endpoint_move(alpha["tenant"], "a-held.example", LAB, alpha["clock"](), WHO)
    kept = section(alpha["client"].get(group_at(LAB)).text, "remove")
    assert said(kept) == "Remove the group The group holds 1 endpoint: it is removed only when it holds none."


def test_each_act_is_a_closed_part_of_its_own_section_with_the_fields_it_had(alpha):  # noqa: F811
    s, tenant, c, at = alpha["store"], alpha["tenant"], alpha["client"], alpha["clock"]
    stocked(alpha)
    heard(alpha, "g-says-nothing.example")
    s.endpoint_move(tenant, "g-says-nothing.example", HELD, at(), WHO)
    text = c.get(group_at(store.ALL)).text
    fields = {key: [(act, more[2:]) for act, open_, _head, more, _text in acts(section(text, key))]
              for key, _head in SECTIONS}
    assert fields == {
        "endpoints": [], "remove": [], "notices": [("notices", ["level", "places"] + ENDS)],
        "places": [("place-add", ["label", "system", "path", "names"] + ENDS),
                   ("place-change", ["place", "path", "names"] + ENDS), ("place-remove", ["place"] + ENDS)],
        "policy": [("switch", ["rule", "status"] + ENDS), ("threshold", ["rule", "name", "value"] + ENDS),
                   ("add", ["id", "title", "when", "values", "severity", "fires", "quiet"] + ENDS),
                   ("remove-rule", ["rule"] + ENDS), ("beat", ["beat"] + ENDS), ("back", ["number"] + ENDS),
                   ("copy", ["group"] + ENDS)]}
    assert acts(head(text)) == []   # `all` keeps its name
    lab = c.get(group_at(LAB)).text
    apart = acts(head(lab)) + acts(section(lab, "remove"))
    assert [(act, more) for act, _open, _head, more, _text in apart] == [
        ("rename", ["form", "act", "name"] + ENDS), ("remove", ["form", "act"] + ENDS)]
    assert " open>" not in between(text, '<main aria-labelledby="title">', "</main>")   # closed, each
    held = c.get(group_at(HELD)).text   # J-2, S-2: the notice an act gives is no part of what is closed
    notice = '<p class="notice alarm">%s</p>' % escaped(words.places_first_says(1))
    assert notice in re.sub(r"<details.*?</details>", "", section(held, "places"), flags=re.S)
    for page in (text, held, lab):
        for closed in re.findall(r"<details.*?</details>", body(page), re.S):
            assert 'class="notice alarm"' not in closed
    for role in ("analyst", "auditor"):
        add_account(s, tenant, "alpha-" + role, role)
        other = client(alpha["app"])
        assert sign_in(other, "Alpha organisation", "alpha-" + role).status_code == 303
        page = other.get(group_at(LAB))
        assert "<form" not in body(page.text) and escaped(words.GROUPS_READ_ONLY) in head(page.text), role
        assert [key for key, _head in SECTIONS if section(page.text, key)] == [key for key, _head in SECTIONS]


def test_a_refused_act_is_said_at_the_head_and_its_own_part_alone_is_open(alpha):  # noqa: F811
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    stocked(alpha)
    here = group_at(store.ALL)
    for given, status, line in (
            ({"act": "place-remove", "place": "linux:deeds", "mine": "not it"}, 403, words.OWN_PASSWORD_WRONG),
            ({"act": "place-remove", "place": "linux:deeds", "mine": PASSWORD}, 400, words.POLICY_REFUSED)):
        got = c.post(here, data=dict(given, form=form_of(c.get(here))))
        assert got.status_code == status
        before, rest = got.text.split('<section class="at-once"', 1)
        assert '<p class="notice alarm answer" role="status">%s</p>' % escaped(line) in before, line
        assert '<a href="#act-place-remove">%s</a>' % words.FORM_AGAIN in before
        assert re.findall(r'<details class="opens"[^>]* open>', rest) == [
            '<details class="opens" id="act-place-remove" open>']
    assert escaped(words.policy_reason_needed(['the protected place "deeds" (linux)']))[:20] in before
    s.group_add(tenant, GONE, "gone", alpha["clock"](), WHO)
    heard(alpha, "g-says-nothing.example")
    s.endpoint_move(tenant, "g-says-nothing.example", GONE, alpha["clock"](), WHO)
    asked = c.post(group_at(GONE), data={
        "form": form_of(c.get(here)), "act": "place-add", "label": "contracts", "system": "linux",
        "path": "/srv/contracts", "names": "kept", "reason": "a trial", "mine": PASSWORD})
    assert asked.status_code == 409
    before = asked.text.split('<section class="at-once"', 1)[0]   # the confirmation: in sight, before all else
    part = between(before, '<section class="asked" aria-labelledby="asked">', "</section>")
    assert 'name="confirm"' in part and 'value="a trial"' in part and "<details" not in part
    assert '<details class="opens" id="act-place-add">' in asked.text   # one form to fill, and no second


def test_its_endpoints_stand_in_the_list_s_own_order_a_page_at_a_time(alpha, monkeypatch):  # noqa: F811
    monkeypatch.setattr(web, "PAGE", 2)
    c, at = alpha["client"], alpha["clock"]
    heard(alpha, "z-quiet.example", beat=20)
    at.t += 125
    for name in ("a.example", "b.example", "c.example", "d <e>&.example"):
        heard(alpha, name)
    seen, to = [], group_at(store.ALL)
    while to:
        text = c.get(to).text
        part = section(text, "endpoints")
        seen.append(list(rows_of(text, "fleet members")))
        assert ('>%s</a>' % words.GROUP_FIRST in part) == (len(seen) > 1)
        to = html.unescape((re.findall(r'<a href="([^"]*)">%s</a>' % words.NEXT, part) or [""])[0])
        assert not to or to.startswith(group_at(store.ALL) + "&among=") and to.endswith("#endpoints")
    assert seen == [["z-quiet.example", "a.example"], ["b.example", "c.example"], ["d <e>&.example"]]
    assert standing(text) == [("Silent", "1 endpoint of this group is silent", "#endpoints")]   # whatever page
    past = section(c.get(group_at(store.ALL) + "&among=rest&after=zz").text, "endpoints")
    assert escaped(words.GROUP_MEMBERS_PAST) in past and words.GROUP_MEMBERS_NONE not in past
    for odd in ("&among=made-up&after=a", "&after=a.example"):   # no place in the order: from its start
        assert list(rows_of(c.get(group_at(store.ALL) + odd).text, "fleet members")) == seen[0]


def test_its_history_is_paged_in_its_own_part_which_is_open_there(alpha, monkeypatch):  # noqa: F811
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    monkeypatch.setattr(web, "PAGE", 2)
    held = [s.policy_add(tenant, store.ALL, n, document(), at(), WHO)["word"] for n in (1, 2, 3)]
    first = alpha["client"].get(group_at(store.ALL)).text
    (older,) = re.findall(r'<a href="([^"]*)">%s</a>' % words.OLDER, section(first, "policy"))
    assert html.unescape(older) == group_at(store.ALL) + "&before=2#history"
    assert '<details class="opens" id="history">' in first
    text = alpha["client"].get(html.unescape(older)).text
    table = between(text, '<details class="opens" id="history" open>', "</table>")
    assert held[0] in table and held[1] not in table
    past = section(alpha["client"].get(group_at(store.ALL) + "&before=1").text, "policy")
    assert escaped(words.POLICY_HISTORY_PAST) in past and escaped(words.POLICY_HISTORY_NONE) not in past


def test_a_copy_names_the_group_whose_policy_is_replaced_beside_its_button_and_in_its_confirmation(
        alpha, tmp_path):  # noqa: F811
    judging(alpha, tmp_path)
    s, tenant, c, at = alpha["store"], alpha["tenant"], alpha["client"], alpha["clock"]
    _first, word = stocked(alpha)
    here = group_at(store.ALL)
    text = c.get(here).text
    part = section(text, "policy")
    before, copying = part.split("<h3>%s</h3>" % escaped(words.GROUP_COPY))
    changing = before.split("<h3>%s</h3>" % words.GROUP_CHANGE)[1]   # V-3: the line stands over these alone
    assert escaped(words.GROUP_CHANGE_SAYS) in changing and [act for act, *_rest in acts(changing)] == [
        "switch", "threshold", "add", "remove-rule", "beat", "back"]
    assert [act for act, *_rest in acts(copying)] == ["copy"]
    assert escaped(words.GROUP_CHANGE_SAYS) not in copying
    does = '<div class="does"><p>%s</p><button type="submit">%s</button></div>'
    others = [g for g in s.group_list(tenant) if g["id"] != store.ALL]
    assert len(others) == 2
    assert does % (escaped(words.group_copies("all", others)), words.POLICY_COPY_DO) in copying
    assert "group chosen here is replaced" in words.group_copies("all", others)
    s.group_remove(tenant, LAB, at(), WHO)   # one other is left: it is that one, by its name
    copying = section(c.get(here).text, "policy").split("<h3>%s</h3>" % escaped(words.GROUP_COPY))[1]
    assert escaped('The policy of the group "held" is replaced') in copying
    s.group_add(tenant, GONE, "not <said>", at(), WHO)
    heard(alpha, "g-says-nothing.example")
    s.endpoint_move(tenant, "g-says-nothing.example", GONE, at(), WHO)
    given = {"act": "copy", "group": GONE, "reason": "a trial", "mine": PASSWORD}
    asked = c.post(here, data=dict(given, form=form_of(c.get(here))))
    assert asked.status_code == 409 and s.policy(tenant, GONE) is None
    part = between(asked.text, '<section class="asked" aria-labelledby="asked">', "</section>")
    assert "<p>%s</p>" % escaped(words.group_copy_confirms("all", "not <said>")) in part
    assert does % (escaped(words.group_copied("all", "not <said>")), words.PLACE_CONFIRM) in part
    assert escaped(words.DOES["group.confirm"]) not in part   # "the group's": this page's group is not changed
    value = re.search(r'name="confirm" value="([^"]*)"', part).group(1)
    done = c.post(here, data=dict(given, form=form_of(asked), confirm=value))
    held = {g["id"]: g["word"] for g in s.group_list(tenant)}
    assert done.status_code == 200 and escaped(words.policy_made("not <said>", held[GONE])) in done.text
    copied = s.policy(tenant, GONE)
    assert held[store.ALL] == word and (copied["kind"], copied["from_word"]) == ("copy", word)
    assert policy.places_of(policy.read(copied["document"])) == {("linux", "deeds"): PLACE}
    own = c.post(here, data={"form": form_of(asked), "act": "notices", "level": "high", "places": "always",
                             "reason": "a trial", "mine": PASSWORD})   # this group's own: as it was
    part = between(own.text, '<section class="asked" aria-labelledby="asked">', "</section>")
    assert own.status_code == 409 and escaped(words.DOES["group.confirm"]) in part and "is replaced" not in part


def test_the_link_beneath_a_refusal_leads_to_a_part_of_the_page_or_is_not_there(
        alpha, monkeypatch):  # noqa: F811
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 10 ** 6)   # refused on purpose: held is the answer, not its wait
    stocked(alpha)
    c, led = alpha["client"], {}
    for gid in (store.ALL, LAB, HELD):
        form = form_of(c.get(group_at(gid)))
        for act in web.Console.GROUP_ACTS:
            for mine in ("not it", PASSWORD):
                if mine == PASSWORD and act in ("rename", "remove", "add", "beat", "notices", "switch", "copy"):
                    continue   # what these would change is not this test's
                got = c.post(group_at(gid), data={"form": form, "act": act, "mine": mine, "number": "9"})
                assert got.status_code in (400, 403), (act, got.status_code)
                to = re.findall(r'<a href="#(act-[a-z-]*)">%s</a>' % words.FORM_AGAIN, got.text)
                stands = 'id="act-%s"' % act in got.text
                assert to == (["act-" + act] if stands else []), (gid, act)
                opened = re.findall(r'<details class="opens"([^>]*) open>', got.text)
                assert opened == ([' id="act-%s"' % act] if stands else []), (gid, act)
                led.setdefault(act, set()).add(stands)
    both = {"rename", "remove", "remove-rule", "back", "copy", "place-change", "place-remove"}
    assert {act for act, seen in led.items() if seen == {True, False}} == both == set(web.Console.GROUP_ACTS_AT)
    assert all(seen == {True} for act, seen in led.items() if act not in both)


def typed_in(text, act):
    """What the fields of an act's part hold: {name: its value; a list's chosen one, None where none is}."""
    (part,) = [whole for mark, _open, _head, _fields, whole in acts(text) if mark == act]
    held = {name: html.unescape(value) for name, value in re.findall(
        r'<input name="([a-z]+)"[^>]*? value="([^"]*)"', part)}
    for name, options in re.findall(r'<select name="([a-z]+)">(.*?)</select>', part):
        held[name] = (re.findall(r'<option value="([^"]*)" selected>', options) or [None])[0]
    return held, part


def test_a_refused_act_gives_back_what_was_typed_and_never_the_password_or_the_code(
        alpha, monkeypatch, tmp_path):  # noqa: F811
    judging(alpha, tmp_path)
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 10 ** 6)
    c = alpha["client"]
    stocked(alpha)
    here, odd = group_at(store.ALL), 'a "<b>&\' name'
    secret, code = "not the password at all", "not-a-code"
    given = {"add": {"id": odd, "title": odd, "when": "program", "values": "vagrant, <b>", "severity": "low",
                     "fires": odd, "quiet": odd},
             "switch": {"rule": "HOST-RHYTHM", "status": "on"},
             "threshold": {"rule": "HOST-RHYTHM", "name": odd, "value": "4"},
             "place-add": {"label": odd, "system": "windows", "path": odd, "names": "leave"},
             "place-change": {"place": "linux:deeds", "path": odd, "names": "leave"},
             "notices": {"level": "none", "places": "level"}, "copy": {"group": HELD}, "back": {"number": "1"},
             "beat": {"beat": "90"}}
    for act, fields in given.items():
        want = dict(fields, reason="why " + odd)
        got = c.post(here, data=dict(want, act=act, form=form_of(c.get(here)), mine=secret, code=code))
        assert got.status_code == 403, act
        held, part = typed_in(got.text, act)
        for name in web.NOT_BACK["group"].get(act, ()):   # W-1: a rule's values and examples are not
            assert held.get(name, "") == "" and want.pop(name), (act, name)
        assert {name: held.get(name) for name in want} == want, act
        assert secret not in got.text and code not in got.text, act
        assert odd not in got.text and "why " + escaped(odd) in part   # escaped, in the act's own form
        for other in given:   # and in no other: each holds what it held
            if other != act:
                assert not typed_in(got.text, other)[0].get("reason"), (act, other)
        clean = c.get(here).text   # of that request alone
        assert escaped(odd) not in clean and not typed_in(clean, act)[0].get("reason")
    made = c.post("/groups", data={"form": form_of(c.get("/groups")), "act": "make", "name": odd, "reason": odd,
                                   "mine": secret, "code": code})
    assert made.status_code == 403 and secret not in made.text and code not in made.text
    assert made.text.count('value="%s"' % escaped(odd)) == 2 and odd not in made.text
    done = c.post(here, data={"form": form_of(c.get(here)), "act": "beat", "beat": "90", "reason": odd,
                              "mine": PASSWORD})   # done: nothing is given back
    assert done.status_code == 200 and typed_in(done.text, "beat")[0] == {"beat": ""}


# --- U-7: it fits the page, by the stylesheet's own words ---

def test_each_table_of_a_group_s_page_is_the_lists_own_with_each_cell_named(alpha):  # noqa: F811
    stocked(alpha)
    for path, wanted in (("/groups", ["fleet own groups"]), (group_at(store.ALL), [
            "fleet members", "fleet own catalog", "fleet own rules-off", "fleet own added", "fleet own history",
            "fleet own places"])):
        text = alpha["client"].get(path).text
        tables = re.findall(r'(<div class="fleet-list">\n)?<table class="([^"]*)"', text)
        assert [name for _around, name in tables] == wanted and all(around for around, _name in tables)
        for table in re.findall(r"<table.*?</table>", text, re.S):
            heads = re.findall(r"<th [^>]*>([^<]*)</th>", table)
            rows = re.findall(r"<tr[^>]*>\s*(<td.*?)</tr>", table, re.S)
            assert rows and all(re.findall(r'<td data-label="([^"]*)"', row) == heads for row in rows), heads
        assert " style=" not in text and "://" not in body(text)


# --- rule 11 ---

def test_a_second_customer_s_group_is_neither_opened_nor_changed_by_the_first_nor_counted(alpha):  # noqa: F811
    s, one, at, c = alpha["store"], alpha["tenant"], alpha["clock"], alpha["client"]
    two = store.new_tenant_id()
    s.tenant_add(two, "Beta organisation", at())
    add_account(s, two, "beta-admin", "administrator")
    b = client(alpha["app"])
    assert sign_in(b, "Beta organisation", "beta-admin").status_code == 303
    s.group_add(two, LAB, "beta-group", at(), ("beta-admin", "an act"))
    held = s.policy_add(two, LAB, 1, document(places=[dict(PLACE, label="beta-place")]), at(),
                        ("beta-admin", "an act"))["word"]
    s.group_add(one, HELD, "alpha-group", at(), WHO)
    for name in ("same.example", "beta.example"):
        heard(alpha, name, tenant=two, policy_=held, said=takes(refused={"policy": "p9-beta", "why": "beta no",
                                                                        "cut": False}))
        s.endpoint_move(two, name, LAB, at(), ("beta-admin", "an act"))
    heard(alpha, "same.example")
    marks = ("beta-group", "beta-place", "beta.example", "beta-admin", held, "p9-beta", "beta no")
    form = form_of(c.get("/groups"))
    assert c.get(group_at(LAB)).status_code == 404
    given = {"rename": {"name": "taken"}, "remove": {}, "switch": {"rule": "NET-TOOL", "status": "off"},
             "place-remove": {"place": "linux:beta-place"}, "beat": {"beat": "90"}, "back": {"number": "1"}}
    for act, more in given.items():
        got = c.post(group_at(LAB), data=dict(more, form=form, act=act, mine=PASSWORD, reason="a reason"))
        assert got.status_code == 404 and not [m for m in marks if m in got.text], act
    copied = c.post(group_at(HELD), data={"form": form, "act": "copy", "group": LAB, "mine": PASSWORD})
    assert copied.status_code == 400 and escaped(words.GROUP_NOT_HELD) in copied.text
    (_all, lab) = s.group_list(two)
    assert (lab["name"], lab["word"], lab["endpoints"]) == ("beta-group", held, 2)   # as it was
    for path in ("/groups", group_at(store.ALL), group_at(HELD)):
        assert not [m for m in marks if m in c.get(path).text], path
    rows = groups(c.get("/groups").text)
    assert list(rows) == ["all", "alpha-group"] and rows["all"][0][1:] == ["1", "none", "1 report none"]
    assert groups(b.get("/groups").text)["beta-group"][0][1] == "2"
    assert b.get(group_at(LAB)).status_code == 200 and b.get(group_at(HELD)).status_code == 404
