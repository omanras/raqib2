"""ADR-0029 Amendment AD (P15.9): the pages of Investigate - Search, Cases, a case, Reports, the timeline - in the
one shape of the pages before them (AD-1), and nothing that any of them does changed (AD-7). A head that says how
things stand; every alarm in sight and in no closed part; the sections in the order of use; each act a closed part
with the fields it had, open on the answer that refuses it; what cannot be undone last and apart. Search (AD-2): what
was asked above what was found, the closed part of its filters open where one of them is set or refused, and an empty
answer that says what the server holds and never that nothing happened. On SQLite and on each database that
RAQIB2_TEST_DATABASES names. How the pages look is judged by no test."""

import difflib
import html
import os
import re

import jinja2.meta
import pytest

import server_fixtures as fx
from raqib2.server import store, web, words
from test_administration_pages import Closed, acts, glance
from test_alarms_stored import chained
from test_case import sent
from test_console_frame import about, between, body, css
from test_endpoint_page import alpha, heard, url  # noqa: F401
from test_investigation import console, next_page, organisation, recorded, searched, when
from test_overview import VERDICT, said
from test_server_web import PASSWORD, add_account, client, clock, escaped, fast_digests, form_of, sign_in  # noqa: F401

NAME = "same-endpoint.example"
YOU = ["mine", "code"]   # the block that ends each guarded act's form
IN_SIGHT = ["hours", "since", "until", "endpoint", "kind", "level", "words"]
SHUT = ["rule", "technique", "broken", "program", "unread"]
OF_A_CASE = ["Its kept lines", "Its findings of the server's own", "Its runs of sending", "Notes", "Collections",
             "Its acts, in the record", "Export the case"]
ROW_MORE = re.compile(r'<details class="row-more">.*?</details>', re.S)
WHY = re.compile(r'<span class="why">(.*?)</span>', re.S)
FIVE = {"search.html", "cases.html", "case.html", "reports.html", "timeline.html"}


def sections(text):
    """The sections, in the page's order: [(its mark, its head)] - and where there are two or more, the row of links
    leads to each of them by the same words."""
    found = re.findall(r'<section class="part[a-z ]*" id="([a-z]+)" aria-labelledby="\1-head">\n'
                       r'<h2 id="\1-head"[^>]*>([^<]*)</h2>', text)
    assert text.count('<section class="part') == len(found)
    links = re.findall(r'<a href="#([a-z]+)">([^<]*)</a>', between(
        text, '<nav class="links" aria-label="The parts of this page">', "</nav>")) if 'class="links"' in text else []
    assert links == (found if len(found) > 1 else [])
    return [(key, html.unescape(head)) for key, head in found]


def section(text, key):
    (part,) = re.findall(r'<section class="part[a-z ]*" id="%s" .*?</section>' % key, text, re.S)
    return part


def held(text):
    """What every page of these holds, whatever its state: no alarm in a closed part but a row's own "More", and there
    none that its row does not say in sight (AE-2): an alarm's mark by the row's own, or by its hole's; a break's mark
    by the row's own, and the reason of the break by the same reason. No verdict of calm, no script, and each table's
    cells named by its heads."""
    assert Closed(ROW_MORE.sub("", text)).found == []
    for row in re.findall(r"<tr[^>]*>.*?</tr>", body(text), re.S):
        more, shown = "".join(ROW_MORE.findall(row)), ROW_MORE.sub("", row)
        assert "state-alarm" not in more or re.search(r'class="(?:state state-alarm|level tone-hole)"', shown), row
        assert "state-break" not in more or 'class="state state-break"' in shown, row
        assert set(WHY.findall(more)) <= set(WHY.findall(shown)), row
    assert not VERDICT.search(said(text.split("<body>")[1])) and "<script" not in text and " style=" not in text
    for table in re.findall(r"<table.*?</table>", body(text), re.S):
        if table.startswith('<table class="events report"'):   # AD-5: a report beneath its form, as it was
            continue
        assert re.match(r'<table class="fleet (?:own|alerts) [a-z -]+" aria-labelledby="', table), table[:90]
        heads = [html.unescape(h) for h in re.findall(r"<th [^>]*>([^<]*)</th>", table)]
        for row in table.split("<tbody>")[1].split("</tr>")[:-1]:
            named = [html.unescape(h) for h in re.findall(r'<td data-label="([^"]*)"', row)]
            assert named == heads[:len(named)] and (
                len(named) == len(heads) or heads[len(named):] in (["Open"],) or 'colspan="3"' in row), (heads, named)
    return text


def seated(application, s, tenant, role):
    add_account(s, tenant, "alpha-" + role, role, "alpha-admin")
    c = client(application)
    assert sign_in(c, "Alpha organisation", "alpha-" + role).status_code == 303
    return c


def case_made(s, tenant, name="A case", state="open"):
    number = s.case_make(tenant, name, when(30), "alpha-admin", lambda n: "a case made")
    if state == "closed":
        s.case_close(tenant, number, when(31), "alpha-admin", "a case closed", said=words.record_collection)
    return number


def filled(s, tmp_path, tenant):
    """A case of an endpoint's lines - an alarm, a hole and a break among them - of a gap said, and of a run."""
    organisation(s, tmp_path, "alpha", tenant=tenant)
    sent(s, tmp_path, tenant, "alpha")
    s.gap_add(tenant, NAME, "same gap detail", when(20))
    number = case_made(s, tenant)
    s.case_add(tenant, number, when(31), "alpha-admin", lambda g: "added", lines=[
        e["seq"] for e in s.events(tenant)], findings=[f["seq"] for f in s.findings(tenant)],
        runs=[(NAME, "same-sending")])
    return number


# --- AD-1: one shape ---

def test_each_page_opens_on_its_head_and_its_sections_stand_in_the_order_of_use_for_each_role(
        url, tmp_path, clock):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        assert filled(s, tmp_path, tenant) == 1 and case_made(s, tenant, "Shut", "closed") == 2
        for role, may in (("administrator", True), ("analyst", True), ("auditor", False)):
            who = c if role == "administrator" else seated(application, s, tenant, role)
            add = [("add", "Add to a case")] if may else []
            pages = (
                (who.get("/search"), []),
                (searched(who), [("found", "Kept lines found")] + add),
                (searched(who, kind="gap"), [("found", "The server's own findings found")] + add),
                (who.get("/cases"), [("cases", "Cases")] + ([("make", "Make a case")] if may else [])),
                (who.get("/case?n=1"), list(zip(("lines", "findings", "runs", "notes", "collections", "acts",
                                                 "export"), OF_A_CASE)) + (
                    [("close", "Close the case")] if may else [])),
                (who.get("/case?n=2"), list(zip(("lines", "findings", "runs", "notes", "collections", "acts",
                                                 "export"), OF_A_CASE)) + (
                    [("anew", "Make a new case from it, with its items")] if may else [])),
                (who.get("/timeline?name=" + NAME), [("held", "What the server holds of it")] + add))
            for got, wanted in pages:
                assert got.status_code == 200
                text = held(got.text)
                assert sections(text) == wanted, (role, got.url)
                assert body(text).lstrip().startswith('<section class="at-once"'), (role, got.url)
                for key, _head in wanted:   # none is empty
                    assert len(said(section(text, key)).split()) > 1, (role, key)
            shown = who.get("/reports?kind=alarms&grain=day&first=2026-11-28&last=2026-11-28").text
            assert held(shown).index('<section class="at-once"') < shown.index('action="/reports" class="span"') < (
                shown.index('<section class="part" id="report"')) < shown.index('action="/reports/file"')
    finally:
        s.close()


def test_no_name_a_page_of_these_gives_its_template_is_one_the_frame_reads_as_its_own(
        url, tmp_path, clock, monkeypatch):  # noqa: F811
    """S-1, AB-1: a page's own name read by base.html under another meaning puts a sentence of the frame's where it
    is not so. parts.html is imported without the page's names: it reads none."""
    s, tenant, application, c = console(url, clock)
    try:
        filled(s, tmp_path, tenant)
        given = set()
        page = web.Console.page

        def seen(self, name, seat, place, status=200, **values):
            given.update(values)
            return page(self, name, seat, place, status, **values)
        monkeypatch.setattr(web.Console, "page", seen)
        for path in ("/search", "/cases", "/case?n=1", "/reports", "/timeline?name=" + NAME):
            assert c.get(path).status_code == 200
        assert searched(c).status_code == 200 and searched(c, rule="x x").status_code == 400
        folder = os.path.join(os.path.dirname(web.__file__), "templates")
        with open(os.path.join(folder, "base.html"), encoding="utf-8") as f:
            frame = jinja2.meta.find_undeclared_variables(application.console.pages.parse(f.read()))
        assert {"sections", "refused_act", "asked_for", "others_open", "onward", "onward_of", "paged"} <= given
        assert "unopened" in frame and "message" in frame
        assert given & frame <= {"message", "tone"}, given & frame   # the answer's own words, as every page gives them
        for name in ("search", "cases", "case", "reports", "timeline"):
            with open(os.path.join(folder, name + ".html"), encoding="utf-8") as f:
                assert "with context" not in f.read(), name
    finally:
        s.close()


# --- AD-2: Search ---

def test_a_filter_of_the_closed_part_set_or_refused_opens_it_and_one_in_sight_does_not(
        url, tmp_path, clock):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)

        def shut(text):
            form = between(text, '<form method="post" action="/search" class="searched">', "</form>")
            ((act, open_, head, fields),) = acts(form)
            assert (act, head, fields) == ("others", "More filters", SHUT)
            assert re.findall(r'<(?:input|select)[^>]*? name="([a-z_]+)"', form.split("<details")[0]) == (
                ["form"] + IN_SIGHT)
            assert form.count('type="submit"') == 1 and form.index("</details>") < form.index('type="submit"')
            return not open_
        assert shut(c.get("/search").text) and shut(searched(c).text)
        for name, value in (("endpoint", NAME), ("kind", "finding"), ("level", "low"), ("words", "same words")):
            got = searched(c, **{name: value})
            assert got.status_code == 200 and shut(got.text), name
        for name, value in (("rule", "SAME-RULE"), ("technique", "T1059"), ("broken", "no"), ("program", "p"),
                            ("unread", "rule")):
            got = searched(c, **{name: value})
            assert got.status_code == 200 and not shut(got.text), name
        for name, value in (("rule", "not a rule <b>"), ("technique", "T12"), ("broken", "maybe"),
                            ("program", " spaced-program"), ("unread", "nothing")):
            got = searched(c, **{name: value})   # the refusal at the head names it: its part is open, and holds nothing
            assert got.status_code == 400 and not shut(got.text), name
            assert '<p class="notice alarm answer" role="status">%s</p>' % escaped(words.search_wrong([name])) in got.text
            assert escaped(value).strip() not in between(got.text, "<main", "</main>") and got.text.count(value) == 0
        assert shut(searched(c, endpoint=" spaced").text)
    finally:
        s.close()


def asked(text):
    """What a search's answer says was asked, in its order: [(the field's name, what was asked of it)]."""
    return [(html.unescape(said(dt)), html.unescape(said(dd))) for dt, dd in re.findall(
        r"<div><dt>(.*?)</dt><dd>(.*?)</dd></div>", between(
            text, '<dl class="glance-row asked-for" aria-label="What was asked">', "</dl>"), re.S)]


def test_above_what_was_found_the_page_says_the_span_and_each_filter_in_force_and_nothing_that_was_refused(
        url, tmp_path, clock):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        s.gap_add(tenant, NAME, "same gap detail", when(20))
        text = held(searched(c).text)
        assert [name for name, _said in asked(text)] == [words.SPAN]
        assert fx.told(words.span_said, when(60 - 24 * 60), when(60)) in section(text, "found")
        assert words.search_read(7) not in text and words.search_read(6) in section(text, "found")
        text = held(searched(c, endpoint=NAME, kind="finding", rule="SAME-RULE", technique="T1059", level="high",
                             broken="no", program="same-program", words="Same <Words>").text)
        assert asked(text)[1:] == [
            (words.SEARCH_FIELDS[k], v) for k, v in (
                ("endpoint", NAME), ("kind", "finding"), ("rule", "SAME-RULE"), ("technique", "T1059"),
                ("level", "high"), ("broken", "no break"), ("program", "same-program"), ("words", "Same <Words>"))]
        assert "Same <Words>" not in text and text.count("Same &lt;Words&gt;") == 2   # its field, and what was asked
        text = held(searched(c, unread="techniques", broken="yes").text)
        assert asked(text)[1:] == [(words.SEARCH_FIELDS["broken"], "a break"),
                                   (words.SEARCH_FIELDS["unread"], "its techniques")]
        text = held(searched(c, kind="gap").text)
        assert asked(text)[1:] == [(words.SEARCH_FIELDS["kind"], words.finding_kind("gap"))]
        for wrong in (searched(c, rule="not a rule"), searched(c, since="no time", until="none"),
                      searched(c, kind="gap", rule="SAME-RULE"), c.get("/search?rule=SAME-RULE&hours=24")):
            assert "asked-for" not in wrong.text and sections(wrong.text) == []   # nothing was searched
    finally:
        s.close()


def test_an_empty_answer_says_what_the_server_holds_and_never_that_nothing_happened(
        url, tmp_path, clock, monkeypatch):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        for fields in ({"rule": "NO-SUCH-RULE"}, {"kind": "silent"}):
            text = held(searched(c, **fields).text)
            part = said(section(text, "found"))
            assert words.SEARCH_ROWS_NONE in part and words.SEARCH_SAYS in part and "<table" not in body(text)
            assert part.index(words.SPAN) < part.index(words.SEARCH_ROWS_NONE) and words.SEARCH_ROWS_NONE_OLDER not in part
            assert sections(text) == [("found", words.SEARCH_FINDINGS if "kind" in fields else words.SEARCH_LINES)]
        assert words.SEARCH_SAYS not in searched(c).text   # rows are shown: nothing is said of none
        # a next page that finds no more: no word that the span holds none, when its first page showed one
        monkeypatch.setattr(web, "PAGE", 1)
        monkeypatch.setattr(store, "SEARCH_ASKED", 5)
        first = searched(c, words="other words")
        assert "other words" in section(first.text, "found") and words.SEARCH_ROWS_NONE not in first.text
        monkeypatch.setattr(store, "SEARCH_ASKED", 50)
        last = next_page(c, first)
        part = said(section(held(last.text), "found"))
        assert last.status_code == 200 and words.SEARCH_ROWS_NONE_OLDER in part and words.SEARCH_ROWS_NONE not in part
    finally:
        s.close()


def test_a_search_is_sent_as_it_was_and_a_line_found_reads_as_an_alert_s_row_with_what_was_kept_of_it(
        url, tmp_path, clock):  # noqa: F811
    """AD-7 before AD-2's word "by GET": the form posted in 0.30.0 (ADR-0016 A-8: the words of a search never stand in
    an address), and it posts still."""
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        assert re.findall(r'<form method="([a-z]+)" action="/search"', c.get("/search").text) == ["post"]
        before = recorded(s, tenant)
        assert "Kept lines found" not in c.get("/search?hours=24&rule=SAME-RULE").text and recorded(s, tenant) == before
        text = held(searched(c).text)
        rows = [row for row in re.findall(r"<tr class=.*?</tr>", section(text, "found"), re.S)]
        assert len(rows) == 6
        (row,) = [row for row in rows if "Same Words in a summary" in row]
        shown, more = ROW_MORE.sub("", row), ROW_MORE.search(row).group(0)
        assert '<a href="/timeline?name=%s">%s</a>' % (NAME, NAME) in shown and "SAME-RULE" in shown
        assert re.search(r'<a class="open" href="/endpoint\?name=%s&amp;before=[0-9]+#lines"' % NAME, shown)
        facts = {said(dt): said(dd) for dt, dd in re.findall(r"<dt[^>]*>(.*?)</dt><dd[^>]*>(.*?)</dd>", more, re.S)}
        assert facts["Rule"] == "SAME-RULE" and facts["Techniques"] == "T1059.001, T1003"
        assert facts["Program"] == "same-program" and facts["Time on the endpoint"].startswith("2026-11-28 10:02:00")
        assert set(facts) >= {"Number", "Record", "Kind", "Severity", "Level", "What it is about"}
        (hole,) = [row for row in rows if words.ATTENTION_HOLE in row]
        assert ROW_MORE.search(hole).group(0).count(words.LINE_NOT_READ) == 3   # its rule, techniques, program
        (broken,) = [row for row in rows if "row-break" in row]
        (why,) = [words.break_why(e["broken"]) for e in s.events(tenant) if e["broken"]]
        assert "Record broken" in ROW_MORE.sub("", broken) and escaped(why) in ROW_MORE.sub("", broken)
    finally:
        s.close()


# --- AD-3: Cases ---

def test_the_open_cases_stand_before_the_closed_on_each_page_and_no_case_is_lost_between_two(
        alpha, monkeypatch):  # noqa: F811
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    states = ["open", "closed", "open", "closed", "open"]
    for n, state in enumerate(states, 1):
        assert case_made(s, tenant, "Case-%d" % n, state) == n

    def listed(text):
        return [int(n) for n in re.findall(r'<td data-label="Case"><a href="/case\?n=([0-9]+)">', text)]
    text = held(c.get("/cases").text)
    assert listed(text) == [5, 3, 1, 4, 2] and glance(text) == {"Open": "3", "Closed": "2"}
    row = said(between(text, 'Case-5</a>', "</tr>"))
    assert "OPEN" in row and "By alpha-admin" in row and "Kept lines 0" in row and "Notes 0" in row
    monkeypatch.setattr(web, "PAGE", 2)
    seen, path, pages = [], "/cases", []
    while path:
        text = held(c.get(path).text)
        pages.append(listed(text))
        seen += pages[-1]
        assert glance(text)["Open"].endswith("on this page, which does not hold them all")
        older = re.search(r'<a href="([^"]*)">Older</a>', text)
        path = html.unescape(older.group(1)) if older else None
    assert pages == [[5, 4], [3, 2], [1]] and sorted(seen) == [1, 2, 3, 4, 5]
    monkeypatch.setattr(web, "PAGE", 3)   # a closed case read last of the open ones: the next page begins at the read's
    first = c.get("/cases").text
    assert listed(first) == [5, 3, 4] and 'href="/cases?before=3"' in first
    assert listed(c.get("/cases?before=3").text) == [1, 2]
    lost = c.post("/case/add", data={"form": form_of(c.get("/cases")), "case": "99", "lines": "1"})
    assert lost.status_code == 404 and listed(held(lost.text)) == [5, 3, 4] and 'href="/cases?before=3"' in lost.text


def test_an_empty_list_of_cases_says_where_one_is_made_to_who_may_and_past_its_end_not_that_there_is_none(
        alpha):  # noqa: F811
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    auditor = seated(alpha["app"], s, tenant, "auditor")
    text = held(c.get("/cases").text)
    assert acts(section(text, "make")) == [("make", False, "Make a case", ["form", "name"])]
    assert '%s %s <a href="#act-make">Make a case</a>' % (words.CASES_NONE, words.CASES_MAKE_AT) in section(text, "cases")
    assert text.index('id="cases"') < text.index('id="make"')
    plain = held(auditor.get("/cases").text)
    assert words.CASES_NONE in plain and words.CASES_MAKE_AT not in plain and "<form" not in body(plain)
    case_made(s, tenant)
    past = held(c.get("/cases?before=1").text)
    assert escaped(words.CASES_PAST) in past and words.CASES_NONE not in past and '<a href="/cases">Back to the newest</a>' in past
    wrong = c.post("/cases", data={"form": form_of(c.get("/cases")), "name": " spaced"})
    assert wrong.status_code == 400 and [a[:2] for a in acts(held(wrong.text))] == [("make", True)]
    assert '<p class="notice alarm answer" role="status">%s</p>' % escaped(words.CASE_NAME_WRONG) in wrong.text
    made = c.post("/cases", data={"form": form_of(c.get("/cases")), "name": "Another"})
    assert made.status_code == 200 and [a[:2] for a in acts(held(made.text))] == [("make", False)]


# --- AD-4: a case ---

def test_a_case_s_acts_are_closed_parts_of_their_sections_with_the_fields_they_had(
        url, tmp_path, clock):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        filled(s, tmp_path, tenant)
        case_made(s, tenant, "Shut", "closed")
        text = held(c.get("/case?n=1").text)
        assert {k: acts(section(text, k)) for k, _head in sections(text) if acts(section(text, k))} == {
            "notes": [("note", False, "Add a note", ["form", "case", "act", "note"])],
            "collections": [("collect", False, "Collect from an endpoint", [
                "form", "case", "act", "endpoint", "since", "until", "reason"] + YOU)],
            "export": [("export", False, "Export the case", ["form", "case"] + YOU)],
            "close": [("close", False, "Close the case", ["form", "case", "act"])]}
        head = {said(dt): said(dd) for dt, dd in re.findall(r"<div><dt[^>]*>(.*?)</dt><dd>(.*?)</dd></div>", between(
            text, '<section class="at-once" aria-labelledby="name">', "</section>"), re.S)}
        assert head["Case"] == "1" and head["State"] == "OPEN" and "alpha-admin" in head["Made (server's clock)"]
        assert (head["Kept lines"], head["Runs"], head["Notes"]) == ("8", "1", "0")
        assert '<h2 id="name" title="Its name">A case</h2>' in text and '<section class="part apart" id="close"' in text
        text = held(c.get("/case?n=2").text)
        assert acts(section(text, "anew")) == [("anew", False, "Make a new case from it, with its items", [
            "form", "case", "act", "name"])] and 'value="close"' not in text and 'value="note"' not in text
        assert [a[0] for a in acts(text)] == ["export", "anew"]
        for key in ("lines", "findings", "runs", "notes"):   # an empty section: one line of words, and no box
            assert re.sub(r"\s+", " ", section(text, key)).endswith("</h2> <p>None.</p> </section>"), key
        assert "<p>No collection.</p>" in section(text, "collections") and 'class="notice' not in body(text)
        past = held(c.get("/case?n=1&lines=999999").text)   # past the last of them it is not said that there is none
        assert "<p>None.</p>" not in section(past, "lines") and escaped(words.CASE_ITEMS_NONE_PAST) in section(past, "lines")
        assert '<a href="/case?n=1">Back to the first</a>' in section(past, "lines")
    finally:
        s.close()


def test_a_refused_act_of_a_case_opens_its_own_part_alone_with_the_refusal_at_the_head(
        url, tmp_path, clock):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        filled(s, tmp_path, tenant)
        case_made(s, tenant, "Shut", "closed")
        span = {"endpoint": NAME, "since": when(1), "until": when(2), "reason": "a reason of the tests"}
        for path, number, wanted, status, why, more in (
                ("/case", 1, "note", 400, words.CASE_NOTE_WRONG, {"act": "note", "note": "bell\x07"}),
                ("/case", 1, "collect", 403, words.OWN_PASSWORD_WRONG, dict(span, act="collect", mine="not it")),
                ("/case", 1, "collect", 400, words.COLLECT_SPAN_WRONG,
                 dict(span, act="collect", mine=PASSWORD, since="no time")),
                ("/case", 1, "collect", 400, words.COLLECT_REASON_WRONG,
                 dict(span, act="collect", mine=PASSWORD, reason="short")),
                ("/case", 1, "collect", 404, words.COLLECT_ENDPOINT_WRONG,
                 dict(span, act="collect", mine=PASSWORD, endpoint="no-such.example")),
                ("/case", 1, "close", 409, words.CASE_CLOSE_ASK, {"act": "close"}),
                ("/case/export", 1, "export", 403, words.OWN_PASSWORD_WRONG, {"mine": "not it"}),
                ("/case", 2, "anew", 400, words.CASE_NAME_WRONG, {"act": "anew", "name": " spaced"})):
            got = c.post(path, data=dict(more, form=form_of(c.get("/cases")), case=str(number)))
            assert got.status_code == status, (wanted, got.status_code)
            assert [a[0] for a in acts(held(got.text)) if a[1]] == [wanted]
            assert between(got.text, '<main aria-labelledby="title">', '<section class="at-once"').count(
                '<p class="notice alarm answer" role="status">%s</p>' % escaped(why)) == 1, wanted
        noted = c.post("/case", data={"form": form_of(c.get("/cases")), "case": "1", "act": "note", "note": "a note"})
        assert noted.status_code == 200 and not any(a[1] for a in acts(held(noted.text)))
    finally:
        s.close()


def test_what_an_archive_proves_stands_in_about_and_what_a_state_forbids_beside_its_act(
        url, tmp_path, clock):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        case_made(s, tenant)
        case_made(s, tenant, "Shut", "closed")
        auditor = seated(application, s, tenant, "auditor")
        for who, number, final in ((c, 1, False), (c, 2, True), (auditor, 1, False), (auditor, 2, True)):
            text = held(who.get("/case?n=%d" % number).text)
            for one in (words.ARCHIVE_HOLDS_NOT + words.ARCHIVE_CAN + words.ARCHIVE_CANNOT + words.COLLECT_RESIDUAL + (
                    words.ARCHIVE_CAN_SAID, words.ARCHIVE_CANNOT_SAID, words.ARCHIVE_VERIFY)):
                assert escaped(one) in about(text) and escaped(one) not in body(text), one
            part = section(text, "export").split("<details")[0]
            for one in (words.ARCHIVE_NOT_SIGNED, words.CASE_EXPORT_BOUNDS, words.CASE_MANIFEST_SAID):   # AE-3
                assert escaped(one) in part and escaped(one) not in about(text), one
            assert (escaped(words.CASE_EXPORT_FINAL) in part, escaped(words.CASE_EXPORT_OPEN) in part) == (
                final, not final)
            asks = who is c and number == 1   # what asking does is said beside the asking, else in "About this page"
            told = escaped(words.COLLECT_PERSON_TOLD)
            assert (told in body(text), told in about(text)) == (
                asks, not asks)
    finally:
        s.close()


def test_a_case_s_line_says_in_sight_why_its_record_is_broken_its_place_and_the_text_of_a_line_not_read(
        url, tmp_path, clock):  # noqa: F811
    """AE-2: as in 0.30.0. A row's "More" holds none of the three alone."""
    s, tenant, application, c = console(url, clock)
    try:
        filled(s, tmp_path, tenant)
        told = 'cat (pid 4300) of the tree: opened, read in the protected place "%s" (file) at seq 3'
        long = "no <event> of any kind, " + "and more of it, " * 20 + "to its end"
        for line in chained("place-run", ["finding", "finding"], said={
                0: {"rule": {"id": "PROTECTED-PATH"}, "severity": "high", "summary": told % "contracts"},
                1: {"rule": {"id": "PROTECTED-PATH"}, "severity": "high", "summary": told % "<b>x</b>"}}) + [
                b"no <event>", long.encode("ascii")]:
            s.take(tenant, NAME, line, when(25))
        s.take_run(tenant, NAME, "r-1", 0, None, when(26), counted={   # a break that came as its digest alone
            "sha256": "ab" * 32, "prev": "cd" * 32, "host": "same-host.example", "run": "x", "n": 4})
        kept = s.events(tenant)
        s.case_add(tenant, 1, when(31), "alpha-admin", lambda g: "added", lines=[e["seq"] for e in kept[8:]])
        text = held(c.get("/case?n=1").text)
        rows = {int(re.search(r'<dd class="num">([0-9]+)</dd>', row).group(1)): (
            ROW_MORE.sub("", row), ROW_MORE.search(row).group(0)) for row in re.findall(
                r"<tr class=.*?</tr>", section(text, "lines"), re.S)}
        assert list(rows) == [e["seq"] for e in kept] and len(rows) == 13
        broken = [e for e in kept if e["broken"]]
        assert len(broken) > 1
        for e in broken:
            assert WHY.findall(rows[e["seq"]][0]) == [escaped(words.break_why(e["broken"]))], e["seq"]
        place, unbelieved, short, whole, digest = [rows[e["seq"]] for e in kept[8:]]
        for (shown, more), label in ((place, "contracts"), (unbelieved, escaped(words.EVENT_PLACE_UNBELIEVED))):
            assert '<div class="place"><span class="label">%s</span> %s</div>' % (words.EVENT_PLACE, label) in shown
            assert "<b>" not in shown and 'class="place"' not in more
        for (shown, more), line in ((short, "no <event>"), (whole, long)):
            assert '<div class="raw"><span class="label">%s</span> <code>%s</code></div>' % (
                words.LINE, escaped(line)) in shown and "<event>" not in shown + more
        assert escaped(words.digest_only("ab" * 32, 4)) in digest[0] and 'class="raw"' not in digest[0]
    finally:
        s.close()


def test_a_collection_that_holds_lines_read_past_its_last_is_not_said_to_hold_none(
        url, tmp_path, clock, monkeypatch):  # noqa: F811
    """AE-4: it says what the other sections say past their end, and leads back to its own first line."""
    s, tenant, application, c = console(url, clock)
    try:
        filled(s, tmp_path, tenant)
        s.collection_heard(tenant, NAME, True, when(32), words.record_collection)
        for id in ("aa" * 16, "bb" * 16):
            s.collection_ask(tenant, 1, NAME, when(-60), when(20), when(33), "alpha-admin", "a reason of the tests", id,
                             words.record_collection)
        for n, part in enumerate(({"kind": 0, "place": 0, "before": "first", "lines": [b"one", b"two", b"three"]},
                                  {"kind": 3, "said": []}), 1):
            assert s.collection_part(tenant, NAME, "aa" * 16, n, part, when(34), words.record_collection) is not None
        s.collection_withdraw(tenant, 1, 2, when(35), "alpha-admin", words.record_collection)
        assert [(k["number"], k["lines"]) for k in s.collections(tenant, 1)] == [(1, 3), (2, 0)]
        past = '<p>%s <a href="/case?n=1&amp;collection=1">%s</a></p>' % (
            escaped(words.CASE_ITEMS_NONE_PAST), words.GROUP_FIRST)

        def read(more):
            part = section(held(c.get("/case?n=1&collection=" + more).text), "collections")
            return part, re.findall(r'<pre class="text">(.*?)</pre>', part)
        monkeypatch.setattr(web, "PAGE", 2)
        part, lines = read("1")
        assert lines == ["one", "two"] and "<p>None" not in part
        (more,) = re.findall(r'<p class="pager"><a href="/case\?n=1&amp;collection=([^"]*)">More</a></p>', part)
        assert read(html.unescape(more))[1] == ["three"]
        for place in ("2", "999999"):   # its last line's own place, and one far past it
            part, lines = read("1&place=" + place)
            assert past in part and lines == [] and "<p>None.</p>" not in part and "<table" not in part, place
        part, lines = read("2")   # one that holds no line, read from its first: it is said to hold none
        assert part.count("<p>None.</p>") == 1 and lines == [] and escaped(words.CASE_ITEMS_NONE_PAST) not in part
    finally:
        s.close()


def test_the_words_of_a_collection_that_was_not_given_stand_in_sight_in_the_alarm_s_mark(
        url, tmp_path, clock):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        filled(s, tmp_path, tenant)   # its agent said nothing of taking a collection: asked, and ended at once
        got = c.post("/case", data={"form": form_of(c.get("/cases")), "case": "1", "act": "collect", "endpoint": NAME,
                                    "since": when(1), "until": when(2), "reason": "a reason of the tests",
                                    "mine": PASSWORD})
        assert got.status_code == 200 and escaped(words.COLLECT_ASKED_ENDED) in got.text
        for text in (got.text, c.get("/case?n=1").text):
            part = section(held(text), "collections")
            told = between(part, '<ul class="notice alarm">', "</ul>")
            assert words.COLLECT_NOT_TAKING in html.unescape(told) and part.index(told) < part.index("<details")
            assert "<h3>1 - %s</h3>" % NAME in part and words.COLLECT_STATE_SAID["not given"] in part
    finally:
        s.close()


def test_past_the_hour_s_bound_the_head_alone_stands_and_no_act_nor_section(url, clock, monkeypatch):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        case_made(s, tenant)
        monkeypatch.setattr(web, "READINGS_AN_HOUR", 1)
        assert c.get("/case?n=1").status_code == 200
        got = c.get("/case?n=1")
        assert got.status_code == 429 and sections(held(got.text)) == [] and acts(got.text) == []
        assert '<h2 id="name" title="Its name">A case</h2>' in got.text and "<form" not in body(got.text)
        refused = searched(c)
        assert refused.status_code == 429 and sections(held(refused.text)) == [] and "asked-for" not in refused.text
    finally:
        s.close()


def test_a_kept_time_that_is_none_is_shown_as_it_is_kept_and_the_page_still_stands(
        url, tmp_path, clock):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        filled(s, tmp_path, tenant)
        seq = s.events(tenant)[0]["seq"]
        fx.tamper(url, lambda st: st.update(st.EVENTS).where(st.EVENTS.c.tenant == tenant, st.EVENTS.c.seq == seq).values(
            received="no time"))
        got = c.get("/case?n=1")
        assert got.status_code == 200 and "no time (%s)" % words.TIME_AS_KEPT in said(section(got.text, "lines"))
    finally:
        s.close()


# --- AD-5, AD-6 ---

def test_the_head_of_reports_says_the_zone_and_the_week_s_first_day_its_days_are_cut_by(alpha):  # noqa: F811
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    assert glance(held(c.get("/reports").text)) == {
        "Its days are cut by": "The zone UTC; a week begins on Monday; as none was given (UTC and Monday)."}
    form = between(c.get("/reports").text, '<form method="get" action="/reports" class="span">', "</form>")
    assert re.findall(r'name="([a-z]+)"', form) == ["kind", "grain", "first", "last"]
    never = c.get("/reports?kind=alarms&grain=day&first=2026-11-28&last=2026-11-28").text   # the timer never passed
    assert '<p class="notice alarm" role="alert"><span class="state state-alarm">' in held(never)


def test_the_head_of_a_timeline_says_whose_it_is_and_its_span_and_its_alarms_stand_there(
        url, tmp_path, clock, monkeypatch):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        organisation(s, tmp_path, "alpha", tenant=tenant)
        s.gap_add(tenant, NAME, "same gap detail", when(20))
        monkeypatch.setattr(store, "TIMELINE_MOST", 2)
        text = held(c.get("/timeline?name=" + NAME).text)
        head = between(text, '<section class="at-once" aria-labelledby="name">', "</section>")
        assert '<h2 id="name">%s</h2>' % NAME in head and 'href="/endpoint?name=%s"' % NAME in head
        assert fx.told(words.span_said, when(60 - 24 * 60), when(60)) in head
        assert escaped(words.TIMER_NEVER) in head and escaped(words.timeline_bounded("lines", 2)) in head
        rows = section(text, "held")
        assert [html.unescape(h) for h in re.findall(r'<th [^>]*>([^<]*)</th>', rows)] == [
            "What it is", "What happened", "Server's time"]
        assert "Gap in the engine" in rows and escaped(words.SIGHT) in rows
        empty = held(c.get("/timeline?name=%s&since=%s&until=%s" % (NAME, when(-60), when(-50))).text)
        part = section(empty, "held")   # the timer never passed: no word that the time was quiet
        assert words.TIMELINE_NO_ROW in html.unescape(part) and escaped(words.TIMELINE_QUIET) not in empty
        wrong = c.get("/timeline?name=%s&since=x&until=y" % NAME)
        assert wrong.status_code == 400 and sections(wrong.text) == [] and NAME in wrong.text
        assert c.get("/timeline?name=no-such.example").status_code == 404
    finally:
        s.close()


def test_what_a_page_shows_is_added_to_a_case_by_a_closed_part_and_where_none_is_open_it_says_so(
        url, tmp_path, clock):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        filled(s, tmp_path, tenant)
        fields = {"lines": ["form", "case", "lines"], "findings": ["form", "case", "findings"],
                  "runs": ["form", "endpoint", "case", "runs"]}
        for text, kinds in ((searched(c).text, ("lines",)), (searched(c, kind="gap").text, ("findings",)),
                            (c.get("/timeline?name=" + NAME).text, ("lines", "findings", "runs"))):
            assert acts(section(held(text), "add")) == [("add", False, "Add what this page shows", [
                f for kind in kinds for f in fields[kind]])]
        s.case_close(tenant, 1, when(40), "alpha-admin", "closed", said=words.record_collection)
        part = section(held(searched(c).text), "add")
        assert acts(part) == [] and words.CASE_ADD_NONE_OPEN in part and '<a href="/cases">Cases</a>' in part
        auditor = seated(application, s, tenant, "auditor")
        assert 'id="add"' not in searched(auditor).text + auditor.get("/timeline?name=" + NAME).text
    finally:
        s.close()


def test_a_page_opened_by_get_writes_no_more_than_it_wrote_and_a_second_customer_s_cases_stand_on_none(
        url, tmp_path, clock):  # noqa: F811
    s, tenant, application, c = console(url, clock)
    try:
        filled(s, tmp_path, tenant)
        beta = store.new_tenant_id()
        s.tenant_add(beta, "Beta organisation", when(0))
        s.case_make(beta, "Beta's own case", when(30), "beta-admin", lambda n: "made")
        before = recorded(s, tenant), [f["seq"] for f in s.findings(tenant)], s.installation_record(newest=True)
        for path in ("/search", "/search?rule=SAME-RULE", "/cases", "/cases?before=1", "/reports"):
            text = c.get(path).text
            assert "Beta" not in text, path
        assert (recorded(s, tenant), [f["seq"] for f in s.findings(tenant)], s.installation_record(newest=True)) == before
        for path in ("/case?n=1", "/timeline?name=" + NAME):   # each opening is one line of the record, as it was
            held_ = recorded(s, tenant)
            assert c.get(path).status_code == 200 and len(recorded(s, tenant)) == len(held_) + 1, path
    finally:
        s.close()


def test_the_stylesheet_keeps_each_field_of_a_search_within_the_page_and_the_five_tables_their_widths():
    text = css()
    for rule in (r"\nform\.searched label \{ min-width: 0; max-width: 100%; \}",
                 r"\.searched > \.opens \{ flex: 1 1 100%; \}", r"\n\.more-filters \{ display: flex; flex-wrap: wrap;",
                 r"\.own\.cases th:nth-child\(4\) \{ width: 17rem", r"\.own\.case-runs th:nth-child\(3\) \{ width: 17rem",
                 r"\.own\.case-acts th:nth-child\(2\) \{ width: 12rem", r"\.own\.collected th:nth-child\(2\) \{ width"):
        assert re.search(rule, text), rule


def named_by():
    """What the templates give a rule of the stylesheet to name - a class, a part's own mark - by the templates that
    give it: {".others": {"report_tables.html"}}."""
    given = {}
    for name in sorted(os.listdir(web.TEMPLATES)):
        with open(os.path.join(web.TEMPLATES, name), encoding="utf-8") as f:
            text = re.sub(r"\{#.*?#\}|\{%.*?%\}|\{\{.*?\}\}", " ", f.read(), flags=re.S)
        for sign, attribute in ((".", "class"), ("#", "id")):
            for value in re.findall(r'\s%s="([^"]*)"' % attribute, text):
                for one in value.split():
                    given.setdefault(sign + one, set()).add(name)
    return given


# The rules every page shares: 0.30.0's stylesheet, and in it what a later task changed of them by a ruling (AI-6)
KEPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "console-0.30.0.css")
PERSON = {"provider.html", "provider_reports.html", "password.html", "second_factor.html"}   # AG: the pages of P15.10
ACCOUNTS = {"accounts.html"}   # AI-2: its table's column of the second factor
MACHINES = {"enrolment.html"}  # ADR-0030: many machines by one key, and its steps on a narrow page


def signs(text):
    """Each bracket, comma and semicolon of text that stands in no quotes: (where, which, how many brackets it stands
    in) - a bracket stands outside itself."""
    deep, quote, at = 0, "", 0
    while at < len(text):
        one = text[at]
        if one == "\\":
            at += 1
        elif quote:
            quote = "" if one == quote else quote
        elif one in "\"'":
            quote = one
        elif one in "([{":
            yield at, one, deep
            deep += 1
        elif one in ")]}":
            deep -= 1
            yield at, one, deep
        elif one in ",;":
            yield at, one, deep
        at += 1
    assert not deep and not quote, text[-90:]


def listed(head):
    """The selectors of a list, each whole: what stands in brackets, however deep, parts nothing (AI-6)."""
    cuts = [-1] + [at for at, sign, deep in signs(head) if sign == "," and not deep] + [len(head)]
    return [head[low + 1:high].strip() for low, high in zip(cuts, cuts[1:])]


def rules(text, within="", of=("",)):
    """Every rule of a stylesheet, wherever it stands, in their order, one for each selector: [(what it stands within,
    the selector, what it gives)]. A rule within a rule is read with what it stands in put before it, or in the place
    of its &; what a rule gives before such a one, and after it, is read each for itself (AI-6)."""
    text, found, gives, begun, opened = re.sub(r"/\*.*?\*/", " ", text, flags=re.S), [], [], 0, None

    def told(said):
        if said.strip():
            gives.append(" ".join(said.split()))

    def given():
        found.extend((within, one, "; ".join(gives)) for one in of if gives)
        gives.clear()
    for at, sign, deep in signs(text):
        if deep or sign not in "{};":
            continue
        if sign == "{":
            opened = at
            continue
        if sign == ";":
            told(text[begun:at])
        else:
            given()
            head, inner = " ".join(text[begun:opened].split()), text[opened + 1:at]
            if head.startswith("@"):
                found += rules(inner, (within + " " + head).strip(), of)
            else:
                found += rules(inner, within, [one.replace("&", over) if over and "&" in one else (
                    over + " " + one).strip() for over in of for one in listed(head)])
        begun = at + 1
    told(text[begun:])
    given()
    return found


def named(selector):
    """The classes and marks a part must have for the selector to reach it or what stands by it: what is named only
    within brackets - a :not(), a :has(), an :is(), an attribute's - is no such name (AF-2)."""
    out, begun = "", 0
    for at, sign, deep in signs(selector):
        if not deep and sign in "([":
            out += selector[begun:at] + " "
        elif not deep and sign in ")]":
            begun = at + 1
    return set(re.findall(r"[.#][A-Za-z][\w-]*", out + selector[begun:]))


def kept_sheet():
    with open(KEPT, encoding="ascii") as f:
        return f.read()


def new(sheet, kept):
    """The rules of a stylesheet that the kept one does not hold, word for word, in the same order: one that stands
    once more further down, or was moved there, may win over others it did not, and is new (AI-6)."""
    made, held = rules(sheet), rules(kept)
    same = {at for block in difflib.SequenceMatcher(None, held, made, autojunk=False).get_matching_blocks()
            for at in range(block.b, block.b + block.size)}
    return [one for at, one in enumerate(made) if at not in same]


def strays(sheet, given, kept=None):
    """AE-1, AG-4, AI-6: of every rule that the kept stylesheet does not hold, each that names no part which the pages
    of one task alone give. A task that makes a page's own rules adds its pages below, as a group of their own, and
    leaves the kept sheet as it is. One that by a ruling changes, adds or moves a rule all pages share makes that same
    change, at the same place, in the kept sheet - that change alone: never the whole sheet in its place, which would
    leave every page's own rules judged by nobody."""
    own = [{name for name, by in given.items() if by <= pages} for pages in (FIVE, PERSON, ACCOUNTS, MACHINES)]
    return [(within, one) for within, one, _gives in new(sheet, kept_sheet() if kept is None else kept) if not any(
        named(one) & names for names in own)]


def test_no_rule_made_for_these_pages_reaches_a_part_that_another_page_gives():
    """AE-1: a rule made for a closed part of Search was named as a report's row of the others is, which then was no
    row of its table. Each rule made for these pages, or for those of AG, names a part that no template but theirs
    gives - wherever in the stylesheet it stands, and not by leaving that part out (AG-4)."""
    given, text = named_by(), css()
    made = {one for _within, one, _gives in new(text, kept_sheet())}
    assert {".searched > .opens", ".more-filters", "form.searched label", ".own.collected th:nth-child(1)",
            ".customer-row", ".own-form", ".own.operator-codes th:nth-child(1)"} <= made
    assert strays(text, given) == []
    assert given[".others"] == {"report_tables.html"} and ".others" not in text   # a row of its table, as in 0.30.0
    assert given[".more-filters"] == {"search.html"} and "form.span label" not in text


@pytest.mark.parametrize("rule,found", [
    (".others { display: flex; }", [("", ".others")]),                       # the fault itself
    (".opens:not(.more-filters) { display: flex; }", [("", ".opens:not(.more-filters)")]),   # AF-2: to leave it out
    (".part:not(:has(> .customer-list)) { padding: 0; }", [("", ".part:not(:has(> .customer-list))")]),
    (":is(.customer, .part) p { margin: 0; }", [("", ":is(.customer, .part) p")]),   # one of them reaches every page
    (".note, .part p { margin: 0; }", [("", ".part p")]),                    # a list: each of it for itself
    ("@media (max-width: 799px) { .card { padding: 0; } }", [("@media (max-width: 799px)", ".card")]),
    (".card.narrow { max-width: 99rem; margin-top: 1.5rem; }", [("", ".card.narrow")]),   # a shared one, changed
    (".customer > .acts:not(.listed) { margin: 0; }", []), (".customer-list ~ p { margin: 0; }", []),
    # AI-6: a list within brackets is one thing, however deep, and what stands in quotes is no sign
    (".card:not(.customer, .own-form:not(.stack)) p { margin: 0; }",
     [("", ".card:not(.customer, .own-form:not(.stack)) p")]),
    (":is(.customer, .part:not(.stack), .own-form) p { margin: 0; }",
     [("", ":is(.customer, .part:not(.stack), .own-form) p")]),
    (".card:not(:is(.customer, :not(.own-form, .part:not(.a, .b))), .own-form) { margin: 0; }",
     [("", ".card:not(:is(.customer, :not(.own-form, .part:not(.a, .b))), .own-form)")]),
    (".card[title=\"), .customer\"] { margin: 0; }", [("", ".card[title=\"), .customer\"]")]),
    # a rule within a rule: what it is read with, and what stands before and after it
    (".card { .customer { margin: 0; } padding: 0; }", [("", ".card")]),
    (".card { padding: 0; .customer { margin: 0; } }", [("", ".card")]),
    (".card { &:not(.customer) { margin: 0; } .part & { margin: 0; } }",
     [("", ".card:not(.customer)"), ("", ".part .card")]),
    (".customer { p, .card & { margin: 0; } padding: 0; }", []),
    ("@media print { .customer { margin: 0; } .card { .customer { margin: 0; } padding: 0; } }",
     [("@media print", ".card")]),
    (".card { @media print { padding: 0; } }", [("@media print", ".card")]),
    # a rule of the kept sheet that stands once more, wherever: it may win there over what it did not
    (".own.groups th:nth-child(3), .own.groups th:nth-child(4) { width: 15.2rem; }",
     [("", ".own.groups th:nth-child(3)"), ("", ".own.groups th:nth-child(4)")]),
    (".own.record th:nth-child(2) { width: 14rem; }", [("", ".own.record th:nth-child(2)")])])
def test_a_rule_is_found_wherever_it_stands_and_whatever_it_leaves_out(rule, found):
    for sheet in (css() + "\n" + rule + "\n", rule + "\n" + css(), css().replace(
            "\n/* the frame: ", "\n" + rule + "\n/* the frame: ", 1)):
        assert rule in sheet and strays(sheet, named_by()) == found


def test_a_shared_rule_moved_further_down_is_found_and_one_taken_away_hides_none():
    rule, text = "\n.own.record th:nth-child(2) { width: 14rem; }", css()
    assert text.count(rule) == kept_sheet().count(rule) == 1
    without = text.replace(rule, "")
    assert strays(without, named_by()) == []
    assert strays(without + rule + "\n", named_by()) == [("", ".own.record th:nth-child(2)")]
    assert strays(without + "\n.card { margin: 0; }\n", named_by()) == [("", ".card")]


def test_a_later_task_that_changes_a_shared_rule_does_as_the_note_says():
    """AI-6: the change in both sheets is no stray, and every page's own rule is judged as before; in one of them it is
    found. With the whole sheet in the kept one's place no rule would be new: which is why the note forbids it."""
    rule, changed, given = ".own.record th:nth-child(2) { width: 14rem; }", (
        ".own.record th:nth-child(2) { width: 15rem; }"), named_by()
    sheet, kept = css().replace(rule, changed), kept_sheet().replace(rule, changed)
    assert sheet != css() and kept != kept_sheet()
    assert strays(sheet, given) == [("", ".own.record th:nth-child(2)")] and strays(sheet, given, kept) == []
    assert new(sheet, kept) == new(css(), kept_sheet()) != []
    assert strays(sheet + "\n.card { margin: 0; }\n", given, kept) == [("", ".card")]
    assert new(sheet, sheet) == []


# --- AI-5: a case's words ---

def test_closing_is_said_to_be_asked_twice_until_it_was_asked_and_again_in_that_answer_alone(
        url, clock):  # noqa: F811
    s, tenant, _application, c = console(url, clock)
    before = "Closing is asked twice: the case is closed only when you confirm it."
    again = "Close it again here to confirm."
    both = words.CASE_CLOSE_SAYS + " "
    assert (words.CASE_CLOSE_TWICE, words.CASE_CLOSE_ASK) == (both + before, both + again)
    try:
        case_made(s, tenant)

        def sends(**more):
            return c.post("/case", data=dict(more, form=form_of(c.get("/cases")), case="1"))
        for got in (c.get("/case?n=1"), sends(act="note", note="a note"), sends(act="note", note="bell\x07")):
            assert before in section(got.text, "close") and "again here" not in got.text
            assert 'name="confirm"' not in got.text
        asked = sends(act="close")
        assert asked.status_code == 409 and s.case(tenant, 1)["state"] == store.CASE_OPEN
        assert again in section(asked.text, "close") and before not in asked.text
        reread = c.get("/case?n=1").text   # the page read anew asks anew
        assert before in section(reread, "close") and again not in reread
        wrong = sends(act="close", confirm="not the value given")   # a confirmation that is none: asked once more
        assert wrong.status_code == 409 and again in section(wrong.text, "close") and before not in wrong.text
        assert s.case(tenant, 1)["state"] == store.CASE_OPEN
        (value,) = re.findall(r'name="confirm" value="([^"]+)"', asked.text)
        closed = sends(act="close", confirm=value)
        assert closed.status_code == 200 and s.case(tenant, 1)["state"] == store.CASE_CLOSED
        assert before not in closed.text and again not in closed.text
    finally:
        s.close()


def test_an_export_s_digest_is_shown_where_its_sentence_says(url, clock):  # noqa: F811
    s, tenant, _application, c = console(url, clock)
    try:
        case_made(s, tenant)
        text = c.get("/case?n=1").text
        assert "of each export is shown in the case&#39;s acts, written in the record" in section(text, "export")
        assert "is shown here" not in text and dict(words.case_sections("open", True))["acts"]
        made = c.post("/case/export", data={"form": form_of(c.get("/cases")), "case": "1", "mine": PASSWORD})
        assert made.status_code == 200
        (digest,) = [a["digest"] for a in s.case_part(tenant, 1, "acts") if a["digest"]]
        after = c.get("/case?n=1").text
        assert digest in section(after, "acts") and digest not in section(after, "export")
    finally:
        s.close()
