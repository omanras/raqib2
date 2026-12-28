"""ADR-0029 Amendments D and E (P15.2, P15.2b): the Overview, the page a sign-in into a customer lands on. Where
it is and who reads it (D-1); each part with something to show, with nothing, and where its read fails (D-2
to D-7, rule 4); the strip's alarms, read once for a page (D-8); the place marked on a page that is no place
(B-5); two columns and one (D-9); and that a second customer's counts and rows are on no page of the first
(D-10, rule 11). On SQLite and on each database that RAQIB2_TEST_DATABASES names where a store is read by
more than one tenant. How the page looks is judged by no test: none reads a picture."""

import ast
import html
import inspect
import logging
import os
import re

import pytest
from cryptography.fernet import Fernet

import server_fixtures as fx
import test_identity
import test_output
from raqib2.server import store, web, words
from test_console_frame import HEADING, TAG, about, between, body, counts, css, heard, side, strip
from test_server_provider import provider_installation, turn_on
from test_stores_p103 import keys   # noqa: F401
from test_server_web import (PAGES, PASSWORD, add_account, alpha, client, clock, escaped,  # noqa: F401
                             fast_digests, first_run, form_of, made, sign_in)

ROW = re.compile(r'<li class="need" title="([^"]*)">(.*?)</li>', re.S)
PARTS = {"needs": words.ATTENTION, "unseen": words.UNSEEN, "glance": words.GLANCE, "latest": words.LATEST,
         "started": words.STARTED}
DAY = 24 * 3600
SILENT, BROKEN = "/fleet?show=silent", "/fleet?show=broken"   # M-3: the lists the counts of each open
ALARMS, HOLES = "/findings?show=alarms", "/findings?show=holes"   # O-9, P-4: and the counts of alarms, of holes
IDENTITY = test_identity.said()
READS = ("alarms", "events", "findings", "endpoints", "policy_states", "places_overview", "output", "passed")


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def part(text, name):
    """One part of the page, by its heading's own name; None where the page does not have it."""
    found = re.findall(r'<section class="card [a-z-]+" aria-labelledby="%s">(.*?)</section>' % name, text, re.S)
    assert len(found) <= 1
    if not found:
        return None
    assert '<h2 id="%s">%s</h2>' % (name, PARTS[name]) in found[0]
    return found[0]


def said(markup):
    """The words of a piece of the page, as a person reads them."""
    return " ".join(html.unescape(TAG.sub(" ", markup)).split()).replace(" ,", ",").replace(" .", ".")


def needs(text):
    """The rows of what needs attention: (its word, its mark, the mark's title, its words, where Open leads,
    the row's title)."""
    rows = []
    for title, row in ROW.findall(part(text, "needs")):
        mark, exact, word = re.search(r'<span class="mark ([a-z]+)" title="([^"]*)"></span> ([^<]*)</span>',
                                      row).groups()
        assert row.count(">%s</a>" % words.OPEN) == 1   # one link that opens the thing itself
        rows.append((word, mark, exact, said(between(row, "<div>", "</div>")), html.unescape(re.search(
            r'<a class="open" href="([^"]*)" aria-label="Open: [^"]{4}', row).group(1)), title))
    return rows


def lines_of(s, tenant, tmp_path, name, at, wanted, beat=3600, skip=()):
    """An endpoint of the tenant and a run of it the engine wrote; skip: lines that never arrive - a break."""
    heard(s, tenant, name, at, beat=beat)
    for n, line in enumerate(fx.engine_lines(tmp_path / (name + ".jsonl"), name.split(".")[0] + "-run",
                                             name, beat, [("watch", at, None)] + wanted)):
        if n not in skip:
            s.take(tenant, name, line, at)


def finding(at, summary, severity="high", path="/srv/made-up"):
    return ("finding", at, {"summary": summary, "severity": severity, "path": path})


def failing(monkeypatch, name):
    def unread(self, *given, **named):
        raise store.StoreError("a detail of the store")
    monkeypatch.setattr(store.Store, name, unread)


# --- D-1: where it is, who lands on it and who reads it ---

def test_a_sign_in_the_bare_address_and_an_operator_s_entering_lead_to_the_overview(
        url, clock, capsys):
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        tenant = s.tenant_named("Alpha organisation")
        for role in ("analyst", "auditor"):
            add_account(s, tenant, "alpha-" + role, role)
        assert client(p["app"]).get("/overview").headers["location"] == "/sign-in"
        for role in ("admin", "analyst", "auditor"):   # whoever reads Endpoints and Alerts
            c = client(p["app"])
            assert sign_in(c, "Alpha organisation", "alpha-" + role).headers["location"] == "/overview"
            length = len(s.record(tenant))
            page = c.get("/overview")
            assert page.status_code == 200 and HEADING.findall(page.text) == ["Overview"], role
            assert c.get("/fleet").status_code == c.get("/findings").status_code == 200
            assert len(s.record(tenant)) == length   # recorded as reading those two is: not yet, and it says so
            assert escaped(words.READ_NOT_RECORDED) in about(page.text)
            assert c.post("/overview", data={}).status_code == 405
            assert c.get("/").headers["location"] == "/overview"   # E-2
        assert op.get("/overview").headers["location"] == "/provider"   # an operator entered nowhere
        entered = op.post("/provider", data={"form": form_of(op.get("/provider")), "act": "enter",
                                             "role": "auditor", "tenant": tenant, "reason": "a ticket"})
        assert entered.headers["location"] == "/overview"   # E-2
        assert op.get("/overview").status_code == 200
    finally:
        s.close()


def test_the_overview_is_the_first_place_of_watch_and_has_no_script_and_nothing_from_outside(alpha):
    text = alpha["client"].get("/overview").text
    places = re.findall(r'<a href="([^"]*)"', side(text))
    assert places[:3] == ["/overview", "/fleet", "/findings"]
    assert '<a href="/overview" class="here" aria-current="page">Overview</a>' in side(text)
    assert "<script" not in text and " style=" not in text and "://" not in text
    for heading in re.findall(r"<h[12][^>]*>([^<]*)<", text):
        assert not heading.isupper(), heading   # D-9: sentence case


# --- D-3: what needs attention ---

def test_what_needs_attention_is_said_the_most_pressing_first_each_with_its_mark_and_its_own_link(alpha):
    s, tenant, at, tmp = alpha["store"], alpha["tenant"], alpha["clock"], alpha["tmp"]
    lines_of(s, tenant, tmp, "a-server.example", at(), [
        finding(at(), "a low thing", "low"), finding(at(), "a first high thing"),
        ("hole", at(), "a notifier"), finding(at(), "a medium thing", "medium")])
    at.t += 5
    lines_of(s, tenant, tmp, "b-laptop.example", at(), [("watch", at(), None), ("watch", at(), None),
                                                       finding(at(), "a later high thing")], skip=(1,))
    s.console_finding(tenant, "a detail of a start", at())   # the server's own, with an alarm and no level
    lines_of(s, tenant, tmp, "c-desktop.example", at(), [], beat=60)
    at.t += 7260
    heard(s, tenant, "a-server.example", at(), beat=3600)
    c = client(alpha["app"])   # two hours past: the session before has ended
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    text = c.get("/overview").text
    rows = needs(text)
    assert [(word, mark, exact) for word, mark, exact, *_ in rows] == [
        ("High", "alarm", "ALARM"), ("High", "alarm", "ALARM"), ("Alarm", "alarm", "ALARM"),
        ("Medium", "alarm", "ALARM"), ("Low", "alarm", "ALARM"), ("Silent", "unseen", "SILENT"),
        ("Record broken", "unseen", "BREAK"), ("Hole in capture", "alarm", "ALARM")]   # E-4
    sentences = [row[3] for row in rows]
    assert sentences[0] == "a later high thing b-laptop.example, 2 h 1 min ago path=/srv/made-up"
    assert sentences[1].startswith("a first high thing a-server.example, 2 h 1 min ago")   # the older one after
    assert sentences[2].startswith(words.server_short("console settings")) and words.ATTENTION_CONSOLE in (
        sentences[2])
    assert sentences[5] == ("c-desktop.example has not been heard for 2 h 1 min It reports every minute; "
                            "nothing it does is seen until it is heard again.")
    assert sentences[6] == ("b-laptop.example holds a line that does not follow the one before it 1 break in "
                            "its record: lines of it may be missing; last heard 2 h 1 min ago")
    assert "a notifier a-server.example" in sentences[7]
    assert rows[0][5] == rows[5][5] == "2026-11-28 10:00:05 +00:00"   # the exact time, as the row's title
    assert rows[1][5] == "2026-11-28 10:00:00 +00:00"
    for row, wanted in ((rows[0], "a later high thing"), (rows[3], "a medium thing"), (rows[7], "a notifier")):
        opened = c.get(row[4]).text.split('<section class="part" id="lines"')[1]   # R-5: from that very one on
        first = re.search(r'<tr class="row-alarm">.*?</tr>', opened, re.S).group(0)
        assert re.fullmatch(r"/endpoint\?name=[a-z.-]+&before=[0-9]+#lines", row[4]) and wanted in first, row
    assert rows[2][4].startswith("/findings?server_before=")
    assert "a detail of a start" in c.get(rows[2][4]).text
    assert rows[5][4] == "/endpoint?name=c-desktop.example"   # a silence is of no line: its page's head
    assert rows[6][4] == "/endpoint?name=b-laptop.example#lines"   # R-5: the line that breaks it is of its lines
    assert '<a href="/endpoint?name=c-desktop.example">c-desktop.example</a>' in part(text, "needs")
    assert '<a href="/findings">%s</a>' % words.ALL_ALERTS in part(text, "needs")
    assert beneath(text) == [] and "not shown" not in part(text, "needs")   # eight, and no more


def beneath(text):
    """E-3: the lines beneath the rows: (their words, where they lead)."""
    found = re.findall(r'<ul class="beneath-rows">(.*?)</ul>', part(text, "needs"), re.S)
    return [(html.unescape(words_), to) for to, words_ in re.findall(
        r'<li><a href="([^"]*)">([^<]*)</a></li>', found[0])] if found else []


def test_past_the_rows_the_page_says_how_many_more_there_are_of_each_kind_each_a_link(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    lines_of(s, tenant, alpha["tmp"], "a-server.example", at(), [
        finding(at(), "thing %d" % n, "medium") for n in range(9)] + [("hole", at(), "a notifier")] * 2)
    lines_of(s, tenant, alpha["tmp"], "b-desktop.example", at(), [("watch", at(), None), ("watch", at(), None)],
             beat=20, skip=(1,))
    at.t += 61
    text = alpha["client"].get("/overview").text
    rows = needs(text)
    assert len(rows) == web.NEEDS_MOST == 8 and [r[3].split(" a-")[0] for r in rows[:5]] == [
        "thing %d" % n for n in range(8, 3, -1)]   # E-3: five alarms at most, though nine stand
    assert [r[0] for r in rows[5:]] == ["Silent", "Record broken", "Hole in capture"]
    assert beneath(text) == [("4 more alarms of the last day", ALARMS),
                             ("1 more hole in capture of the last day", HOLES)]
    assert words.attention_older(web.PAGE) not in text and words.attention_first_alone(web.PAGE) not in text


def test_beside_five_alarms_three_endpoints_not_heard_stand_in_rows_and_with_fewer_alarms_more(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    lines_of(s, tenant, alpha["tmp"], "a-server.example", at(), [
        finding(at(), "thing %d" % n) for n in range(4)] + [("hole", at(), "a notifier")])
    for n in range(7):
        heard(s, tenant, "b-%d.example" % n, at(), beat=20)
    at.t += 61
    text = alpha["client"].get("/overview").text
    assert [r[0] for r in needs(text)] == ["High"] * 4 + ["Silent"] * 4
    assert beneath(text) == [("3 more silent endpoints", SILENT),
                             ("1 hole in capture of the last day not shown here", HOLES)]
    lines_of(s, tenant, alpha["tmp"], "c-server.example", at(), [
        finding(at(), "a fifth"), finding(at(), "a sixth")])
    text = alpha["client"].get("/overview").text
    assert [r[0] for r in needs(text)] == ["High"] * 5 + ["Silent"] * 3
    assert beneath(text)[:2] == [("1 more alarm of the last day", ALARMS),
                                 ("4 more silent endpoints", SILENT)]


def signed(alpha):
    """The administrator signed in anew: the test's clock went past the session before."""
    c = client(alpha["app"])
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    return c


def test_an_alarm_leaves_the_rows_a_day_after_its_receipt_and_is_counted_beneath_them(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    lines_of(s, tenant, alpha["tmp"], "a-server.example", at(), [
        finding(at(), "a high thing"), ("hole", at(), "a notifier")])
    s.console_finding(tenant, "a detail of a start", at())
    at.t += DAY
    heard(s, tenant, "a-server.example", at(), beat=3600)
    text = signed(alpha).get("/overview").text
    assert [r[0] for r in needs(text)] == ["High", "Alarm", "Hole in capture"] and beneath(text) == []
    at.t += 1   # by the server's clock: a day and a second after
    lines_of(s, tenant, alpha["tmp"], "b-server.example", at(), [finding(at(), "a low thing", "low")])
    text = signed(alpha).get("/overview").text
    assert [r[0] for r in needs(text)] == ["Low"]   # an old high one no longer stands above it
    assert beneath(text) == [("3 alarms older than a day among the newest alerts", ALARMS)]
    assert strip(text) == counts(0, 2, alarms=4)   # the strip's number is the rows' and the lines' together
    assert escaped(words.OVERVIEW_ALARMS) in about(text) and "no word of an alarm" in words.OVERVIEW_ALARMS


CALM = ("Nothing the console received", "Nothing received", "needs attention.", 'class="mark seen"')
VERDICT = re.compile(r"\b(?:no|none|nothing|nobody|no one)\b[^.:;]*\b(?:need|needs|wants?|asks?)\b[^.:;]*"
                     r"\battention\b|\ball (?:is |are )?(?:calm|quiet|well|clear)\b", re.I)


def counted(text):
    """G-1: what the part says where it shows no row: (its words, where they lead - None: not read)."""
    needs_ = part(text, "needs")
    if words.ATTENTION_NO_ROW not in needs_:
        return None
    found = re.search(r'<ul class="beneath-rows counted">(.*?)</ul>', needs_, re.S).group(1)
    rows = re.findall(r"<li>(.*?)</li>", found, re.S)
    assert all('class="mark unseen"' in row for row in rows if "<a " not in row) and "mark seen" not in found
    return [(said(row), (re.findall(r'href="([^"]*)"', row) or [None])[0]) for row in rows]


def as_read(alarms, active, silent, broken):
    return [(words.strip_alarms(alarms), ALARMS)] + [
        (words.strip_said(state, n), to) for state, n, to in (   # M-3: each opens the list it counts
            ("active", active, "/fleet"), ("silent", silent, SILENT), ("break", broken, BROKEN))]


def held_in(value):
    """Every text a value of words.py holds, however deep."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for one in value.items():
            yield from held_in(one)
    elif isinstance(value, (tuple, list, set, frozenset)):
        for one in value:
            yield from held_in(one)


def said_by_functions():
    """H-3: (a function of words.py, a text it makes) - by its own source, each text in it alone and all of them
    in their order; and by its answers, given noughts, ones and words for whatever it asks."""
    with open(words.__file__, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    for one in [n for n in tree.body if isinstance(n, ast.FunctionDef)]:
        texts = [n.value for n in ast.walk(ast.Module(one.body[ast.get_docstring(one) is not None:], []))
                 if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        yield from [(one.name, text) for text in texts + [" ".join(texts)]]
        asks = [p for p in inspect.signature(getattr(words, one.name)).parameters.values()
                if p.default is p.empty and p.kind == p.POSITIONAL_OR_KEYWORD]
        for given in (0, 1, 3, "x", (), {}):
            try:
                answer = getattr(words, one.name)(*[given] * len(asks))
            except Exception:   # a function that does not take such a thing says nothing with it
                continue
            yield from [(one.name + "()", text) for text in held_in(answer)]


def test_no_word_a_function_makes_says_that_nothing_needs_attention(monkeypatch):
    """H-3: the words made by functions, and the texts held in tables of words."""
    found = list(said_by_functions())
    assert len({name for name, _text in found if name.endswith("()")}) > 250   # most of them did answer
    assert [one for one in found if VERDICT.search(one[1])] == []
    assert [name for name, value in vars(words).items() if not name.startswith("__")
            and [text for text in held_in(value) if VERDICT.search(text)]] == []
    monkeypatch.setattr(words, "since_ago", lambda ago_: "nothing here needs your attention, %s" % ago_)
    assert {one[0] for one in said_by_functions() if VERDICT.search(one[1])} == {"since_ago()"}   # it is read


def test_no_page_of_the_provider_says_that_nothing_needs_attention(url, clock, capsys):
    """H-3: the provider's own pages, with a customer entered and with none; and that customer's Overview."""
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        tenant = s.tenant_named("Alpha organisation")
        for entered in (False, True):
            if entered:
                heard(s, tenant, "a-server.example", clock(), beat=3600)
                assert op.post("/provider", data={"form": form_of(op.get("/provider")), "act": "enter", "role":
                                                  "auditor", "tenant": tenant, "reason": "a ticket"}
                               ).headers["location"] == "/overview"
            for path in ("/provider", "/provider/record", "/provider/reports", "/provider/reports?span=day",
                         "/installation", "/glossary", "/second-factor") + (("/overview",) if entered else ()):
                page = op.get(path)
                assert page.status_code == 200, path
                assert not VERDICT.search(said(page.text.split("<body>")[1])), (path, entered)
    finally:
        s.close()


def test_no_page_of_the_console_says_that_nothing_needs_attention(alpha):
    """G-1: calm is a judgement, and the console makes none, whether an endpoint is held or not."""
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    assert VERDICT.search("Nothing the console received needs attention") and VERDICT.search("All is well")
    held = [name for name, value in vars(words).items() if isinstance(value, str) and VERDICT.search(value)]
    assert held == [] and not hasattr(words, "attention_none")   # nor any word it could say it with
    s.case_make(tenant, "A case", web.now(), "alpha-admin", lambda n: words.record_case_made(n, "A case"))
    paths = [p for p in PAGES if not p.startswith(("/endpoint", "/timeline"))] + [
        "/second-factor", "/password", "/glossary", "/output", "/cases", "/case?n=1", "/reports",
        "/installation"]
    for name in (None, "alpha-endpoint.example"):
        if name:
            heard(s, tenant, name, alpha["clock"](), beat=3600)
            paths += [p for p in PAGES if p not in paths]
        for path in paths:
            page = c.get(path)
            assert page.status_code == 200 and not VERDICT.search(said(page.text.split("<body>")[1])), path
        assert not [word for word in CALM if word in part(c.get("/overview").text, "needs")]


def test_no_word_of_calm_is_said_over_an_alarm_of_today_that_stands_past_what_was_read(alpha, monkeypatch):
    """F-1: the newest page of the server's own holds no alarm, and one of this very moment stands past it."""
    monkeypatch.setattr(web, "PAGE", 2)
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    heard(s, tenant, "a-server.example", at(), beat=3600)
    s.console_finding(tenant, "a detail of a start", at())
    for n in range(2):
        s.group_add(tenant, "%032x" % (n + 1), "group %d" % n, at(), ("alpha-admin", "a group made"))
    text = alpha["client"].get("/overview").text
    assert needs(text) == [] and beneath(text) == [("1 alarm past the newest 2 alerts", ALARMS)]
    assert counted(text) == as_read(0, 1, 0, 0)   # G-1: the counts, as read, and no word of what they mean
    assert not [word for word in CALM if word in part(text, "needs")]
    assert strip(text) == counts(0, 1)   # among the newest: none
    failing(monkeypatch, "alarms_count")   # rule 4: a count not read is said, and nothing is said to be well
    text = alpha["client"].get("/overview").text
    assert words.ATTENTION_PAST_UNREAD in part(text, "needs") and beneath(text) == []
    assert not [word for word in CALM if word in part(text, "needs")]


def test_an_endpoint_past_the_first_two_hundred_by_name_has_its_row_where_it_is_silent_or_broken(alpha):
    """L-7 (E-9's q-6): the rows are of all the endpoints; and still no word of calm (F-1, G-1)."""
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    for n in range(web.PAGE):
        heard(s, tenant, "a-%03d.example" % n, at(), beat=3600)
    c = alpha["client"]
    text = c.get("/overview").text   # each of the two hundred read and heard: no word of calm even so (G-1)
    assert counted(text) == as_read(0, 200, 0, 0) and not [w for w in CALM if w in part(text, "needs")]
    lines_of(s, tenant, alpha["tmp"], "z-broken.example", at(), [
        ("watch", at(), None), ("watch", at(), None)], skip=(1,))
    heard(s, tenant, "z-silent.example", at(), beat=20)
    for past, wanted in ((0, [("Record broken", "z-broken.example")]),
                         (61, [("Silent", "z-silent.example"), ("Record broken", "z-broken.example")])):
        at.t += past
        text = c.get("/overview").text
        assert [(r[0], r[3].split()[0]) for r in needs(text)] == wanted and beneath(text) == []
        assert strip(text) == counts(int(bool(past)), 202 - bool(past), broken=1)
        assert not [word for word in CALM if word in part(text, "needs")], past
        assert "by name" not in part(text, "needs")   # no row is said to be of the first of them


@pytest.mark.parametrize("name", READS)
def test_no_word_of_calm_is_said_where_any_read_of_the_page_failed(alpha, monkeypatch, name):
    """G-1: whatever failed, nor where nothing did; and each count is said as read, or as not read."""
    heard(alpha["store"], alpha["tenant"], "a-server.example", alpha["clock"](), beat=3600)
    text, whole = alpha["client"].get("/overview").text, as_read(0, 1, 0, 0)
    assert not [word for word in CALM if word in part(text, "needs")] and counted(text) == whole
    failing(monkeypatch, name)
    text = alpha["client"].get("/overview").text
    assert not [word for word in CALM if word in part(text, "needs")]
    assert counted(text) == {
        "alarms": whole[:1] + [(words.GLANCE_COUNTS_UNREAD, None), (words.COUNT_BROKEN_UNREAD, None)],
        "events": [(words.COUNT_ALARMS_UNREAD, None)] + whole[1:],
        "findings": [(words.COUNT_ALARMS_UNREAD, None)] + whole[1:]}.get(name, whole)


def test_where_the_counts_are_not_read_a_line_counted_from_the_endpoints_read_says_so(alpha, monkeypatch):
    """F-2, SHOULD 1."""
    monkeypatch.setattr(web, "PAGE", 10)
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    for n in range(12):
        heard(s, tenant, "a-%02d.example" % n, at(), beat=20)
    at.t += 61
    text = alpha["client"].get("/overview").text
    assert beneath(text) == [("4 more silent endpoints", SILENT)]
    assert words.attention_first_alone(10) not in text   # L-7: the rows and the counts are of all
    failing(monkeypatch, "alarms")
    text = alpha["client"].get("/overview").text
    assert len(needs(text)) == 8
    assert beneath(text) == [("2 more silent endpoints among the 10 endpoints read", SILENT)]
    assert words.attention_first_alone(10) in part(text, "needs")


def test_about_this_page_and_the_strip_say_no_more_than_the_page_does(alpha):
    """F-2, SHOULD 2 and 3."""
    assert web.ALARMS_MOST == 5 and "one of the five highest of the last day" in words.OVERVIEW_ALARMS
    assert "for the day after" not in words.OVERVIEW_ALARMS
    assert "silent" in words.STRIP_UNREAD and "records are broken" in words.STRIP_UNREAD


def test_alerts_past_the_first_page_are_said_not_to_be_counted_and_so_are_endpoints(alpha, monkeypatch):
    monkeypatch.setattr(web, "PAGE", 2)
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    lines_of(s, tenant, alpha["tmp"], "a-server.example", at(), [
        finding(at(), "thing %d" % n) for n in range(3)])
    for n in range(4):   # four silent ones, two of them on the first page of the list: the silent first (L-3)
        heard(s, tenant, "b-%d.example" % n, at(), beat=20)
    at.t += 61
    text = alpha["client"].get("/overview").text
    assert [r[0] for r in needs(text)] == ["High", "High", "Silent", "Silent"]
    assert beneath(text) == [("2 more silent endpoints", SILENT),   # counted over every endpoint
                             ("1 alarm past the newest 2 alerts", ALARMS)]
    assert words.attention_older(2) in part(text, "needs")
    assert "by name" not in part(text, "needs")   # L-7: E-5's sentence is gone, and its reason with it
    assert strip(text) == counts(4, 1, alarms=2)
    for name in ("glance", "unseen"):
        assert words.overview_first(2) in part(text, name)


def test_where_no_row_is_shown_the_counts_are_said_as_read_and_no_endpoint_held_is_said_as_that(alpha):
    c = alpha["client"]
    text = part(c.get("/overview").text, "needs")   # no endpoint at all: never said as quiet
    assert escaped(words.FLEET_EMPTY) in text and '<a href="/enrolment">%s</a>' % words.ADD_MACHINE in text
    assert "needs attention." not in text
    add_account(alpha["store"], alpha["tenant"], "alpha-auditor", "auditor")
    reader = client(alpha["app"])
    assert sign_in(reader, "Alpha organisation", "alpha-auditor").status_code == 303
    assert "/enrolment" not in part(reader.get("/overview").text, "needs")   # not an auditor's to do
    for n in range(3):
        heard(alpha["store"], alpha["tenant"], "%d-steady.example" % n, alpha["clock"]())
    text = c.get("/overview").text
    assert needs(text) == [] and counted(text) == as_read(0, 3, 0, 0)
    alpha["clock"].t += 181   # silent: a row each, and nothing is said to be well
    text = c.get("/overview").text
    assert [r[0] for r in needs(text)] == ["Silent"] * 3 and counted(text) is None   # rows: no counts here


def test_a_timer_that_does_not_pass_is_said_on_the_overview_as_on_the_endpoints_page(alpha, monkeypatch):
    for path in ("/overview", "/fleet"):
        assert escaped(words.TIMER_NEVER) in body(alpha["client"].get(path).text), path
    failing(monkeypatch, "passed")
    text = body(alpha["client"].get("/overview").text)
    assert escaped(words.TIMER_UNREAD) in text and escaped(words.TIMER_NEVER) not in text


def test_what_an_endpoint_sent_is_shown_as_text_and_a_long_one_is_cut_and_marked(alpha):
    at = alpha["clock"]
    lines_of(alpha["store"], alpha["tenant"], alpha["tmp"], "a-server.example", at(), [
        finding(at(), "<script>x</script> " + "long " * 100, path="/srv/<b>x</b>")])
    text = alpha["client"].get("/overview").text
    assert "<script" not in text and "<b>" not in text and "&lt;script&gt;x&lt;/script&gt; long" in text
    (row,) = needs(text)
    assert "..." in row[3] and len(row[3]) < 2 * web.SAID_MOST


# --- D-4: the endpoints at a glance ---

def numbers(text):
    found = re.findall(
        r'<a class="number" href="([^"]*)"><strong>([0-9]+)</strong> <span><span class="mark ([a-z]+)" '
        r'title="([^"]*)"></span> ([^<]*)</span></a>', part(text, "glance"))
    assert [to for to, *_rest in found] == ["/fleet", SILENT][:len(found)]   # M-3: the list it counts
    return [(int(n), mark, exact, word) for _to, n, mark, exact, word in found]


def test_the_endpoints_at_a_glance_are_the_counts_of_the_endpoints_page_each_a_link_there(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    text = alpha["client"].get("/overview").text
    assert numbers(text) == [(0, "seen", "ACTIVE", "Reporting"), (0, "unseen", "SILENT", "Silent")]
    word = s.group_list(tenant)[0]["word"]
    takes = {"off": [], "more": 0, "refused": None}
    refuses = dict(takes, refused={"policy": word, "why": "a made-up reason", "cut": False})
    for name, held, spoken in (("a", word, takes), ("b", "p0-aaaaaaaaaaaa", takes), ("c", word, takes),
                               ("d", "p0-aaaaaaaaaaaa", refuses), ("e", "none", None)):
        s.endpoint_heard(tenant, name + "-machine.example", fx.ENGINE_VERSION, held, [], at(), beat=(
            20 if name == "e" else 3600), said=spoken)
    at.t += 61
    text = alpha["client"].get("/overview").text
    assert numbers(text) == [(4, "seen", "ACTIVE", "Reporting"), (1, "unseen", "SILENT", "Silent")]
    glance = part(text, "glance")
    assert "Policy: 2 up to date, 1 out of date, 1 refused it, 1 report none." in said(glance)
    assert re.findall(r'<a href="/fleet" title="([^"]*)">([0-9]+) ', glance) == [
        ("HELD", "2"), ("BEHIND", "1"), ("REFUSED", "1"), ("TAKING NONE", "1")]
    fleet = alpha["client"].get("/fleet").text   # the same states, by the same read
    for state, count in (("held", 2), ("behind", 1), ("refused", 1), ("none", 1)):
        assert fleet.count('<span class="state state-%s">' % state) == count, state


def test_an_endpoint_whose_group_is_missing_is_counted_and_not_named_where_there_is_none():
    held = [{"name": "a"}, {"name": "b"}]
    base = {"group": "g", "group_name": None, "word": None, "kept": False, "made": None, "moved": None,
            "said": None}
    assert web.policies_counted(held, {"a": base}) == [("held", 0), ("behind", 0), ("refused", 0), ("none", 1),
                                                       ("lost", 1)]
    assert web.policies_counted(held, {}) == [("held", 0), ("behind", 0), ("refused", 0), ("none", 2)]


def test_an_endpoint_that_says_its_rules_are_not_the_policy_s_is_counted_apart_and_never_up_to_date():
    """ADR-0029 W-3 (rule 4): whatever word it holds, and whether or not its group is kept."""
    said_ = {"takes": True, "word": "p2-a", "since": "s", "at": "s", "off": [], "more": 0,
             "refused_word": "p2-a", "refused": store.NOT_POLICY_SAID + "a why", "refused_cut": False}
    base = {"group": "g", "group_name": "g", "word": "p2-a", "kept": True, "made": "s", "moved": None,
            "said": said_}
    states = {"a": base, "b": dict(base, said=dict(said_, word="p1-b")), "c": dict(base, kept=False, word=None),
              "d": dict(base, said=dict(said_, refused="its engine says no", refused_word="p1-b"))}
    assert web.policies_counted([{"name": name} for name in "abcd"], states) == [
        ("not_policy", 3), ("held", 1), ("behind", 0), ("refused", 0), ("none", 0)]


# --- D-5: the latest alerts ---

def test_the_five_newest_alerts_of_both_lists_stand_by_the_server_s_clock_and_none_is_said(alpha):
    s, tenant, at, c = alpha["store"], alpha["tenant"], alpha["clock"], alpha["client"]
    latest = part(c.get("/overview").text, "latest")
    assert words.LATEST_NONE in latest and "<li" not in latest
    lines_of(s, tenant, alpha["tmp"], "a-server.example", at(), [
        finding(at(), "thing %d" % n, "low") for n in range(5)])
    heard(s, tenant, "b-desktop.example", at(), beat=20)
    at.t += 61
    assert s.silences(tenant, at()) == 1   # the server's own: it holds no level
    at.t += 2
    s.heard(tenant, "b-desktop.example", at())
    s.console_finding(tenant, "a detail of a start", at())
    latest = part(c.get("/overview").text, "latest")
    rows = [said(row) for row in re.findall(r'<li title="[^"]+">(.*?)</li>', latest, re.S)]
    assert rows == ["Alarm %s %s, 0 s ago" % (words.server_short("console settings"), words.ATTENTION_CONSOLE),
                    "Reporting Was heard again b-desktop.example, 0 s ago",
                    "Silent Fell silent b-desktop.example, 2 s ago",
                    "Low thing 4 a-server.example, 1 min 3 s ago path=/srv/made-up",
                    "Low thing 3 a-server.example, 1 min 3 s ago path=/srv/made-up"]
    assert '<a href="/findings">' in latest
    s.group_add(tenant, "ab" * 16, "lab", at(), ("alpha-admin", "a group made"))   # a note: E-4, no mark
    latest = part(c.get("/overview").text, "latest")
    (note,) = [row for row in re.findall(r'<li title="[^"]+">(.*?)</li>', latest, re.S) if words.NOTE in row]
    assert 'class="mark' not in note and said(note).startswith("Note A group, a policy")
    assert latest.count('class="mark') == 4


# --- D-6: what the console cannot see ---

def unseen(text):
    return [(said(row), html.unescape(re.search(r'<a href="([^"]*)">', row).group(1))) for row in re.findall(
        r"<li>(.*?)</li>", part(text, "unseen"), re.S)]


def test_what_the_endpoints_cannot_see_is_gathered_by_its_kind_with_how_many_hold_it(alpha):
    s, tenant, at = alpha["store"], alpha["tenant"], alpha["clock"]
    down = "the engine's watch is not running since %s: %s"
    for name, blind in (("a", ["the bytes of the connections", down % (fx.at(1), "stopped")]),
                        ("b", ["the bytes of the connections", down % (fx.at(2), "not started")]),
                        ("c", ["the bytes of the connections", "bytes: one <reason>", "bytes: another"])):
        s.endpoint_heard(tenant, name + "-machine.example", fx.ENGINE_VERSION, "none", blind, at(), beat=3600,
                         local="192.0.2.7" if name != "c" else None)
    lines_of(s, tenant, alpha["tmp"], "d-server.example", at(), [("hole", at(), "a notifier")])
    rows = unseen(alpha["client"].get("/overview").text)
    assert ("3 endpoints cannot see: the bytes of the connections", "/fleet") in rows
    assert ("2 endpoints cannot see: the engine's watch is not running (said in 2 ways)", "/fleet") in rows
    assert ("1 endpoint cannot see: bytes (said in 2 ways)", "/endpoint?name=c-machine.example") in rows
    assert ("4 endpoints have not said whether protected places are watched", "/fleet") in rows
    assert ("4 endpoints have not said their machine's host name or system", "/fleet") in rows
    assert ("2 endpoints reach the console from an address that is not known", "/fleet") in rows
    shown = part(alpha["client"].get("/overview").text, "unseen")   # E-4: a hole wears the alarm's mark here
    assert shown.count('class="mark unseen"') == 6 and shown.count('class="mark alarm"') == 1
    (hole,) = [to for row, to in rows if row == "1 hole in capture among the newest alerts, on 1 endpoint"]
    assert "a notifier" in alpha["client"].get(hole).text and len(rows) == 7 and hole == HOLES   # P-4
    assert words.UNSEEN_NONE not in alpha["client"].get("/overview").text


def test_where_no_endpoint_names_a_thing_one_line_says_so_and_a_kind_there_is_none_of_is_not_shown(alpha):
    text = part(alpha["client"].get("/overview").text, "unseen")
    assert words.UNSEEN_NO_ENDPOINT in text and words.UNSEEN_NONE not in text   # rule 4: none is held
    seeing = {"name": "a", "blind": [], "host": "a", "os": "linux", "address": "192.0.2.7"}
    watched = {"rows": {"a": {"apart": None, "count": 0, "said": []}}}
    assert web.unseen_kinds([seeing], watched, []) == {"rows": [], "left": 0}
    named = dict(seeing, blind=["kind %d: x" % n for n in range(10)] + ["3 more named, left out of the beat by "
                                                                       "its bound of 64 lines"])
    got = web.unseen_kinds([named], {"rows": {"a": {"apart": None, "count": 2, "said": []}}}, [])
    assert len(got["rows"]) == 1 + web.KINDS_MOST and got["left"] == 3
    assert got["rows"][0]["said"] == words.unseen_unwatched(1)
    apart = web.unseen_kinds([seeing], {"rows": {"a": {"apart": "macos", "count": 0, "said": None}}}, [])
    assert [r["said"] for r in apart["rows"]] == [words.unseen_apart(1)]


def test_the_page_says_that_no_endpoint_reported_a_thing_it_cannot_see(alpha):
    """E-8: a store that holds one endpoint, which said its machine, its address and its places, and names
    nothing it cannot see."""
    alpha["store"].endpoint_heard(
        alpha["tenant"], "a-server.example", fx.ENGINE_VERSION, "none", [], alpha["clock"](), beat=3600,
        identity=IDENTITY, local="192.0.2.7", places={"places": [], "more": 0, "other": 0})
    text = part(alpha["client"].get("/overview").text, "unseen")
    assert "<li" not in text
    assert words.UNSEEN_NONE in text and words.UNSEEN_NO_ENDPOINT not in text


# --- D-7: getting started ---

def steps(text):
    got = part(text, "started")
    return None if got is None else [(kind, said(row), re.findall(r'<a href="([^"]*)"', row)) for kind, row in (
        re.findall(r'<li class="([a-z-]+)">(.*?)</li>', got, re.S))]


def test_getting_started_shows_each_step_to_whoever_may_do_it_until_all_are_done(url, clock):
    s, tenant, application, c = test_output.console(url)
    try:
        for role in ("analyst", "auditor"):
            add_account(s, tenant, "alpha-" + role, role)
            reader = client(application)
            assert sign_in(reader, "Alpha organisation", "alpha-" + role).status_code == 303
            assert steps(reader.get("/overview").text) == [
                ("to-do", "Protect your own sign-in Turn on a second factor", ["/second-factor"])], role
        assert steps(c.get("/overview").text) == [
            ("to-do", "Add a first machine, to see what its agents do Add a machine", ["/enrolment"]),
            ("to-do", "Send alerts on, to your SIEM or your XDR Set an output", ["/output"]),
            ("to-do", "Protect your own sign-in Turn on a second factor", ["/second-factor"])]
        heard(s, tenant, "a-server.example", clock())
        assert test_output.set_output(c, clock, enabled=None).status_code == 200   # set, and off
        assert [step[:2] for step in steps(c.get("/overview").text)][:2] == [
            ("done", "A first machine is added"), ("done", words.STARTED_OUTPUT_OFF)]
        assert test_output.set_output(c, clock).status_code == 200
        shown = c.get("/overview").text
        assert steps(shown) == [
            ("done", "A first machine is added", []), ("done", "Alerts are sent on: an output is set", []),
            ("to-do", "Protect your own sign-in Turn on a second factor", ["/second-factor"])]
        assert part(shown, "started").count('aria-label="Done"') == 2   # a tick is said in a word too
        turn_on(c, clock)
        shown = c.get("/overview").text
        assert steps(shown) is None and words.STARTED not in shown
        turn_on(reader, clock)
        assert steps(reader.get("/overview").text) is None   # its own one step is done
    finally:
        s.close()


def test_without_the_server_s_key_the_steps_that_need_it_are_no_links_and_say_who_can_change_it(url, clock):
    """E-7."""
    s, tenant, application, c = test_output.console(url)
    try:
        assert test_output.set_output(c, clock).status_code == 200   # set while the key was given
        output_ = s.output(tenant)
        assert output_["enabled"] == 1
        for role in ("administrator", "analyst"):
            keyless = client(web.app(s, factor_key=None))
            if role == "analyst":
                add_account(s, tenant, "alpha-analyst", role)
            assert sign_in(keyless, "Alpha organisation", {"administrator": "alpha-admin"}.get(
                role, "alpha-analyst")).status_code == 303
            shown = steps(keyless.get("/overview").text)
            assert shown[-1] == ("not-here", words.STARTED_FACTOR_NO_KEY, []), role
            assert [step[0] for step in shown] == {"administrator": ["to-do", "not-here", "not-here"]}.get(
                role, ["not-here"])
            if role == "administrator":   # F-3: not done, for its token cannot be opened
                assert shown[1] == ("not-here", words.STARTED_OUTPUT_KEYLESS, [])
                assert "alerts are not sent on" in words.STARTED_OUTPUT_KEYLESS
        fx.tamper(url, lambda st: st.delete(st.OUTPUTS).where(st.OUTPUTS.c.tenant == tenant))
        keyless = client(web.app(s, factor_key=None))
        assert sign_in(keyless, "Alpha organisation", "alpha-admin").status_code == 303
        text = keyless.get("/overview").text
        assert [step for step in steps(text) if step[0] == "not-here"] == [
            ("not-here", words.STARTED_OUTPUT_NO_KEY, []), ("not-here", words.STARTED_FACTOR_NO_KEY, [])]
        assert "Whoever runs the server" in words.STARTED_OUTPUT_NO_KEY and "/second-factor" not in part(
            text, "started") and "/output" not in part(text, "started")
    finally:
        s.close()


def test_an_output_whose_token_the_organisation_s_own_key_cannot_open_is_not_done(
        url, clock, keys):   # noqa: F811
    """G-3: the customer's own key missing; put back, the step is done again. And G-1: the finding this makes of
    the installation stands at the page's head, and no word of calm beneath it. H-1: the step rests on whether
    the token opens now, never on what was found at the console's start: put back while the console runs, it is
    done; with a key that is another, or none for a sealed token, it is not, and says why; and where the key
    reads well and does not open the token, or none is held (AB-4: and then it says so), it leads to where the
    token is set again."""
    s, factor = store.make(url), Fernet.generate_key()
    try:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", web.now())
        add_account(s, tenant, "alpha-admin", "administrator")
        heard(s, tenant, "a-server.example", clock(), beat=3600)

        def console():
            application = web.app(s, factor_key=factor, keys=keys)
            c = client(application)
            assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
            return application.console, c
        _console, c = console()
        assert test_output.set_output(c, clock).status_code == 200
        assert steps(c.get("/overview").text)[1][:2] == ("done", "Alerts are sent on: an output is set")
        path = os.path.join(keys, tenant + web.KEY_SUFFIX)
        os.rename(path, path + ".aside")
        made_, c = console()   # started again: its key is looked for, and is not there
        text = c.get("/overview").text
        shown = steps(text)[1]
        assert shown == ("not-here", words.STARTED_OUTPUT_KEY % store.WHY["key missing"], [])
        assert "alerts are not sent on" in shown[1] and "Whoever runs the server" in shown[1]
        assert escaped(words.installation_findings(1)) in text.split('<header class="top">')[0]
        assert counted(text) == as_read(0, 1, 0, 0) and not VERDICT.search(said(text.split("<body>")[1]))
        done = ("done", "Alerts are sent on: an output is set", [])
        os.rename(path + ".aside", path)   # put back, the same console running
        assert steps(c.get("/overview").text)[1] == done
        for why in ("key unopened f2", "key unopened f1,o1", "sealed no key o1", "key another"):
            made_.keys_said[tenant] = why   # found before, and the token opens now
            assert steps(c.get("/overview").text)[1] == done, why
        os.rename(path, path + ".aside")
        web.factor_key_make(path)
        assert steps(console()[1].get("/overview").text)[1] == (
            "not-here", words.STARTED_OUTPUT_KEY % store.WHY["key another"], [])
        os.remove(path)
        fx.tamper(url, lambda st: st.delete(st.CUSTOMER_KEYS).where(st.CUSTOMER_KEYS.c.tenant == tenant))
        assert steps(console()[1].get("/overview").text)[1] == (
            "not-here", words.STARTED_OUTPUT_KEY % words.finding_why("sealed no key o1", store.WHY), [])
        os.rename(path + ".aside", path)
        _console, c = console()
        assert steps(c.get("/overview").text)[1] == done
        for token, why in ((fx.SEALED_KEY, words.STARTED_OUTPUT_TOKEN),   # sealed by another key; and none:
                           ("", words.STARTED_OUTPUT_NO_TOKEN)):          # AB-4, said as what it is
            fx.tamper(url, lambda st, token=token: st.update(st.OUTPUTS).where(
                st.OUTPUTS.c.tenant == tenant).values(token=token))
            assert steps(c.get("/overview").text)[1] == ("to-do", "%s %s" % (
                why, words.STARTED_OUTPUT_TOKEN_DO), ["/output"])
            assert test_output.set_output(c, clock).status_code == 200
            assert steps(c.get("/overview").text)[1] == done
    finally:
        s.close()


# --- G-2: the installation's own findings, not read ---

@pytest.mark.parametrize("name", ("installation_findings", "provider"))
def test_the_installation_s_own_findings_not_read_are_said_above_the_head_and_once_in_the_journal(
        alpha, monkeypatch, caplog, name):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    told = escaped(words.OWN_FINDINGS_UNREAD)
    add_account(alpha["store"], alpha["tenant"], "alpha-analyst", "analyst")
    analyst = client(alpha["app"])
    assert sign_in(analyst, "Alpha organisation", "alpha-analyst").status_code == 303
    for path in ("/overview", "/record"):
        assert told not in alpha["client"].get(path).text, path

    def unread(self, *given, **named):
        raise store.StoreError("a detail of the directory")
    monkeypatch.setattr(store.Stores, name, unread)
    for path in ("/overview", "/record"):
        page = alpha["client"].get(path)
        assert page.status_code == 200 and page.text.count(told) == 1, path
        assert told in page.text.split('<header class="top">')[0], path   # with the frame's other alarms
        assert "a detail of the directory" not in page.text and words.installation_findings(0) not in page.text
        assert told not in analyst.get(path).text, path   # theirs to read or not, as before
    lines = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert lines == [words.LOG_OWN_FINDINGS_UNREAD % "StoreError"] and alpha["tenant"] not in lines[0]


def test_with_a_provider_the_notice_of_findings_not_read_is_each_customer_s_administrator_s_and_names_none(
        url, clock, capsys, monkeypatch, caplog):
    """H-2: whether there is a provider not read, it is told to one too many and never to none; where that is
    read, the findings are the operators' alone, and a customer's administrator is told nothing of them - the
    provider's own page then fails, and is not shown without them."""
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    p = provider_installation(url, clock, capsys)
    s, op, told = p["store"], p["op"], escaped(words.OWN_FINDINGS_UNREAD)
    try:
        one, two = s.tenant_named("Alpha organisation"), store.new_tenant_id()
        s.tenant_add(two, "Beta organisation", clock())
        add_account(s, two, "beta-admin", "administrator")
        add_account(s, two, "beta-auditor", "auditor")
        people = {}
        for organisation, name in (("Alpha", "alpha-admin"), ("Beta", "beta-admin"), ("Beta", "beta-auditor")):
            people[name] = client(p["app"])
            assert sign_in(people[name], organisation + " organisation", name).status_code == 303

        def unread(self, *given, **named):
            raise store.StoreError("a detail of the directory")

        def shown_to():
            return {name for name, c in people.items() for path in ("/overview", "/record")
                    if told in c.get(path).text.split('<header class="top">')[0]}
        assert shown_to() == set()
        with monkeypatch.context() as patched:
            patched.setattr(store.Stores, "installation_findings", unread)
            assert shown_to() == set() and op.get("/provider").status_code == 500
        with monkeypatch.context() as patched:
            patched.setattr(store.Stores, "provider", unread)
            assert shown_to() == {"alpha-admin", "beta-admin"}
            text = people["alpha-admin"].get("/overview").text
            assert text.count(told) == 1 and "beta" not in text.lower() and "a detail" not in text
            assert told not in op.get("/provider/record").text   # an operator reads them on its own page
        lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith(
            words.LOG_OWN_FINDINGS_UNREAD.split("%s")[0])]
        assert lines == [words.LOG_OWN_FINDINGS_UNREAD % "StoreError"]
        assert one not in lines[0] and two not in lines[0]
    finally:
        s.close()


# --- D-2: a read that fails is said in its own place, and the others are shown ---

UNREAD = {   # each read: the words of the parts it fails, and the parts that stand
    "alarms": ({"needs": words.ATTENTION_SILENT_UNREAD, "glance": words.GLANCE_COUNTS_UNREAD,
                "started": words.STARTED_MACHINE_UNREAD}, ("latest", "unseen")),
    "events": ({"needs": words.ATTENTION_ALERTS_UNREAD, "latest": words.LATEST_UNREAD,
                "unseen": words.UNSEEN_ALERTS_UNREAD}, ("glance", "started")),
    "findings": ({"needs": words.ATTENTION_ALERTS_UNREAD, "latest": words.LATEST_UNREAD,
                  "unseen": words.UNSEEN_ALERTS_UNREAD}, ("glance", "started")),
    "endpoints": ({"needs": words.ATTENTION_SILENT_UNREAD, "glance": words.GLANCE_POLICY_UNREAD,
                   "unseen": words.UNSEEN_ENDPOINTS_UNREAD}, ("latest", "started")),
    "policy_states": ({"glance": words.GLANCE_POLICY_UNREAD}, ("needs", "latest", "unseen", "started")),
    "places_overview": ({"unseen": words.UNSEEN_PLACES_UNREAD}, ("needs", "latest", "glance", "started")),
    "output": ({"started": words.STARTED_OUTPUT_UNREAD}, ("needs", "latest", "glance", "unseen")),
    "passed": ({}, tuple(PARTS))}


@pytest.mark.parametrize("name", READS)
@pytest.mark.parametrize("held", (True, False), ids=("something held", "nothing held"))
def test_a_read_that_fails_is_said_in_its_place_once_in_the_journal_and_the_other_parts_stand(
        alpha, monkeypatch, caplog, name, held):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    s, tenant, at, c = alpha["store"], alpha["tenant"], alpha["clock"], alpha["client"]
    if held:
        lines_of(s, tenant, alpha["tmp"], "a-server.example", at(), [finding(at(), "a high thing"),
                                                                   ("hole", at(), "a notifier")])
        heard(s, tenant, "b-desktop.example", at(), beat=20)
        at.t += 61
    whole = c.get("/overview").text
    failing(monkeypatch, name)
    text = [c.get("/overview") for _n in range(2)][-1]
    assert text.status_code == 200 and "a detail of the store" not in text.text
    text, (failed, standing) = text.text, UNREAD[name]
    for where, unread in failed.items():
        assert escaped(unread) in part(text, where) and escaped(unread) not in part(whole, where), where
    for where in standing:
        assert part(text, where) == part(whole, where), where   # not a word of it is changed
    assert not [word for word in CALM if word in part(text, "needs")]   # G-1: whatever failed
    if name in ("events", "findings"):   # rule 4: neither nought nor quiet
        assert words.LATEST_NONE not in text and strip(text)[0] == (words.STRIP_ALERTS_UNREAD, "unseen", None,
                                                                    ALARMS)
        assert words.FLEET_EMPTY not in part(text, "needs")
    if name == "alarms":
        assert numbers(text) == [] and words.STRIP_UNREAD in [i[0] for i in strip(text)]
    if name in ("endpoints", "places_overview"):
        assert words.UNSEEN_NONE not in text and words.UNSEEN_NO_ENDPOINT not in text
    if name == "endpoints" and held:   # the count was read, and says what the rows cannot
        assert beneath(text) == [("1 silent endpoint not shown here", SILENT)]
    lines = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(lines) == len(set(lines)) == 1 and "StoreError" in lines[0]   # said once, and by its part
    assert tenant not in lines[0] and "a detail" not in lines[0]


# --- E-6: a busy store ends the page at its first wait ---

def test_the_overview_stops_at_its_first_wait_on_a_busy_store_as_the_endpoints_page_does(alpha, monkeypatch):
    asked = []

    def busy(name):
        def waited(self, *given, **named):
            asked.append(name)
            raise store.Busy(store.BUSY_SAID)
        return waited
    for name in READS + ("alarms_count",):
        monkeypatch.setattr(store.Store, name, busy(name))
    pages = {}
    for path in ("/fleet", "/overview"):
        del asked[:]
        pages[path] = alpha["client"].get(path)
        assert len(asked) == 1, path   # one wait, and no other read after it
        assert pages[path].status_code == 503 and pages[path].text.count(escaped(words.STORE_BUSY)) == 1
        assert escaped(words.ERRORS[503]) not in pages[path].text   # ADR-0029 I-4: busy, and not "not served"
    assert pages["/overview"].text == pages["/fleet"].text


# --- E-1: a character that cannot be written ---

LONE_ONE, LONE_TWO = "\ud800", "\udfff"   # each half of a pair, alone: UTF-8 writes neither


def lone_line(alpha, name="a-server.example"):
    """An endpoint's line, kept as it came, whose summary and subject hold such characters."""
    at = alpha["clock"]()
    lines_of(alpha["store"], alpha["tenant"], alpha["tmp"], name, at, [
        finding(at, "before %s after <b>" % LONE_ONE, path="/srv/%s/x" % LONE_TWO)])
    (row,) = alpha["store"].events(alpha["tenant"], alarmed=True)
    assert b"\\ud800" in row["line"] and b"\\udfff" in row["line"]
    return row["line"]


def test_a_text_that_cannot_be_written_is_shown_with_its_mark_and_the_page_says_so_once_in_sight(alpha):
    s, tenant, c = alpha["store"], alpha["tenant"], alpha["client"]
    line = lone_line(alpha)
    s.case_make(tenant, "A case", web.now(), "alpha-admin", lambda n: words.record_case_made(n, "A case"))
    s.case_add(tenant, 1, web.now(), "alpha-admin", lambda g: "added", lines=[1])
    alpha["clock"].t += 1   # a span ends before the moment it is asked at
    told = escaped(words.TEXT_UNWRITTEN)
    for path in ("/overview", "/findings", "/endpoint?name=a-server.example",
                 "/timeline?name=a-server.example"):
        page = c.get(path)
        assert page.status_code == 200 and "before \ufffd after &lt;b&gt;" in page.text, path
        assert "/srv/\ufffd/x" in page.text or path.startswith("/timeline"), path   # which shows no subject
        assert page.text.count(told) == 1 and told in body(page.text), path   # once, and not in the closed part
        assert "unwritten-->" not in page.text, path
    assert 'aria-label="Open: before \ufffd after' in c.get("/overview").text   # in an attribute too
    for path in ("/fleet", "/record", "/accounts", "/glossary", "/case?n=1"):
        page = c.get(path)   # where no such text is shown (a case shows neither), nothing of it
        text = page.text
        assert page.status_code == 200 and told not in text, path
        assert "unwritten" not in text and "\ufffd" not in text, path
    assert [r["line"] for r in s.events(tenant, alarmed=True)] == [line]   # what is kept is as it came


def test_what_an_endpoint_names_that_it_cannot_see_is_written_so_too(alpha):
    alpha["store"].endpoint_heard(alpha["tenant"], "a-server.example", fx.ENGINE_VERSION, "none",
                                  ["a folder named %s" % LONE_ONE], alpha["clock"](), beat=3600)
    for path in ("/overview", "/endpoint?name=a-server.example"):
        page = alpha["client"].get(path)
        assert page.status_code == 200 and "a folder named \ufffd" in page.text, path
        assert page.text.count(escaped(words.TEXT_UNWRITTEN)) == 1, path


def test_every_page_is_made_through_the_one_place_and_holds_the_words_of_it(alpha):
    whole = []
    for name in sorted(os.listdir(web.TEMPLATES)):
        with open(os.path.join(web.TEMPLATES, name), encoding="ascii") as handle:
            text = handle.read()
        if "<!doctype" in text:
            whole.append(name)
            assert text.count("<!--unwritten-->") == text.count("<!--/unwritten-->") == 1, name
            assert "{{ w.TEXT_UNWRITTEN }}" in between(text, "<!--unwritten-->", "<!--/unwritten-->"), name
        else:
            assert "unwritten-->" not in text and (name in ("parts.html", "report_tables.html") or (
                "{% extends \"base.html\" %}" in text or "{% extends \"door.html\" %}" in text)), name
    assert whole == ["base.html", "door.html", "error.html"]
    pages = alpha["app"].console.pages
    for name, given in (("error.html", {"code": 503, "seat": None, "said": "x%sy" % LONE_TWO}),
                        ("door.html", {"title": "A door", "message": "x%sy" % LONE_TWO, "tone": "calm"})):
        text = pages.get_template(name).render(w=words, **given)
        assert "x\ufffdy" in text and text.count(escaped(words.TEXT_UNWRITTEN)) == 1, name
        given = {k: v.replace(LONE_TWO, "") if isinstance(v, str) else v for k, v in given.items()}
        assert escaped(words.TEXT_UNWRITTEN) not in pages.get_template(name).render(w=words, **given), name
        text.encode("utf-8")


# --- D-8: the strip's alarms, and B-1 ---

def test_the_strip_says_how_many_alarms_stand_among_the_newest_alerts_on_every_page(alpha):
    s, tenant, at, c = alpha["store"], alpha["tenant"], alpha["clock"], alpha["client"]
    lines_of(s, tenant, alpha["tmp"], "a-server.example", at(), [
        finding(at(), "a high thing"), finding(at(), "a low thing", "low"), ("hole", at(), "a notifier")])
    heard(s, tenant, "b-desktop.example", at(), beat=20)
    at.t += 61
    assert s.silences(tenant, at()) == 1   # a silence is counted as one, and not as an alarm too
    s.console_finding(tenant, "a detail of a start", at())
    for path in ("/overview", "/fleet", "/findings", "/findings?before=2", "/record", "/glossary"):
        assert strip(c.get(path).text) == counts(1, 1, alarms=4), path   # read as a count, or with its page
    page = c.get("/findings").text   # what the Alerts page marks as an alarm, so many times
    assert body(page).count('<span class="state state-alarm">') - body(page).count('role="alert"') == 4
    assert "never reported" not in c.get("/record").text.lower()
    assert words.strip_alarms(1) == "1 alarm among the newest alerts"


def test_the_strip_says_how_many_records_are_broken(alpha):
    lines_of(alpha["store"], alpha["tenant"], alpha["tmp"], "a-server.example", alpha["clock"](), [
        ("watch", alpha["clock"](), None), ("watch", alpha["clock"](), None)], skip=(1,))
    for path in ("/overview", "/fleet", "/record"):
        assert strip(alpha["client"].get(path).text) == counts(0, 1, broken=1), path
    assert words.strip_said("break", 1) == "1 record broken"


def test_the_count_of_alarms_is_what_the_first_page_of_alerts_marks_in_both_its_lists(url, clock, tmp_path):
    """E-6: a count alone, and the same number, whatever stands past the page; None: over all."""
    s, code, application = made(url)
    try:
        c = client(application)
        assert first_run(c, code).status_code == 200
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        tenant = s.tenant_named("Alpha organisation")
        lines_of(s, tenant, tmp_path, "a-server.example", clock(), [
            finding(clock(), "thing %d" % n) for n in range(4)] + [("hole", clock(), "a notifier")])
        heard(s, tenant, "b-desktop.example", clock(), beat=20)
        s.console_finding(tenant, "a detail of a start", clock())
        clock.t += 61
        assert s.silences(tenant, clock()) == 1
        s.heard(tenant, "b-desktop.example", clock())
        s.console_finding(tenant, "a detail of another", clock())
        s.group_add(tenant, "ab" * 16, "lab", clock(), ("alpha-admin", "a group made"))
        assert s.alarms_count(tenant) == 5 + 2
        for page_, wanted in ((2, 2 + 1), (3, 3 + 1), (5, 5 + 2), (200, 7)):
            with pytest.MonkeyPatch.context() as patched:
                patched.setattr(web, "PAGE", page_)
                shown = body(c.get("/findings").text)
                marked = shown.count('<span class="state state-alarm">') - shown.count('role="alert"')
                assert s.alarms_count(tenant, newest=page_) == marked == wanted, page_
                assert strip(c.get("/record").text)[0][0] == words.strip_alarms(wanted)
        with pytest.raises(store.StoreError):
            s.alarms_count(tenant, newest=0)
    finally:
        s.close()


def test_the_newest_alerts_and_the_counts_are_read_once_for_a_page_and_no_line_for_the_strip(
        alpha, monkeypatch):
    asked = []
    for name in ("events", "findings", "alarms", "alarms_count"):
        real = getattr(store.Store, name)
        monkeypatch.setattr(store.Store, name, lambda self, *given, _n=name, _r=real, **named: asked.append(
            _n) or _r(self, *given, **named))
    for path, wanted in (("/overview", ["alarms", "events", "findings"]),
                         ("/findings", ["alarms", "events", "findings"]),
                         ("/fleet", ["alarms", "alarms_count"]), ("/record", ["alarms", "alarms_count"])):
        del asked[:]
        assert alpha["client"].get(path).status_code == 200
        assert sorted(asked) == wanted, path   # E-6


def test_the_strip_s_alarms_not_read_are_said_on_the_page_and_once_in_the_journal(alpha, monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="raqib2.server.web")
    failing(monkeypatch, "alarms_count")
    for path in ("/record", "/accounts", "/fleet"):
        page = alpha["client"].get(path)
        assert page.status_code == 200 and strip(page.text) == [
            (words.STRIP_ALERTS_UNREAD, "unseen", None, ALARMS)] + counts(0, 0)[1:], path
        assert "a detail of the store" not in page.text
    lines = [r.getMessage() for r in caplog.records]
    assert lines.count(words.LOG_STRIP_ALERTS_UNREAD % "StoreError") == 1


# --- B-5: a page that is no place marks the place it is reached from ---

def test_a_page_that_is_no_place_marks_the_place_it_is_reached_from(url, clock, capsys):
    p = provider_installation(url, clock, capsys)
    s = p["store"]
    try:
        tenant = s.tenant_named("Alpha organisation")
        heard(s, tenant, "a-server.example", clock())
        s.case_make(tenant, "A case", web.now(), "alpha-admin", lambda n: words.record_case_made(n, "A case"))
        assert sign_in(p["admin"], "Alpha organisation", "alpha-admin").status_code == 303

        def marked(c, path):
            page = c.get(path)
            assert page.status_code == 200, path
            return re.findall(r'<a href="([^"]*)" class="here" aria-current="([a-z]+)">', side(page.text))
        for path, place in (("/endpoint?name=a-server.example", "/fleet"),
                            ("/timeline?name=a-server.example", "/fleet"), ("/case?n=1", "/cases"),
                            ("/group?id=" + store.ALL, "/groups")):
            assert marked(p["admin"], path) == [(place, "true")], path
        for path in ("/overview", "/fleet", "/cases"):
            assert marked(p["admin"], path) == [(path, "page")]
        assert marked(p["admin"], "/glossary") == []   # the person's own: marked in the menu at their name
        assert marked(p["op"], "/provider/record") == [("/provider", "true")]
        assert marked(p["op"], "/provider") == [("/provider", "page")]
    finally:
        s.close()


# --- D-9: two columns, and one ---

def test_the_parts_stand_in_two_columns_the_first_wider_and_in_one_when_narrow_in_the_order_ruled():
    text = css()
    wide, narrow = text.split("@media (max-width: 799px)", 1)
    first, second = re.search(r"\.overview \{ display: grid; grid-template-columns: minmax\(0, ([0-9.]+)fr\) "
                              r"minmax\(0, ([0-9.]+)fr\)", wide).groups()
    assert float(first) > float(second)
    assert ".overview { grid-template-columns: minmax(0, 1fr); }" in narrow
    order = re.findall(r"\.([a-z-]+) \{ order: ([0-9]); \}", narrow)
    assert order == [("needs", "1"), ("glance", "2"), ("latest", "3"), ("unseen-part", "4"), ("started", "5")]


# --- D-10, rule 11 ---

def test_a_second_customer_s_counts_and_rows_are_on_no_page_of_the_first(url, clock, tmp_path, monkeypatch):
    s, code, application = made(url)
    try:
        a = client(application)
        assert first_run(a, code).status_code == 200
        one, two = s.tenant_named("Alpha organisation"), store.new_tenant_id()
        s.tenant_add(two, "Beta organisation", clock())
        add_account(s, two, "beta-admin", "administrator")
        b = client(application)
        for c, name in ((a, "alpha"), (b, "beta")):
            assert sign_in(c, name.capitalize() + " organisation", name + "-admin", PASSWORD).headers[
                "location"] == "/overview"
        s.endpoint_heard(two, "beta-quiet.example", fx.ENGINE_VERSION, "none", ["a beta blind spot"], clock(),
                         beat=20)
        lines_of(s, two, tmp_path, "beta-server.example", clock(), [
            ("watch", clock(), None), ("watch", clock(), None), finding(clock(), "a beta thing"),
            ("hole", clock(), "a beta hole")], skip=(1,))
        s.console_finding(two, "a beta start", clock())
        heard(s, one, "alpha-server.example", clock())
        clock.t += 61
        asked = []
        for name in ("alarms", "events", "findings", "endpoints", "policy_states", "places_overview", "output",
                     "passed", "group_list"):
            for cls in [k for k in (store.Store, store.Stores) if name in vars(k)]:
                real = vars(cls)[name]
                monkeypatch.setattr(cls, name, lambda self, tenant, *given, _r=real, **named: asked.append(
                    tenant) or _r(self, tenant, *given, **named))
        text = a.get("/overview").text
        assert set(asked) == {one} and "beta" not in text.lower()
        assert strip(text) == counts(0, 1) and numbers(text) == [(1, "seen", "ACTIVE", "Reporting"),
                                                                (0, "unseen", "SILENT", "Silent")]
        assert needs(text) == [] and counted(text) == as_read(0, 1, 0, 0)
        assert words.LATEST_NONE in part(text, "latest")
        assert [to for _said, to in unseen(text)] == ["/endpoint?name=alpha-server.example"] * 3
        for path in ("/fleet", "/findings", "/record", "/glossary", "/accounts", "/second-factor"):
            shown = a.get(path).text
            assert strip(shown) == counts(0, 1) and "beta" not in shown.lower(), path
        del asked[:]
        text = b.get("/overview").text   # and Beta's own are on its page
        assert set(asked) == {two} and "alpha" not in text.lower()
        assert [r[0] for r in needs(text)] == ["High", "Alarm", "Silent", "Record broken", "Hole in capture"]
        assert strip(text) == counts(1, 1, alarms=3, broken=1)
    finally:
        s.close()


def test_an_operator_entered_into_one_customer_sees_on_the_overview_nothing_of_the_second(
        url, clock, capsys, tmp_path):
    """E-8, rule 11."""
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        one, two = s.tenant_named("Alpha organisation"), store.new_tenant_id()
        s.tenant_add(two, "Beta organisation", clock())
        for tenant, name in ((one, "alpha"), (two, "beta")):
            s.endpoint_heard(tenant, name + "-quiet.example", fx.ENGINE_VERSION, "none", [
                "an %s blind spot" % name], clock(), beat=20)
            lines_of(s, tenant, tmp_path, name + "-server.example", clock(), [
                finding(clock(), "an %s thing" % name)] * (1 if tenant == one else 3) + [
                ("hole", clock(), "an %s hole" % name)])
        clock.t += 61
        for tenant, own, other, alarms in ((one, "alpha", "beta", 2), (two, "beta", "alpha", 4)):
            assert op.post("/provider", data={
                "form": form_of(op.get("/provider")), "act": "enter", "role": "auditor", "tenant": tenant,
                "reason": "a ticket"}).headers["location"] == "/overview"
            text = op.get("/overview").text
            assert other not in text.lower() and strip(text) == counts(1, 1, alarms=alarms), own
            assert [r[0] for r in needs(text)] == ["High"] * (alarms - 1) + ["Silent", "Hole in capture"]
            assert numbers(text) == [(1, "seen", "ACTIVE", "Reporting"), (1, "unseen", "SILENT", "Silent")]
            assert "an %s thing" % own in part(text, "latest") and "an %s blind spot" % own in part(
                text, "unseen")
    finally:
        s.close()
