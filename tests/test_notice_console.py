"""ADR-0015 decisions 2 and 7 (P4.5), on the console: what a person is shown set from the group's page - a guarded
act, judged and kept as a policy, its key in the document only where not the default; showing less a hole that asks
a reason, is a line of the record with who chose it, and carries an alarm; before a group's first setting that is not
the default, its endpoints that have not said what they told their people counted and asked for in words (as ADR-0014
G-5); the beat's three counts kept per endpoint, another organisation's never read, and shown on the endpoint's page,
the last a line of its own."""

import html
import json
import re

from raqib2 import notice
from raqib2.server import api, policy as console_policy, store, web, words
from test_ingest import PASSWORD, clock, console_of, enrolled, form_of, make_token, raw, url  # noqa: F401
from test_policy import escaped, group_page, said
from test_policy_places import CONFIRM, in_force, last_act
import test_ingest  # noqa: E402
import server_fixtures as fx  # noqa: E402


def console_of(url_, *args, **kwargs):  # noqa: F811 - ADR-0023 K-8 q-2: on a database server a policy is judged in
    """the installation's own folder, the state's: the console is given one there, as install-server.sh gives it."""
    return test_ingest.console_of(url_, *args, state=fx.state_of(url_), **kwargs)


SINCE = "2026-12-03T10:00:00.000Z"


def confirm_form(page):
    """The confirmation's form as the page gives it (P4.5b, A-10: the card's own words): its hidden values."""
    part = page.split(escaped(words.NOTICES_CONFIRM_SAID))[1].split("</form>")[0]
    return {k: html.unescape(v) for k, v in re.findall(r'<input type="hidden" name="([a-z_]+)" value="([^"]*)"', part)}


def act(c, page, **data):
    return c.post(page, data=dict({"form": form_of(c.get(page)), "mine": PASSWORD}, **data))


def heard(s, tenant, name, notices=None):
    """An endpoint heard; notices: the counts it said (None: an agent of 0.21.0 or before says nothing of them)."""
    if notices is not None:
        notices = dict({"before": None, "road": None}, **notices)
    s.endpoint_heard(tenant, name, "0.19.0+r2.6", "none", [], web.now(), said={"off": [], "more": 0, "refused": None},
                     notices=notices)


def test_what_a_person_is_shown_is_set_by_a_guarded_act_held_only_where_not_the_default_and_less_is_a_hole(url, clock):
    s, tenant, application, c = console_of(url)
    try:
        page = c.get(group_page())
        assert escaped(words.NOTICES_SAYS) in page.text and escaped(words.notices_said(notice.DEFAULT)) in page.text
        assert escaped(words.NOTICES_LESS_SAYS) in page.text   # P4.5b (A-5): what showing less does, said
        refused = c.post(group_page(), data={"form": form_of(page), "mine": "not it", "act": "notices",
                                             "level": "high", "places": "always"})
        assert refused.status_code == 403 and s.policy(tenant, store.ALL) is None   # guarded
        same = act(c, group_page(), act="notices", level="all", places="always")
        assert same.status_code == 400 and said(same) == [escaped(words.POLICY_UNCHANGED)]
        hole = words.notices_hole("level", notice.DEFAULT, {"level": "high", "places_always": True})
        high = act(c, group_page(), act="notices", level="high", places="always")
        assert high.status_code == 400 and said(high) == [escaped(words.policy_reason_needed([hole]))]
        high = act(c, group_page(), act="notices", level="high", places="always", reason="an investigation")
        assert high.status_code == 200, said(high)
        held = s.policy(tenant, store.ALL)
        assert json.loads(held["document"])["notices"] == {"level": "high", "places_always": True}
        assert last_act(s, tenant)["alarm"] == 1 and hole in last_act(s, tenant)["detail"]
        line = [r for r in s.record(tenant) if "what a person is shown set" in r["what"]][-1]
        assert line["who"] == "alpha-admin" and "reason: an investigation" in line["what"]   # who chose it
        assert escaped(words.notices_said({"level": "high", "places_always": True})) in high.text
        more = act(c, group_page(), act="notices", level="all", places="always")   # showing more asks nothing
        assert more.status_code == 200 and "notices" not in json.loads(s.policy(tenant, store.ALL)["document"])
        assert not last_act(s, tenant)["alarm"]
        assert s.policy(tenant, store.ALL)["document"] == console_policy.canonical(console_policy.empty())   # bytes
        none = act(c, group_page(), act="notices", level="none", places="level", reason="the commander's word")
        assert none.status_code == 200 and in_force(s, tenant)["notices"] == {"level": "none", "places_always": False}
        assert "every reach of a protected place" in last_act(s, tenant)["detail"]
        for wrong in ({"level": "some", "places": "always"}, {"level": "all", "places": "never"}):
            got = act(c, group_page(), act="notices", reason="x", **wrong)
            assert got.status_code == 400 and said(got) == [escaped(words.NOTICES_WRONG)]
    finally:
        s.close()


def test_before_a_group_s_first_setting_not_the_default_its_endpoints_that_say_no_notices_are_counted_and_asked(
        url, clock):
    s, tenant, application, c = console_of(url)
    try:
        heard(s, tenant, "this.example", notices={"made": 0, "policy": 0, "nobody": 0, "since": SINCE})
        heard(s, tenant, "older.example")   # an agent of 0.21.0 says nothing of them
        assert s.notices_unsaid(tenant, store.ALL) == 1
        setting = {"act": "notices", "level": "high", "places": "always", "reason": "a trial"}
        asked = act(c, group_page(), **setting)
        assert asked.status_code == 409 and escaped(words.notices_first_asks(1)) in asked.text
        assert asked.text.count(escaped(words.NOTICES_CONFIRM)) == 2 and escaped(words.PLACE_CONFIRM) not in asked.text
        assert s.policy(tenant, store.ALL) is None   # nothing kept
        value = html.unescape(CONFIRM.search(asked.text).group(1))
        other = act(c, group_page(), confirm=value, **dict(setting, level="none"))   # another act's value
        assert other.status_code == 409 and s.policy(tenant, store.ALL) is None
        assert 'value="a trial"' in asked.text   # the reason given, carried into the confirmation's own field
        done = c.post(group_page(), data=dict(confirm_form(asked.text), mine=PASSWORD, reason="a trial"))
        assert done.status_code == 200 and in_force(s, tenant)["notices"]["level"] == "high"
        again = act(c, group_page(), act="notices", level="none", places="always", reason="more")
        assert again.status_code == 200, said(again)   # not the first: nothing asked
    finally:
        s.close()


def test_the_beat_s_three_counts_are_kept_and_shown_the_last_a_line_of_its_own_and_another_s_never(
        url, clock, tmp_path):
    s, tenant, application, c = console_of(url)
    try:
        _got, token = make_token(c)
        one, _events = enrolled(tmp_path, application, token, name="wire.example")
        beat = {"beat": 60, "engine": "0.19.0+r2.6", "policy": "none", "blind": [], "waiting": 0, "more": False,
                "gaps": [], "takes": True, "notices": {"made": 5, "policy": 0, "nobody": 1, "since": SINCE, "before": 2},
                "road": {"answered": 9, "refused": 2, "busy": 1, "slow": 3, "gone": 4, "fault": 1}}
        got = raw(application, "beat", beat, credential=one.credential())
        assert got.status_code == 200 and got.json()["word"] == "heard"
        assert s.notices_said(tenant, "wire.example") == {"made": 5, "policy": 0, "nobody": 1, "since": SINCE,
                                                         "at": s.notices_said(tenant, "wire.example")["at"],
                                                         "before": 2, "road": {"answered": 9, "refused": 2, "busy": 1, "slow": 3, "gone": 4, "fault": 1}}
        page = c.get("/endpoint?name=wire.example").text   # A-4, A-7: counts alone, no alarm of a count
        road = words.road_said({"answered": 9, "refused": 2, "busy": 1, "slow": 3, "gone": 4, "fault": 1})
        assert escaped(words.notices_before(2)) in page and '<p class="road-said">%s</p>' % escaped(road) in page
        heard(s, tenant, "quiet.example")
        page = c.get("/endpoint?name=quiet.example").text
        assert escaped(words.NOTICES_UNSAID) in page and "notices-made" not in page and "road-said" not in page
        heard(s, tenant, "told.example", notices={"made": 3, "policy": 1, "nobody": 2, "since": SINCE})
        page = c.get("/endpoint?name=told.example").text
        assert escaped(words.notices_made(3, SINCE)) in page and escaped(words.notices_policy(1)) in page
        assert 'class="notices-nobody notice alarm" role="alert">%s' % escaped(words.notices_nobody(2)) in page
        assert escaped(words.ROAD_UNSAID) in page and escaped(words.NOTICES_BEFORE_UNSAID) in page
        heard(s, tenant, "told.example")   # a beat that says nothing of them keeps the last
        assert s.notices_said(tenant, "told.example")["made"] == 3
        heard(s, tenant, "told.example", notices={"made": 4, "policy": 1, "nobody": 0, "since": SINCE})
        page = c.get("/endpoint?name=told.example").text
        assert 'class="notices-nobody quiet">' in page
        assert s.notices_said(store.new_tenant_id(), "told.example") is None   # another organisation's: nothing
    finally:
        s.close()


def test_the_beat_s_reading_of_the_counts_takes_its_form_alone_and_never_costs_the_beat():
    assert api.notices_of({"notices": {"made": 1, "policy": 2, "nobody": 3, "since": SINCE}}) == {
        "made": 1, "policy": 2, "nobody": 3, "since": SINCE, "before": None, "road": None}
    road = {"answered": 1, "refused": 2, "busy": 3, "slow": 4, "gone": 5, "fault": 6}
    assert api.notices_of({"notices": {"made": 1, "policy": 2, "nobody": 3, "since": SINCE, "before": 7},
                           "road": dict(road, caller="uid:1")}) == {   # A-4: counts alone, nothing of who called
        "made": 1, "policy": 2, "nobody": 3, "since": SINCE, "before": 7, "road": road}
    assert api.notices_of({"notices": {"made": 1, "policy": 2, "nobody": 3}, "road": dict(road, fault=-1)})[
        "road"] is None
    assert api.notices_of({"notices": {"made": 1, "policy": 2, "nobody": 3, "since": "yesterday"}})["since"] is None
    for wrong in ({}, {"notices": []}, {"notices": {"made": -1, "policy": 0, "nobody": 0}},
                  {"notices": {"made": True, "policy": 0, "nobody": 0}}, {"notices": {"made": 1, "policy": 0}}):
        assert api.notices_of(wrong) is None
    assert set(api.notices_of({"notices": {"made": 1, "policy": 2, "nobody": 3, "since": SINCE, "owner": "uid:1"}})
               ) == {"made", "policy", "nobody", "since", "before", "road"}   # nothing else is kept of what it says
