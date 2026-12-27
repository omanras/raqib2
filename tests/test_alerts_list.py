"""ADR-0029 Amendment O (P15.5): the Alerts list. The store's read of the endpoints' alarms under each filter
and its count (O-5), on SQLite and on each database that RAQIB2_TEST_DATABASES names, each true to the judgement
the page and the strip make; the two lists kept apart with short heads, the sentences they were in "About this
page" (O-2); what a row of each shows and the rest in its "More" (O-3, O-4); the filters' links, the head, the
pages and an unknown filter (O-5); where "Open" leads (O-6); nothing to show (O-7); the stylesheet's own words
for the page's widths (O-8: how it looks is judged by no test); the count of alarms and the list it opens (O-9);
and a second customer's alerts on no list of the first (rule 11)."""

import html
import logging
import re

import pytest

import server_fixtures as fx
import test_identity
from raqib2.server import store, web, words
from test_alarms_stored import chained, send
from test_console_frame import about, between, body, css, strip
from test_overview import finding, lines_of, said
from test_server_web import (add_account, alpha, client, clock, escaped, fast_digests, first_run,  # noqa: F401
                             made, sign_in)

WHO = ("an-admin", "an act")
LAB = "ab" * 16
FILTERS = ["All", "High", "Medium", "Low", "Holes in capture"]   # O-5; P-3: Alarms is All, and has no link
LISTS = (None,) + tuple(words.ALERTS_SHOWN)   # the whole list, and each filter's
SERVER_HEADS = ["What it is", "Endpoint", "When", "What was said"]   # O-4
HEADS = ["What it is", "What happened", "Endpoint", "Received", "Open"]   # O-3


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


# --- O-5: the store's read ---

# the ways a kept line can say what it is: its name in the summary, its kind, what more it says, and the
# filters it stands under
WAYS = [("a-high", "finding", {"severity": "high"}, {"alarms", "high"}),
        ("b-medium", "source-finding", {"severity": "medium"}, {"alarms", "medium"}),
        ("c-low", "finding", {"severity": "low"}, {"alarms", "low"}),
        ("d-info", "finding", {"severity": "info"}, {"alarms"}),
        ("e-none", "finding", {}, {"alarms"}),
        ("f-hole", "hole", {"severity": "hole"}, {"alarms", "holes"}),
        ("g-blind", "hole", {"severity": "info", "alarm": False}, set()),   # a blind spot: kept, and no alarm
        ("h-settled", "source-finding", {"severity": "high", "alarm": False}, set()),
        ("i-odd-kind", "a-kind-nobody-knows", {"severity": "high", "alarm": True}, {"alarms", "high"}),
        ("j-odd-quiet", "a-kind-nobody-knows", {"severity": "high"}, set()),
        ("k-no-kind", 7, {"severity": "low", "alarm": True}, {"alarms", "low"}),
        ("l-shouted", "finding", {"severity": "HIGH"}, {"alarms"}),
        ("m-high-hole", "hole", {"severity": "high"}, {"alarms", "high", "holes"}),
        ("n-said-in-text", "finding", {"severity": "high", "alarm": "true"}, set()),
        ("o-capital-high", "finding", {"severity": "High"}, {"alarms"}),   # P-1: no word of the engine's
        ("p-capital-medium", "finding", {"severity": "Medium"}, {"alarms"}),
        ("q-capital-low", "source-finding", {"severity": "Low"}, {"alarms"}),
        ("r-capital-hole", "hole", {"severity": "High"}, {"alarms", "holes"})]


def kept(s, tenant, name, run):
    """An endpoint of the tenant that sends a line of each of WAYS, each kept whole."""
    s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "none", [], fx.at(1), beat=3600)
    lines = chained(run, ["watch"] + [kind for _word, kind, *_rest in WAYS], said={
        n: dict(more, summary=word) for n, (word, _kind, more, _under) in enumerate(WAYS, 1)})
    got = send(s, tenant, name, "sent-" + run, lines)
    assert [g["answer"] for g in got] == ["counted"] + ["taken"] * len(WAYS)


def summaries(rows):
    return [web.shown(r)["summary"] for r in rows]


def test_each_filter_gives_the_lines_the_page_and_the_strip_judge_so_and_its_count(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        kept(s, tenant, "a-server.example", "run-a")
        every = s.events(tenant, limit=1000)
        assert summaries(every) == [word for word, *_rest in WAYS]
        by_page = {   # as the page judges each line: its own mark, and its own word (web.alert_shown)
            "alarms": lambda r: r["alarm"], "holes": lambda r: r["alarm"] and r["hole"],
            "high": lambda r: r["alarm"] and r["word"] == "High",
            "medium": lambda r: r["alarm"] and r["word"] == "Medium",
            "low": lambda r: r["alarm"] and r["word"] == "Low"}
        assert set(by_page) == set(store.ALARMS_ONLY) == {web.ALARMS} | set(words.ALERTS_SHOWN)
        for only, judged in by_page.items():
            wanted = [word for word, _kind, _more, under in WAYS if only in under]
            assert wanted == [web.shown(r)["summary"] for r in every if judged(web.alert_shown(r, 0))], only
            assert summaries(s.events(tenant, only=only)) == wanted, only
            for alarmed in (False, True):   # said twice, or once
                newest = s.events(tenant, only=only, alarmed=alarmed, newest=True)
                assert summaries(newest) == wanted[::-1], only
                assert s.events(tenant, only=only, alarmed=alarmed, count=True, limit=1) == len(wanted), only
            walked, before = [], None   # page by page, none passed over and none twice
            while True:
                page = s.events(tenant, only=only, newest=True, before=before, limit=2)
                if not page:
                    break
                walked += page
                before = page[-1]["seq"]
                assert s.events(tenant, only=only, before=before, count=True) == len(wanted) - len(walked)
            assert walked == newest, only
        assert summaries(s.events(tenant, alarmed=True)) == summaries(s.events(tenant, only="alarms"))   # q-1
        assert s.events(tenant, only="alarms", count=True) == s.alarms_count(tenant) == 14   # the strip's own
        assert s.events(tenant, count=True) == len(WAYS)
        assert s.events(tenant, endpoint="b.example", count=True) == 0


def test_the_read_refuses_a_filter_that_is_not_of_its_own_words(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        for only in ("ALARMS", "High", "info", "hole", "", "high' or '1'='1", 1):
            for count in (False, True):
                with pytest.raises(store.StoreError):
                    s.events(tenant, only=only, count=count)


def test_in_one_store_of_every_organisation_each_filter_and_its_count_are_bound_to_the_tenant(url):
    """P-5, rule 11 at the statement: each customer's store is its own (ADR-0023), so a read not bound shows
    nothing there; so in the form held before the split: two tenants' lines, numbered alike, of other levels."""
    with fx.single(url) as s:
        levels = {"alpha": ["high", "medium", "low", "hole"], "beta": ["hole", "low", "low", "medium", "high"]}
        tenants = {}
        for name, held in levels.items():
            tenant = tenants[name] = store.new_tenant_id()
            s.tenant_add(tenant, name.capitalize() + " organisation", fx.at(0))
            s.endpoint_heard(tenant, "a-server.example", fx.ENGINE_VERSION, "none", [], fx.at(1), beat=3600)
            send(s, tenant, "a-server.example", "sent-1", chained(name + "-run", [
                "hole" if level == "hole" else "finding" for level in held], said={
                    n: {"severity": level, "summary": name + "-" + level} for n, level in enumerate(held)}))
        for name, held in levels.items():
            for only in store.ALARMS_ONLY:
                wanted = [name + "-" + level for level in held if only == "alarms" or level == only.rstrip("s")]
                assert summaries(s.events(tenants[name], only=only)) == wanted, (name, only)
                assert s.events(tenants[name], only=only, count=True) == len(wanted), (name, only)


# --- the page's own parts ---

def table_of(text, which):
    return between(text, '<table class="fleet alerts %s"' % which, "</table>")


def cells_of(text, which, heads):
    """The rows of one of the two lists: [{cells: {head: its words in sight}, more: {label: its words}, row: its
    markup}], in their order."""
    table = table_of(text, which)
    assert [html.unescape(h) for h in re.findall(r"<th [^>]*>([^<]*)</th>", table)] == heads
    rows = []
    for row in re.findall(r"<tr class=\"[a-z-]*\">.*?</tr>", table, re.S):
        assert row.count("<details") == 1
        shown, more = re.sub(r"<details.*?</details>", "", row, flags=re.S), between(row, "<dl>", "</dl>")
        cells = [said(cell) for cell in re.findall(r"<td[^>]*>(.*?)</td>", shown, re.S)]
        labels = re.findall(r'<td data-label="([^"]*)">', shown)
        assert labels == [h for h in heads if h != "Open"] and len(cells) == len(heads)   # so many, and no more
        rows.append({"cells": dict(zip(heads, cells)), "row": row, "more": {
            said(dt): said(dd) for dt, dd in re.findall(
                r"<dt[^>]*>(.*?)</dt><dd[^>]*>(.*?)</dd>", more, re.S)}})
    return rows


def alerts(text):
    return cells_of(text, "from-endpoints", HEADS)


def servers(text):
    return cells_of(text, "from-server", SERVER_HEADS)


def happened(text):
    """The rows of the endpoints' list, by the first word of what happened."""
    return [r["cells"]["What happened"].split()[0] for r in alerts(text)]


def head_of(text):
    return html.unescape(between(text, '<h2 id="list">', "</h2>"))


def filters_of(text):
    """The filters: [(the link's words, its address)], and those marked."""
    nav = between(text, '<nav aria-label="%s">' % words.FLEET_FILTERS, "</nav>")
    links = re.findall(r'<a href="([^"]*)"([^>]*)>([^<]*)</a>', nav)
    assert all(('class="here"' in rest) == ('aria-current="true"' in rest) for _to, rest, _said in links)
    return [(html.unescape(said_), html.unescape(to)) for to, _rest, said_ in links], [
        html.unescape(said_) for _to, rest, said_ in links if "here" in rest]


def pager(text, which):
    """The links beneath one of the two lists: {their words: their address}."""
    past = text.split('<table class="fleet alerts %s"' % which, 1)[1].split("</table>\n</div>", 1)[1].lstrip()
    if not past.startswith('<p class="pager">'):
        return {}
    return {said_: html.unescape(to) for to, said_ in re.findall(r'<a href="([^"]*)">([^<]*)</a>',
                                                                past.split("</p>", 1)[0])}


def every_way(alpha):
    kept(alpha["store"], alpha["tenant"], "a-server.example", "run-a")
    return [word for word, _kind, _more, under in WAYS if under][::-1]   # as All shows them: the newest first


# --- O-2: two lists, kept apart, with short heads ---

def test_the_two_lists_stand_in_today_s_order_with_short_heads_and_their_sentences_whole_in_about(alpha):
    text = alpha["client"].get("/findings").text
    assert re.findall(r"<h2 id=[^>]*>([^<]*)</h2>", body(text)) == ["From this server", "From the endpoints, 0"]
    for sentence in (words.SERVER_FINDINGS, words.ENGINE_FINDINGS, words.ALERTS_FILTERS_SAID,
                     words.findings_intro(web.ALARM_KINDS)):
        assert escaped(sentence) in about(text) and escaped(sentence) not in body(text)


# --- O-3: a row from the endpoints ---

def test_a_row_from_the_endpoints_shows_five_things_and_the_rest_in_its_more(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    lines_of(s, tenant, alpha["tmp"], "a-server.example", at(), [
        finding(at(), "a <b>high</b> thing", path="/srv/made-up/of a name"), ("hole", at(), "a notifier"),
        finding(at(), "a low thing", "low")])
    lines_of(s, tenant, alpha["tmp"], "b-server.example", at(), [("watch", at(), None), finding(
        at(), "a medium thing", "medium")], skip=(1,))   # it breaks its record
    (high, hole, low, medium) = s.events(tenant, alarmed=True)
    at.t += 185
    text = alpha["client"].get("/findings").text
    rows = alerts(text)
    when = "3 min ago 2026-11-28 10:00:00 +00:00"
    assert [r["cells"] for r in rows][1:] == [
        {"What it is": "Alarm Low", "What happened": "a low thing RULE-4", "Endpoint": "a-server.example",
         "Received": when, "Open": "Open"},
        {"What it is": "Hole in capture", "What happened": rows[2]["cells"]["What happened"],
         "Endpoint": "a-server.example", "Received": when, "Open": "Open"},
        {"What it is": "Alarm High", "What happened": "a <b>high</b> thing RULE-2",
         "Endpoint": "a-server.example", "Received": when, "Open": "Open"}]
    assert rows[0]["cells"]["What it is"] == "Alarm Medium Record broken"   # P-2: in sight, with its mark
    assert '<span class="also"><span title="BREAK"><span class="state state-break">' in rows[0]["row"]
    assert rows[0]["row"].startswith('<tr class="row-break">')
    assert all(r["row"].startswith('<tr class="row-alarm">') for r in rows[1:])
    assert "a notifier" in rows[2]["cells"]["What happened"]
    assert "<b>high" not in text
    labels = ["Number", "Record", "Kind", "Severity", "Techniques", "Time on the endpoint", "What it is about"]
    for row, line in zip(rows, (medium, low, hole, high)):
        shown = web.shown(line)
        more = row["more"]
        assert list(more) == labels and more["Number"] == str(line["seq"])
        assert more["Kind"] == shown["kind"] + (" Alarm" if line is hole else "")   # the exact word
        assert more["Severity"] == shown["severity"] != ""   # as it came: a hole's too (P-5)
        assert more["Time on the endpoint"] == "2026-11-28 10:00:00 +00:00"
        assert more["What it is about"] == (shown["subject"] or "-")
        none = words.LINE_NOT_READ if shown["techniques"] is None else words.TECHNIQUES_NONE
        assert more["Techniques"] == (", ".join(shown["techniques"] or ()) or none)
        assert more["Record"] == ("Record broken " + words.break_why("names") if line is medium else
                                  words.CONTINUES)
        for older in (words.SEQ, words.CHAIN, words.TIME, words.SUBJECT):   # and each older word, as a title
            assert 'title="%s"' % escaped(older) in row["row"], older
    assert '<span title="ALARM"><span class="state state-alarm">Alarm</span></span>' in rows[3]["row"]
    assert '<span class="sev sev-high" title="Severity: high">High</span>' in rows[3]["row"]
    assert '<span class="mark unseen" title="ALARM"></span> Hole in capture' in rows[2]["row"]   # not seen
    assert '<span title="BREAK">' in rows[0]["row"]
    for older in (words.SEVERITY, words.SUMMARY, words.RECEIVED):
        assert '<th scope="col" title="%s">' % escaped(older) in table_of(text, "from-endpoints"), older
    visible = said(re.sub(r"<summary.*?</summary>", "", body(text), flags=re.S))
    for exact in words.STATES.values():   # none in capitals in sight
        assert not re.search(r"\b%s\b" % exact, visible), exact


def test_what_happened_is_never_empty_and_a_line_of_a_kind_not_known_is_whole_in_its_more(alpha):
    s, tenant = alpha["store"], alpha["tenant"]
    s.endpoint_heard(tenant, "a-server.example", fx.ENGINE_VERSION, "none", [], alpha["clock"](), beat=3600)
    long_ = "x" * 400
    lines = chained("run-n", ["watch", "a-kind-nobody-knows", "finding", "finding"], said={
        1: {"alarm": True, "a": long_}, 3: {"severity": "a level nobody knows", "summary": "y" * 400}})
    send(s, tenant, "a-server.example", "sent-n", lines)
    last, plain, odd = alerts(alpha["client"].get("/findings").text)
    begins = odd["cells"]["What happened"]
    assert begins.startswith('The line gives no summary. It begins: {"a":"xxx') and begins.endswith("...")
    assert len(begins) <= web.SAID_MOST
    assert odd["more"][words.LINE] == lines[1].decode("ascii")   # whole, and only there
    assert plain["cells"] == dict(plain["cells"], **{
        "What it is": "Alarm Other severity", "What happened": "The line gives no summary."})
    assert words.LINE not in plain["more"] and plain["more"]["Severity"] == "-"
    assert last["cells"]["What it is"] == "Alarm Other severity"
    assert last["more"]["Severity"] == "a level nobody knows"   # as it said it, in no word of ours
    assert last["cells"]["What happened"] == "y" * 400   # a summary is whole in sight, and cut in a label alone
    assert 'aria-label="Open: %s..."' % ("y" * 237) in last["row"]


@pytest.mark.parametrize("blank", ["", " ", " " * 300, "\t\n ", "\u00a0\u2003\u3000", "\u200b\u200e\ufeff",
                                   "\x00\x7f", "\u3164\uffa0\u115f\u1160", "\u2800" * 3, "\ufe0f\U000e0100",
                                   "\u034f\u17b4\u180b\u2065", "\U00013441\U0001d159"])   # R-1: the last five
def test_a_summary_that_shows_nothing_is_none_and_no_label_is_blank(alpha, blank):
    """P-5: on the Alerts list, and in the Overview's rows of the same line. R-1: the fillers, the blanks and the
    selectors that Unicode counts as letters, symbols or marks among them."""
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    s.endpoint_heard(tenant, "a-server.example", fx.ENGINE_VERSION, "none", [], alpha["clock"](), beat=3600)
    send(s, tenant, "a-server.example", "sent-b", chained("run-b", ["finding"], said={
        0: {"summary": blank, "severity": "high"}}))
    text = c.get("/findings").text
    (row,) = alerts(text)
    assert row["cells"]["What happened"] == words.no_summary() == "The line gives no summary."
    for label in ("More", "Open"):
        assert 'aria-label="%s: The line gives no summary."' % label in row["row"]
    assert 'aria-label="Open: finding"' in c.get("/overview").text
    shown = web.shown(s.events(tenant)[0])
    assert web.summary_of(dict(shown, summary=blank + "x")) == blank + "x"   # one that shows a thing is whole
    assert web.summary_of(dict(shown, summary="\ud800")) == "\ud800"   # and so is one the page marks (E-1)


def test_a_label_is_cut_before_it_is_judged_and_is_never_of_dots_alone(alpha):
    """R-1: a summary that first shows something past what a label holds is whole in sight; U-6: so its labels
    do not say that the line gives none, but begin where it first shows something. Its spaces are one each."""
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    s.endpoint_heard(tenant, "a-server.example", fx.ENGINE_VERSION, "none", [], alpha["clock"](), beat=3600)
    late, spaced, long_ = "\u200b" * 300 + "late", " " * 300 + "spaced  out", "y" * 400
    send(s, tenant, "a-server.example", "sent-b", chained("run-b", ["finding"] * 3, said={
        n: {"summary": summary, "severity": "high"} for n, summary in enumerate((late, spaced, long_))}))
    text, overview = c.get("/findings").text, c.get("/overview").text
    rows = alerts(text)[::-1]
    assert rows[0]["cells"]["What happened"] == late and web.SAID_MOST == 240
    for row, label in zip(rows, ("late", "spaced out", "y" * 237 + "...")):
        assert re.findall(r'aria-label="(?:More|Open): ([^"]*)"', row["row"]) == [label, label]
    assert re.findall(r'aria-label="Open: ([^"]*)"', overview) == ["y" * 237 + "...", "spaced out", "late"]
    for text_, wanted in (("a  b ", "a b"), ("x" * 240, "x" * 240), ("x" * 241, "x" * 237 + "..."),
                          ("\u3164" * 238 + "x", "\u3164" * 238 + "x"), ("\u3164" * 240 + "x", "x"),
                          ("\u3164" * 240, ""), ("...", "..."), ("", "")):
        assert web.label_of(text_) == wanted


# --- P-1: a word in sight is the word its filter holds ---

def test_a_severity_that_is_not_the_filter_s_own_word_is_said_as_other_and_counted_under_none(url, clock):
    s, code, application = made(url)
    try:
        c = client(application)
        assert first_run(c, code).status_code == 200
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        tenant = s.tenant_named("Alpha organisation")
        s.endpoint_heard(tenant, "a-server.example", fx.ENGINE_VERSION, "none", [], clock(), beat=3600)
        sent = ["high", "medium", "low", "High", "Medium", "Low", "HIGH", "MEDIUM", "LOW", "info", "none",
                "hole", "<b>", chr(0x0639) + chr(0x0627) + chr(0x0644), "very high", "x" * 3000,   # as they came
                7, True, ["high"], None,   # no text: as the line writes it; and none at all
                " high", "high ", "high\u200b", "very  high",   # R-1: like a word, and not it
                "", "   ", "\u200b", "\u3164\u2800"]   # R-1: what shows nothing
        assert len(sent) == 28
        as_more = {16: "7", 17: "true", 18: '["high"]', 19: "-"}
        as_more.update({n: '"%s" (%s)' % (sent[n], words.SEVERITY_UNSEEN) for n in range(20, 24)})
        as_more.update({n: '"%s" (%s)' % (sent[n], words.SEVERITY_EMPTY) for n in range(24, 28)})
        send(s, tenant, "a-server.example", "sent-a", chained("run-a", ["finding"] * len(sent), said={
            n: {"summary": "n-%d" % n, "severity": severity} for n, severity in enumerate(sent)}))
        text = c.get("/findings").text
        rows = alerts(text)[::-1]
        assert head_of(text) == "From the endpoints, %d" % len(sent) and len(rows) == len(sent)
        for n, (row, severity) in enumerate(zip(rows, sent)):
            own = {"high": "High", "medium": "Medium", "low": "Low"}.get(severity) if n < 3 else None
            assert row["cells"]["What it is"] == "Alarm " + (own or "Other severity"), severity
            assert ('<span class="mark unseen" aria-hidden="true"></span> Other severity' in row["row"]) == (
                own is None), severity
            whole = re.search(r'<dt>Severity</dt><dd class="as-came">(.*?)</dd>', row["row"]).group(1)
            assert html.unescape(re.sub("<[^>]*>", "", whole)) == as_more.get(n, severity), n   # each space of it
        assert ".alerts .as-came { white-space: pre-wrap; }" in css()   # and each is seen
        for level, word in (("high", "High"), ("medium", "Medium"), ("low", "Low")):
            page = c.get("/findings?show=" + level).text
            assert head_of(page) == "%s alarms from the endpoints, 1" % word
            (row,) = alerts(page)
            assert row["cells"]["What it is"] == "Alarm " + word and row["more"]["Severity"] == level
        assert escaped(words.ALERTS_FILTERS_SAID) in about(text)
        for said_ in ('"Other severity"', "but not a hole's own", "said as empty"):   # R-1
            assert said_ in words.ALERTS_FILTERS_SAID
    finally:
        s.close()


def test_a_hole_reads_a_level_or_another_severity_beside_it_only_where_it_sent_one(alpha):
    every_way(alpha)
    c = alpha["client"]
    rows = {r["cells"]["What happened"]: r for r in alerts(c.get("/findings?show=holes").text)}
    assert {name: (r["cells"]["What it is"], r["more"]["Severity"]) for name, r in rows.items()} == {
        "f-hole": ("Hole in capture", "hole"), "m-high-hole": ("Hole in capture High", "high"),
        "r-capital-hole": ("Hole in capture Other severity", "High")}


# --- O-4: a row from this server ---

def test_a_row_from_this_server_shows_four_things_in_plain_words_and_the_rest_in_its_more(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]

    def heard_(**given):
        s.endpoint_heard(tenant, "a-server.example", fx.ENGINE_VERSION, "none", [], at(), beat=300, **given)
    heard_(identity=test_identity.said())
    at.t += 901
    assert s.silences(tenant, at()) == 1
    heard_(identity=test_identity.said(host="another-host.example"))
    s.gap_add(tenant, "a-server.example", "a made-up <gap>", at())
    s.group_add(tenant, LAB, "lab", at(), WHO)
    s.console_finding(tenant, "a detail of a start", at())
    held = {r["kind"]: r for r in s.findings(tenant)}
    at.t += 61
    c = client(alpha["app"])
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    text = c.get("/findings").text
    rows = servers(text)
    assert [r["cells"]["What it is"] for r in rows] == [
        "The console's own settings: a start that fell back", "Group or policy changed",
        "Gap in the engine's file", "Heard again", "Changed what it says of its machine", "Silent"]
    kinds = [store.CONSOLE, store.POLICY, store.GAP, store.HEARD_AGAIN, store.IDENTITY_CHANGED, store.SILENT]
    marks = ["alarm", None, "alarm", "active", None, "silent"]   # E-4: a note wears no mark
    for row, kind, mark in zip(rows, kinds, marks):
        cells, more, line = row["cells"], row["more"], held[kind]
        assert cells["Endpoint"] == (line["endpoint"] or words.ATTENTION_CONSOLE), kind
        assert (line["endpoint"] is None) == ("/endpoint?" not in row["row"]), kind
        assert cells["When"] == "1 min ago 2026-11-28 10:15:01 +00:00", kind
        assert cells["What was said"] == (line["detail"] or "-"), kind
        assert list(more) == ["Number", "Last heard before", "Reports every"], kind
        assert more["Number"] == str(line["seq"]), kind
        assert more["Last heard before"] == ("2026-11-28 10:00:00 +00:00" if line["heard"] else "-"), kind
        assert more["Reports every"] == ("5 min" if line["beat"] else "-"), kind
        exact = "%s: %s" % (words.STATES[mark or "active"], words.finding_kind(kind))
        assert 'title="%s"' % escaped(exact) in row["row"], kind
        assert re.findall(r'class="state state-([a-z]+)"', row["row"]) == ([mark] if mark else []), kind
    assert held[store.SILENT]["heard"] and "300 s" in rows[5]["row"]   # its older form, as a title
    for older in (words.SEQ, words.LAST_HEARD, words.BEAT):
        assert 'title="%s"' % escaped(older) in rows[0]["row"], older
    assert escaped(words.server_findings_count(6, 3)) in body(text)


def test_every_kind_of_the_server_s_own_has_a_plain_word_of_its_own_and_none_is_in_capitals():
    plain = {kind: words.server_plain(kind) for kind in store.FINDING_KINDS}
    assert len(set(plain.values())) == len(plain)
    for kind, word in plain.items():
        assert word[0].isupper() and not word.isupper() and kind in words.FINDING_KINDS, kind
    assert {k: plain[k] for k in words.SERVER_PLAIN} == {
        "silent": "Silent", "heard again": "Heard again", "gap": "Gap in the engine's file",
        "identity changed": "Changed what it says of its machine", "policy": "Group or policy changed"}   # O-4


# --- O-5: the filters, the head and the pages ---

def under(only):
    """The lines of WAYS a filter's list shows, the newest first."""
    return [word for word, _kind, _more, filters in WAYS if only in filters][::-1]


def test_each_filter_is_a_link_of_its_own_marked_and_said_in_the_list_s_head(alpha):
    order = every_way(alpha)
    alpha["store"].gap_add(alpha["tenant"], "a-server.example", "a made-up gap", alpha["clock"]())
    c = alpha["client"]
    links, here = filters_of(c.get("/findings").text)
    assert [w_ for w_, _to in links] == FILTERS and here == ["All"]
    assert [to for _w, to in links] == ["/findings"] + ["/findings?show=" + only for only in words.ALERTS_SHOWN]
    heads = ["From the endpoints, 14", "High alarms from the endpoints, 3",
             "Medium alarms from the endpoints, 1", "Low alarms from the endpoints, 2",
             "Holes in capture from the endpoints, 3"]
    for (link, to), only, head in zip(links, LISTS, heads):
        page = c.get(to)
        assert page.status_code == 200 and filters_of(page.text) == (links, [link]), to
        assert head_of(page.text) == head, to
        assert happened(page.text) == (order if only is None else under(only)), to
        assert len(servers(page.text)) == 1, to   # the server's own list is no filter's
        assert "<script" not in page.text and " style=" not in page.text


def test_the_address_of_the_counts_of_alarms_answers_as_the_whole_list_with_all_marked(alpha, monkeypatch):
    """P-3."""
    c = alpha["client"]
    assert c.get("/findings?show=alarms").text.split("<main")[1] == c.get("/findings").text.split("<main")[1]
    every_way(alpha)
    for size in (200, 2):
        monkeypatch.setattr(web, "PAGE", size)
        for place in ("", "before=5", "before=1"):
            text = c.get("/findings?show=alarms&" + place).text
            assert text.split("<main")[1] == c.get("/findings?" + place).text.split("<main")[1], place
            assert filters_of(text)[1] == ["All"] and head_of(text) == "From the endpoints, 14", place


def test_the_pages_keep_the_filter_both_ways_and_the_head_says_how_many_of_all(alpha, monkeypatch):
    order = every_way(alpha)
    for n in range(3):
        alpha["store"].gap_add(alpha["tenant"], "a-server.example", "gap %d" % n, alpha["clock"]())
    monkeypatch.setattr(web, "PAGE", 2)
    c = alpha["client"]
    for only in LISTS:
        first = "/findings" + ("?show=" + only if only else "")
        wanted, seen, to = order if only is None else under(only), [], first
        while to:
            text = c.get(to).text
            seen += happened(text)
            assert head_of(text) == words.fleet_count(words.alerts_list(only), len(wanted)), to
            assert filters_of(text)[1] == [words.ALERTS_SHOWN[only][0] if only else "All"], to
            links = pager(text, "from-endpoints")
            assert links.get(words.NEWER) == (first if to != first else None), to
            assert [r["cells"]["What was said"] for r in servers(text)] == ["gap 2", "gap 1"], to
            to = links.get(words.OLDER)
        assert seen == wanted, only   # each once, and no other
        older = pager(c.get(first).text, "from-server")   # the server's list goes on, and the filter stands
        assert list(older) == [words.OLDER]
        text = c.get(older[words.OLDER]).text
        assert [r["cells"]["What was said"] for r in servers(text)] == ["gap 0"]
        assert happened(text) == wanted[:2]
        assert filters_of(text)[1] == [words.ALERTS_SHOWN[only][0] if only else "All"]
        assert pager(text, "from-server") == {words.NEWER: first}


def test_an_unknown_filter_is_refused_in_words_and_nothing_of_it_reaches_a_read(alpha, monkeypatch):
    every_way(alpha)
    asked = []
    for name in ("events", "findings", "findings_count"):
        real = getattr(store.Store, name)
        monkeypatch.setattr(store.Store, name, lambda self, *given, _r=real, _n=name, **named: asked.append(
            named.get("only", _n)) or _r(self, *given, **named))
    for query in ("?show=made-up", "?show=ALARMS", "?show=info", "?show=all", "?show=high%20",
                  "?show=high' or '1'='1", "?show=%00", "?show=made-up&before=3&server_before=1"):
        page = alpha["client"].get("/findings" + query)
        assert page.status_code == 400 and escaped(words.ALERTS_FILTER_UNKNOWN) in body(page.text), query
        assert "made-up" not in page.text and "or &#39;1" not in page.text
        assert "<table" not in page.text and 'id="list"' not in page.text   # no list, and none said
        assert [w_ for w_, _to in filters_of(page.text)[0]] == FILTERS and filters_of(page.text)[1] == []
        assert escaped(words.TIMER_NEVER) in page.text and strip(page.text) is not None   # rule 4
    assert asked == []
    assert alpha["client"].get("/findings?show=high").status_code == 200
    assert asked == ["high", "findings", "findings_count"]


def test_a_count_not_read_is_said_never_a_number_and_a_busy_store_ends_the_page(alpha, monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    every_way(alpha)
    monkeypatch.setattr(web, "PAGE", 2)
    c, real, fault = alpha["client"], store.Store.events, [store.StoreError("a detail of the store")]
    whole = c.get("/findings?show=high").text

    def read(self, *given, **named):
        if named.get("count"):
            raise fault[0]
        return real(self, *given, **named)
    monkeypatch.setattr(store.Store, "events", read)
    for _again in range(2):
        page = c.get("/findings?show=high")
        assert page.status_code == 200 and "a detail" not in page.text
        assert head_of(page.text) == "High alarms from the endpoints"   # no number, neither nought
        assert escaped(words.ALERTS_COUNT_UNREAD) in body(page.text)
        assert happened(page.text) == happened(whole) == under("high")[:2]
        assert pager(page.text, "from-endpoints") == pager(whole, "from-endpoints")
    text = c.get("/findings?show=medium").text   # each of them is here: no count is asked for
    assert head_of(text) == "Medium alarms from the endpoints, 1"
    lines = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert lines == [words.LOG_ALERTS_COUNT_UNREAD % "StoreError"] and alpha["tenant"] not in lines[0]
    fault[0] = store.Busy(store.BUSY_SAID)
    page = c.get("/findings?show=high")
    assert page.status_code == 503 and escaped(words.STORE_BUSY) in page.text


# --- O-6: where Open leads ---

def test_open_leads_to_the_endpoint_s_own_page_with_this_very_line_the_first_of_its_lines(alpha, monkeypatch):
    s, tenant, at, c = alpha["store"], alpha["tenant"], alpha["clock"], alpha["client"]
    for name in ("a-server.example", "b & c/?.example"):
        s.endpoint_heard(tenant, name, fx.ENGINE_VERSION, "none", [], at(), beat=3600)
        send(s, tenant, name, "sent-" + name[0], chained("run-" + name[0], ["finding"] * 4, said={
            n: {"summary": "%s-%d" % (name[0], n)} for n in range(4)}))
    monkeypatch.setattr(web, "PAGE", 3)
    seen, to = [], "/findings"
    while to:
        text = c.get(to).text
        for row in alerts(text):
            opens = html.unescape(re.search(r'<a class="open" href="([^"]*)"', row["row"]).group(1))
            assert opens.startswith("/endpoint?name=") and "&before=" in opens and opens.endswith("#lines")
            page = c.get(opens)
            assert page.status_code == 200
            section = page.text.split('<section class="part" id="lines"')[1]   # R-5: the page opens there
            first = section.split("<tbody>", 1)[1].split("</tr>", 1)[0]
            seen.append(row["cells"]["What happened"])
            assert seen[-1] in first and '<dd class="num">%s</dd>' % row["more"]["Number"] in first, seen[-1]
            older = re.search(r'<a href="(/endpoint\?[^"]*before=[0-9]+#lines)">%s</a>' % words.OLDER, page.text)
            assert (older is not None) == (section.count('<tr class="row-alarm">') == 3 and seen[-1][-1] == "3")
            if older:   # the form of an address that page itself gives
                assert re.sub("[0-9]+#", "#", html.unescape(older.group(1))) == re.sub("[0-9]+#", "#", opens)
        to = pager(text, "from-endpoints").get(words.OLDER)
    assert sorted(seen) == ["%s-%d" % (name, n) for name in "ab" for n in range(4)]


# --- O-7: nothing to show; no verdict of calm ---

def empty_of(text, which, heads):
    table = table_of(text, which)
    assert [html.unescape(h) for h in re.findall(r"<th [^>]*>([^<]*)</th>", table)] == heads   # its head stays
    cell = between(table, '<td colspan="%d" class="none">' % len(heads), "</td>")
    assert "notice" not in cell and "seen" not in cell   # plain words, in the colour of no state
    return said(cell), [html.unescape(to) for to in re.findall(r'<a href="([^"]*)"', cell)]


def test_an_empty_list_keeps_its_head_and_says_why_and_a_filter_gives_one_link_that_clears_it(alpha):
    c = alpha["client"]
    text = c.get("/findings").text
    assert empty_of(text, "from-server", SERVER_HEADS) == (words.SERVER_FINDINGS_NONE, [])
    assert empty_of(text, "from-endpoints", HEADS) == (words.FINDINGS_NONE, [])
    for only in words.ALERTS_SHOWN:
        text = c.get("/findings?show=" + only).text
        assert empty_of(text, "from-endpoints", HEADS) == ("%s %s" % (
            words.ALERTS_NONE_MATCH, words.FLEET_CLEAR), ["/findings"]), only
        assert head_of(text).endswith(", 0") and pager(text, "from-endpoints") == {}, only
    every_way(alpha)
    alpha["store"].gap_add(alpha["tenant"], "a-server.example", "a made-up gap", alpha["clock"]())
    text = c.get("/findings?show=high&before=1&server_before=1").text   # past the end: never that it holds none
    none = "%s %s" % (words.ALERTS_NONE_OLDER, words.NEWER)
    assert empty_of(text, "from-endpoints", HEADS) == (none, ["/findings?show=high"])
    assert empty_of(text, "from-server", SERVER_HEADS) == (none, ["/findings?show=high"])
    assert words.FINDINGS_NONE not in text and words.SERVER_FINDINGS_NONE not in text
    assert head_of(text) == "High alarms from the endpoints, 3"


# --- O-8: the page's widths, by the stylesheet's own words; how it looks is judged by the Table ---

def test_the_two_lists_fit_the_page_by_the_stylesheet_s_own_widths(alpha):
    text = css()
    rem = float(re.search(r"html \{ font-size: ([0-9.]+)px; \}", text).group(1))
    side = float(re.search(r"\.frame \{ display: grid; grid-template-columns: ([0-9.]+)rem", text).group(1))
    wide = float(re.search(r"\.main \{[^}]*padding: [0-9.]+rem ([0-9.]+)rem", text).group(1))
    narrow = float(re.search(r"  \.main \{ padding: [0-9.]+rem ([0-9.]+)rem", text).group(1))
    block = float(re.search(r"@container \(max-width: ([0-9.]+)rem\) \{\n  \.fleet-list", text).group(1))
    at_1366, at_420 = 1366 / rem - side - 2 * wide, 420 / rem - 2 * narrow
    fleet = dict(re.findall(r"\n\.fleet th:nth-child\(([0-9])\) \{ width: ([0-9.]+)rem; \}", text))
    part = text.split("/* the Alerts page's two lists", 1)[1].split("/* the pages before", 1)[0]
    above, beside = (float(one) for one in re.search(   # a label above its value there, and beside it past it
        r"@container \(min-width: ([0-9.]+)rem\) and \(max-width: ([0-9.]+)rem\) \{", part).groups())
    assert block < above < block + 0.1 and beside < at_1366 - 1   # with a bar to scroll by, at 1366, beside it
    for which, columns, fluid in (("from-endpoints", 5, "2"), ("from-server", 4, "4")):
        own = r"\n\.%s th:nth-child\(([0-9])\) \{ width: ([0-9.]+|auto)(?:rem)?; \}" % which
        widths = dict(fleet, **dict(re.findall(own, text)))
        fixed = sum(float(widths[str(n)]) for n in range(1, columns + 1) if str(n) != fluid)
        assert widths.get(fluid, "auto") == "auto"
        assert at_1366 > block > fixed + 15 and at_1366 - fixed > 24, which   # what is left for what happened
        assert beside - fixed - 1.6 - 9.8 > 12 and block - fixed - 1.6 > 12, which   # a whole time in "More"
    assert "nowrap" not in part and "text-overflow" not in part and "overflow: hidden" not in part
    assert ".alerts .row-more dl { width: auto; }" in part   # opened: in its own column, over no other
    assert ".alerts .across { grid-column: 1 / -1; }" in part
    assert ".alerts tbody tr:not(.row-break) > :first-child { box-shadow: none; }" in part   # P-2: its bar
    assert "  .alerts tbody tr.row-break { box-shadow: inset 3px 0 0 var(--unseen); }" in part   # a block's too
    phone = float(re.search(r"@container \(max-width: ([0-9.]+)rem\) \{", part).group(1))
    assert at_420 < phone < block and "position: static; display: block" in part   # a value has its own line
    page = alpha["client"].get("/findings").text
    assert page.count('<div class="fleet-list">\n<table class="fleet alerts ') == page.count("<table") == 2


# --- O-9: the count of alarms, and the list it opens ---

def test_the_count_of_alarms_opens_the_list_that_holds_them(alpha):
    order = every_way(alpha)
    s, tenant = alpha["store"], alpha["tenant"]
    s.gap_add(tenant, "a-server.example", "a made-up gap", alpha["clock"]())
    s.group_add(tenant, LAB, "lab", alpha["clock"](), WHO)   # the server's own, and no alarm
    said_, _mark, _exact, to = strip(alpha["client"].get("/overview").text)[0]
    text = alpha["client"].get(to).text
    assert to == "/findings?show=alarms" and filters_of(text)[1] == ["All"] and happened(text) == order   # P-3
    of_server = [r for r in servers(text) if "state-alarm" in r["row"]]
    assert said_ == words.strip_alarms(len(order) + len(of_server)) == words.strip_alarms(15)
    assert strip(text)[0] == (said_, "alarm", "ALARM", to)


def test_the_endpoint_s_page_shows_its_two_tables_in_these_lists_own_rows(alpha):
    """ADR-0029 R-4, R-5, in place of O-9: the same rows without the endpoint's cell and without "Open"; what is
    of that page alone is held by tests/test_endpoint_page.py."""
    order = every_way(alpha)
    alpha["store"].gap_add(alpha["tenant"], "a-server.example", "a made-up gap", alpha["clock"]())
    own = alpha["client"].get("/endpoint?name=a-server.example").text
    both = alpha["client"].get("/findings").text
    for which, heads, without in (("from-endpoints", HEADS, ("Endpoint", "Open")),
                                  ("from-server", SERVER_HEADS, ("Endpoint",))):
        table = '<table class="fleet alerts own %s"' % which
        assert own.count(table) == 1
        rows = cells_of(own.replace(table, table.replace(" own", "")), which, [
            h for h in heads if h not in without])
        if which == "from-endpoints":   # its lines that carry no alarm are there too, and on no list of alarms
            assert len(rows) == len(WAYS) > len(order)
            rows = [r for r in rows if 'class="row-alarm"' in r["row"]]
        listed = cells_of(both, which, heads)
        assert [r["more"] for r in rows] == [r["more"] for r in listed] and rows
        assert [r["cells"] for r in rows] == [
            {h: v for h, v in r["cells"].items() if h not in without} for r in listed]


# --- rule 11 ---

def test_the_head_counts_past_two_hundred_and_counts_no_other_customer_s(url, clock):
    """P-5: past a page the head's number is the store's own count, and it is of the one customer alone."""
    s, code, application = made(url)
    try:
        a = client(application)
        assert first_run(a, code).status_code == 200
        one, two = s.tenant_named("Alpha organisation"), store.new_tenant_id()
        s.tenant_add(two, "Beta organisation", clock())
        assert sign_in(a, "Alpha organisation", "alpha-admin").status_code == 303
        for tenant, name, high in ((one, "alpha", 203), (two, "beta", 230)):
            s.endpoint_heard(tenant, name + "-server.example", fx.ENGINE_VERSION, "none", [], clock(),
                             beat=3600)
            levels = ["low", "medium"] + ["high"] * high + ["hole"]
            said_ = {n: {"severity": level, "summary": "%s-%d" % (name, n)} for n, level in enumerate(levels)}
            lines = chained(name + "-run", ["finding"] * (len(levels) - 1) + ["hole"], said=said_)
            assert {got["answer"] for got in send(s, tenant, name + "-server.example", "sent-1", lines)} == {
                "taken"}
        assert web.PAGE == 200
        for query, head, first, left in (("", "From the endpoints, 206", 200, 6),
                                         ("?show=high", "High alarms from the endpoints, 203", 200, 3),
                                         ("?show=low", "Low alarms from the endpoints, 1", 1, 0),
                                         ("?show=holes", "Holes in capture from the endpoints, 1", 1, 0)):
            text = a.get("/findings" + query).text
            assert head_of(text) == head and len(alerts(text)) == first and "beta-" not in text, query
            older = pager(text, "from-endpoints").get(words.OLDER)
            assert (older is None) == (left == 0), query
            if older:
                text = a.get(older).text
                assert head_of(text) == head and len(alerts(text)) == left and "beta-" not in text, query
    finally:
        s.close()


def test_a_second_customer_s_alerts_are_on_no_list_of_the_first(url, clock):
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
        for tenant, name, times in ((one, "alpha", 1), (two, "beta", 2)):
            s.endpoint_heard(tenant, name + "-server.example", fx.ENGINE_VERSION, "none", [], clock(),
                             beat=3600)
            for run in range(times):
                send(s, tenant, name + "-server.example", "sent-%d" % run, chained("%s-run-%d" % (name, run), [
                    "finding", "finding", "finding", "hole"], said={n: {
                        "severity": level, "summary": "%s-%s" % (name, level)} for n, level in enumerate((
                            "high", "medium", "low", "hole"))}))
            s.gap_add(tenant, name + "-server.example", name + "-gap", clock())
        for query, held in (("", 4), ("?show=alarms", 4), ("?show=high", 1), ("?show=medium", 1),
                            ("?show=low", 1), ("?show=holes", 1)):
            for c, name, other, times in ((a, "alpha", "beta-", 1), (b, "beta", "alpha-", 2)):
                text = c.get("/findings" + query).text
                assert head_of(text).endswith(", %d" % (held * times)), (query, name)
                assert len(alerts(text)) == held * times and len(servers(text)) == 1, (query, name)
                assert {w_.split("-")[0] for w_ in happened(text)} == {name}, (query, name)
                assert other not in text, (query, name)
        text = a.get("/findings?before=99&server_before=99").text   # a number past its own
        assert "beta-" not in text and len(alerts(text)) == 4
    finally:
        s.close()
