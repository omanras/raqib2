"""ADR-0029 Amendment AK (P16.2): AK-2, an output that holds no token says so - in the failure its pass keeps, in a
trial's answer and its line; AK-3, no output is set, or turned on, with no token - by its form as a browser sends
it, and by the store itself; AK-5, the console looks again, on the server's timer, at a key it holds as in trouble:
what a look says, once; what it does not write; whose key it reads; and how often. Made-up keys and tokens alone;
no test waits for a minute: each sets the one clock the console reads. AK-1 and AK-4 are held in
tests/test_administration_pages.py. On SQLite and on each database that RAQIB2_TEST_DATABASES names."""

import logging
import os

import pytest

import server_fixtures as fx
import test_overview
from raqib2.server import api, apart, store, web, words
from test_administration_pages import TOKEN as OWN_TOKEN
from test_administration_pages import held_token, own, page, standing  # noqa: F401 - own: a fixture
from test_console_forms import Browser, marks  # noqa: F401 - marks: a fixture
from test_output import TOKEN, Stand, filled, outputs
from test_output import console as console_of
from test_server_web import clock, escaped, fast_digests, url  # noqa: F401
from test_stores_p103 import keys   # noqa: F401

OTHER = "https://other.example:8088"
PAGES = ("/overview", "/output", "/accounts", "/settings", "/second-factor")


# --- AK-2: the two states of an output whose token is not given, told apart by its row ---

@pytest.mark.parametrize("token, why", ((fx.SEALED_KEY, words.OUTPUT_KEY_UNOPENED), ("", words.OUTPUT_TOKEN_UNHELD)),
                         ids=("held-not-opened", "none-held"))
def test_the_pass_and_a_trial_say_whether_none_is_held_or_the_one_held_is_not_opened(url, tmp_path,  # noqa: F811
                                                                                     token, why):
    """AK-2: the failure kept and its finding's words, the trial's answer and its line of the record; nothing sent."""
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant, stand, other = a["tenant"], Stand(), {
            words.OUTPUT_KEY_UNOPENED: words.OUTPUT_TOKEN_UNHELD,
            words.OUTPUT_TOKEN_UNHELD: words.OUTPUT_KEY_UNOPENED}[why]
        held_token(url, tenant, token)
        sender = outputs(s, stand, {})   # no key opens it
        assert sender.offer(tenant, fx.at(51)) is True
        row = s.output(tenant)
        assert (row["failure"], row["failures"]) == (why, 1)
        assert s.output_trial_ask(tenant, fx.at(52), (a["who"], "a trial asked"))
        assert sender.offer(tenant, fx.at(53)) is True
        row = s.output(tenant)
        assert row["trial_answer"] == words.output_trial_failed(why) and row["trial_asked"] is None
        lines = [r["what"] for r in s.record(tenant, newest=True)]
        assert words.record_output([words.record_trial(False, why)]) in lines
        assert other not in " ".join(lines + [row["failure"], row["trial_answer"]]) and stand.calls == []
    assert "holds no token" in words.OUTPUT_TOKEN_UNHELD and "key" not in words.OUTPUT_TOKEN_UNHELD


# --- AK-3: no output is set, or turned on, with no token ---

def test_the_store_sets_no_output_with_no_token_where_none_is_held_and_changes_nothing(url, tmp_path):  # noqa: F811
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant, who = a["tenant"], (a["who"], "the output set")
        held_token(url, tenant, "")
        fx.tamper(url, lambda st: st.update(st.OUTPUTS).where(st.OUTPUTS.c.tenant == tenant).values(enabled=0))
        before = (s.output(tenant), s.record(tenant), s.findings(tenant))
        for address in ("https://collector.example:8088", OTHER):
            for enabled in (True, False):
                with pytest.raises(store.TokenNone):   # never "the one held": that one is SecretNeeded itself
                    s.output_set(tenant, fx.output_settings(address, token=None, enabled=enabled), fx.at(52), who)
                assert (s.output(tenant), s.record(tenant), s.findings(tenant)) == before, (address, enabled)
        row = s.output_set(tenant, fx.output_settings(token=fx.SEALED_KEY), fx.at(53), who)   # one given: taken
        assert row["enabled"] == 1 and row["token"] == fx.SEALED_KEY
        row = s.output_set(tenant, fx.output_settings(token=None, index="main"), fx.at(54), who)   # one held: kept
        assert (row["target_index"], row["token"]) == ("main", fx.SEALED_KEY)
        with pytest.raises(store.SecretNeeded) as said:
            s.output_set(tenant, fx.output_settings(OTHER, token=None, index="main"), fx.at(55), who)
        assert not isinstance(said.value, store.TokenNone) and s.output(tenant)["address"] == (
            "https://collector.example:8088")


def test_the_form_of_outputs_sent_with_no_token_is_refused_where_none_is_held(
        url, clock, marks):  # noqa: F811
    """AK-3, by the form as a browser reads it and sends it, its token's field left empty."""
    s, tenant, application, c = console_of(url)
    try:
        b, sealed = Browser(c, clock), application.console.seal_as([tenant, web.output.OWNER], TOKEN)
        s.output_set(tenant, fx.output_settings(token=sealed, enabled=False), clock(), ("alpha-admin", "set"))

        def sent(**typed):
            shown = b.open("/output")
            return b.send(shown, shown.form("set"), typed)

        def answer(got):
            return [w for w in ("OUTPUT_SET", "OUTPUT_TOKEN_NEEDED", "OUTPUT_TOKEN_NEEDED_NONE", "OUTPUT_SECRET_AGAIN")
                    if ">%s</p>" % escaped(getattr(words, w)) in got.text], got.status_code
        held_token(url, tenant, "")
        before = s.output(tenant), s.record(tenant)
        for typed in ({}, {"enabled": True}, {"address": OTHER}, {"address": OTHER, "enabled": True}):
            got = sent(**typed)
            assert answer(got) == (["OUTPUT_TOKEN_NEEDED_NONE"], 400), typed
            assert "the one held" not in got.text and (s.output(tenant), s.record(tenant)) == before, typed
            assert '<details class="opens" id="act-set" open>' in got.text
        assert answer(sent(token=TOKEN, enabled=True)) == (["OUTPUT_SET"], 200)   # one given
        assert s.output(tenant)["enabled"] == 1 and application.console.output_token(
            tenant, s.output(tenant)["token"]) == TOKEN
        assert answer(sent(index="main")) == (["OUTPUT_SET"], 200)   # one held, none given: as today
        assert answer(sent(address=OTHER)) == (["OUTPUT_SECRET_AGAIN"], 400)
        assert s.output(tenant)["address"] == "https://collector.example:8088"
    finally:
        s.close()
    assert "holds none" in words.OUTPUT_TOKEN_NEEDED_NONE and "Nothing was changed." in words.OUTPUT_TOKEN_NEEDED_NONE


# --- AK-5: the look on the server's timer ---

class Looks:
    """A store, its console and the server's timer: what a look may write, read before one and after it."""

    def __init__(self, s, made, at, caplog, monkeypatch):
        self.s, self.made, self.at, self.caplog, self.read = s, made, at, caplog, []
        self.timer = api.Timer(s, made)
        real = made.key_read

        def key_read(tenant, make, keep=True):
            self.read.append(tenant)
            return real(tenant, make, keep)
        monkeypatch.setattr(made, "key_read", key_read)
        made.outputs.transport = Stand()   # no output of these tests is on; and if one were, nothing is called

    def after(self, seconds):
        """The tick of a moment that many seconds on: the tenants whose key it read."""
        self.at.t += seconds
        del self.read[:]
        self.timer.tick()
        assert self.timer.faults == 0
        return list(self.read)

    def kept(self):
        return {"findings": self.s.installation_findings(open_only=False), "record": self.s.installation_record(),
                "said": dict(self.made.keys_said), "log": [
                    (r.name, r.getMessage()) for r in self.caplog.records if r.levelno >= logging.WARNING]}

    def lines(self, since):
        """The installation's record past what was kept: [(who, what)]."""
        held = {r["seq"] for r in since["record"]}
        return [(r["who"], r["what"]) for r in self.s.installation_record() if r["seq"] not in held]


def off(url_, tenant):
    """The output turned off at the database: the timer's own pass of it opens no token, so a look alone is seen."""
    fx.tamper(url_, lambda st: st.update(st.OUTPUTS).where(st.OUTPUTS.c.tenant == tenant).values(enabled=0))


@pytest.fixture
def looks(own, url, clock, caplog, monkeypatch):  # noqa: F811
    """start(): a console started now over the organisation of own, and its Looks; and the browsers signed in to it."""
    s, tenant, start, path = own
    off(url, tenant)
    caplog.set_level(logging.INFO)

    def started():
        made, seats = start()
        return Looks(s, made, clock, caplog, monkeypatch), seats
    return s, tenant, started, path


def well(suffix="alpha-organisation"):
    return words.SERVER_TIMER, words.record_key_well(suffix)


def test_a_key_put_back_is_found_well_by_the_clock_once_and_a_second_look_writes_nothing(looks, url):  # noqa: F811
    """AK-5: the finding ended, one line more by the timer and not by a start, the frame's alarm gone; no oftener than
    once a minute; between looks a page read still writes nothing (AB-2); and afterwards nothing is looked at."""
    s, tenant, started, path = looks
    os.rename(path, path + ".aside")
    look, seats = started()
    alarm = escaped(words.key_missing(store.WHY["key missing"]))
    before = look.kept()
    assert [(f["why"], f["ended"]) for f in before["findings"]] == [("key missing", None)]
    os.rename(path + ".aside", path)
    for passed in (0, 30, 29):   # the timer's first tick, its next, and one short of the minute
        assert look.after(passed) == [] and look.kept() == before, passed
    look.at.t += 31   # a look is due, and no tick has come: no page looks in its place
    for c in seats.values():
        for where in PAGES:
            text = c.get(where).text
            assert where == "/overview" or alarm in text, where
    assert look.kept() == before
    assert look.after(0) == [tenant]
    after = look.kept()
    (finding,) = after["findings"]
    assert finding["ended"] and finding["first"] == before["findings"][0]["first"] and after["said"] == {}
    assert look.lines(before) == [well()] and words.SERVER_TIMER != words.SERVER_START
    assert after["log"] == before["log"]   # a key that is well is no alarm of the log
    for role, c in seats.items():
        for where in PAGES:
            assert alarm not in c.get(where).text, (role, where)
        assert words.installation_findings(1) not in c.get("/overview").text
    for passed in (60, 30, 3600):
        assert look.after(passed) == [] and look.kept() == after, passed
    assert look.made.output_token(tenant, s.output(tenant)["token"]) == OWN_TOKEN and look.kept() == after


@pytest.mark.parametrize("trouble", ("key missing", "key another", "key unopened o1", "sealed no key o1"))
def test_a_key_still_in_trouble_in_the_same_way_is_looked_at_each_minute_and_nothing_is_written(
        looks, url, trouble):  # noqa: F811
    s, tenant, started, path = looks
    if trouble == "key unopened o1":
        held_token(url, tenant, fx.SEALED_KEY)
    else:
        os.rename(path, path + ".aside")
    if trouble == "key another":
        web.factor_key_make(path)
    if trouble == "sealed no key o1":
        fx.tamper(url, lambda st: st.delete(st.CUSTOMER_KEYS).where(st.CUSTOMER_KEYS.c.tenant == tenant))
    look, _seats = started()
    before = look.kept()
    assert before["said"] == {tenant: trouble} and [f["why"] for f in before["findings"]] == [trouble]
    assert before["record"][-1]["who"] == words.SERVER_START
    for _minute in range(5):
        assert look.after(60) == [tenant] and look.kept() == before
        assert look.after(30) == [] and look.kept() == before
        look.at.t -= 30


def test_a_changed_kind_of_trouble_is_said_once_by_the_finding_and_the_log_as_today(looks, url):  # noqa: F811
    s, tenant, started, path = looks
    os.rename(path, path + ".aside")
    look, seats = started()
    before = look.kept()
    web.factor_key_make(path)   # another key in its place
    assert look.after(60) == [tenant]
    after = look.kept()
    (finding,) = after["findings"]
    assert (finding["why"], finding["ended"], finding["first"]) == (
        "key another", None, before["findings"][0]["first"]) and finding["last"] == look.at()
    assert after["said"] == {tenant: "key another"} and look.lines(before) == []   # no line of a kind changed: as today
    assert after["log"] == before["log"] + [(web.LOG.name, words.LOG_KEY_TROUBLE)]
    assert escaped(words.key_missing(store.WHY["key another"])) in page(seats["auditor"], "/output")
    for _minute in range(3):
        assert look.after(60) == [tenant] and look.kept() == after
    os.remove(path)
    os.rename(path + ".aside", path)
    assert look.after(60) == [tenant] and look.lines(before) == [well()] and look.kept()["said"] == {}


def test_a_key_found_not_opening_what_is_held_is_found_well_without_a_restart(looks, url):  # noqa: F811
    """AK-5: the start found a key that reads well and does not open the token, and holds it in its memory. Mended by
    a token sealed again under it; and by the right key put in its place, which only the key's file can say."""
    s, tenant, started, path = looks
    sealed = s.output(tenant)["token"]
    held_token(url, tenant, fx.SEALED_KEY)
    look, seats = started()
    before = look.kept()
    assert before["said"] == {tenant: "key unopened o1"} and tenant in look.made.customer_keys
    held_token(url, tenant, look.made.seal_as([tenant, web.output.OWNER], "another-made-up-token"))
    assert look.kept() == before   # an act that seals with the key in memory says nothing, as in 0.33.0
    assert look.after(60) == [tenant] and look.lines(before) == [well()] and look.kept()["said"] == {}
    held_token(url, tenant, sealed)
    identifier = s.customer_key(tenant)
    os.rename(path, path + ".aside")
    fx.tamper(url, lambda st: st.delete(st.CUSTOMER_KEYS).where(st.CUSTOMER_KEYS.c.tenant == tenant))
    web.factor_key_make(path)   # another key, and its identifier kept as this customer's
    look, seats = started()
    before = look.kept()
    assert before["said"] == {tenant: "key unopened o1"} and look.made.output_token(tenant, sealed) is None
    os.remove(path)
    os.rename(path + ".aside", path)   # the right key put back, its identifier with it
    fx.tamper(url, lambda st: st.update(st.CUSTOMER_KEYS).where(st.CUSTOMER_KEYS.c.tenant == tenant).values(
        key_id=identifier))
    assert look.made.output_token(tenant, sealed) is None and look.kept() == before   # its memory holds the other
    assert look.after(60) == [tenant] and look.lines(before) == [well()] and look.kept()["said"] == {}
    assert look.made.output_token(tenant, sealed) == OWN_TOKEN
    assert escaped(words.key_missing("")[:60]) not in page(seats["analyst"], "/output")


def test_a_key_in_memory_whose_file_is_gone_is_held_no_more_by_a_look(looks, url):  # noqa: F811
    """AK-5: as a start holds none then. Else an act would seal with a key that is said as missing."""
    s, tenant, started, path = looks
    held_token(url, tenant, fx.SEALED_KEY)
    look, _seats = started()
    assert tenant in look.made.customer_keys
    os.rename(path, path + ".aside")
    assert look.after(60) == [tenant] and look.kept()["said"] == {tenant: "key missing"}
    assert tenant not in look.made.customer_keys
    with pytest.raises(web.KeyMissing):
        look.made.seal_as([tenant, web.output.OWNER], TOKEN)


def test_a_look_is_at_those_in_trouble_alone_and_says_each_in_its_own_finding(looks, url, clock):  # noqa: F811
    """Rule 11: three organisations, two in trouble. A detached one is not looked at, as at a start; attached again, it
    is. One whose store does not answer: nothing is said, and its alarm stands."""
    s, tenant, started, path = looks
    folder = os.path.dirname(path)
    others = {}
    made = started()[0].made
    for name in ("Beta organisation", "Gamma organisation"):
        others[name] = store.new_tenant_id()
        s.tenant_add(others[name], name, clock())
        made.seal_as([others[name], web.output.OWNER], "%s token" % name)
    beta, gamma = others.values()
    beta_path = os.path.join(folder, beta + web.KEY_SUFFIX)
    os.rename(path, path + ".aside"), os.rename(beta_path, beta_path + ".aside")
    look, _seats = started()
    before = look.kept()
    assert set(before["said"]) == {tenant, beta}
    os.rename(path + ".aside", path)
    assert sorted(look.after(60)) == sorted([tenant, beta]) and gamma not in look.read
    after = look.kept()
    mine, theirs = ([f for f in after["findings"] if f["tenant"] == t] for t in (tenant, beta))
    assert mine[0]["ended"] and theirs == [f for f in before["findings"] if f["tenant"] == beta]
    assert look.lines(before) == [well()] and after["said"] == {beta: "key missing"}
    os.rename(beta_path + ".aside", beta_path)
    assert s._directory.customer_detach(beta, clock())
    assert look.after(60) == [] and look.kept()["findings"] == after["findings"] and beta in look.made.keys_said
    assert s._directory.customer_attach(beta)
    real = look.made.sealed_kinds

    def unanswered(customer, sealer):
        raise store.NotServed("not served")
    look.made.sealed_kinds = unanswered
    after = look.kept()
    assert look.after(60) == [beta] and look.kept() == after
    look.made.sealed_kinds = real
    assert look.after(60) == [beta] and look.lines(after) == [well("beta-organisation")]
    assert look.kept()["said"] == {}


def test_a_look_whose_saying_failed_is_said_by_the_next_and_one_overtaken_says_nothing(
        looks, monkeypatch):  # noqa: F811
    s, tenant, started, path = looks
    os.rename(path, path + ".aside")
    look, _seats = started()
    before = look.kept()
    os.rename(path + ".aside", path)
    real = s.finding_ended

    def failing(*given):
        raise store.StoreError("made up: the directory is not written")
    monkeypatch.setattr(s, "finding_ended", failing)
    assert look.after(60) == [tenant]
    assert look.made.keys_said == {tenant: "key missing"} and look.kept()["findings"] == before["findings"]
    monkeypatch.setattr(s, "finding_ended", real)
    assert look.after(60) == [tenant] and look.lines(before) == [well()] and look.kept()["said"] == {}
    os.rename(path, path + ".aside")
    look, _seats = started()
    os.rename(path + ".aside", path)
    read, opened = look.made.key_read, []

    def overtaken(customer, make, keep=True):   # while the look reads, an act opens with the key put back
        monkeypatch.setattr(look.made, "key_read", read)
        opened.append(look.made.output_token(tenant, s.output(tenant)["token"]))
        raise web.KeyMissing("key missing")
    monkeypatch.setattr(look.made, "key_read", overtaken)
    before = look.kept()
    look.after(60)
    assert opened == [OWN_TOKEN] and look.kept()["log"] == before["log"]
    assert look.made.keys_said == {} and tenant in look.made.customer_keys
    assert look.lines(before) == [(words.SERVER_START, well()[1])]   # the act's line alone, by the road it has
    assert [f["ended"] is None for f in look.kept()["findings"]] == [False, False]


def test_the_looks_are_apart_and_bounded_and_the_one_that_waited_longest_is_first(looks):  # noqa: F811
    """AK-5, ADR-0023 decision 6: no look holds the tick past one deadline of the timer's; one not reached is not
    counted as looked at, and none waits for ever behind the others. A clock set back does not stop the looks."""
    _s, _tenant, started, _path = looks
    made = started()[0].made
    begun, room = [], 1

    class Narrow:
        def each(self, kind, tenants, read, seconds, whole=None):
            assert (kind, seconds, whole) == ("key", apart.TIMER_SECONDS, apart.TIMER_SECONDS)
            tenants = list(tenants)
            for t in tenants[:room]:
                read(t)
            return {t: (apart.DONE, None) if t in tenants[:room] else (apart.CUT, None) for t in tenants}
    made.apart = Narrow()
    made.key_look = lambda t, seen, moment: (begun.append(t), made.keys_looked.__setitem__(t, moment))
    names = ["%032x" % n for n in range(1, 4)]
    made.keys_said.update(dict.fromkeys(names, "key missing"))
    first = web.seconds(fx.at(0))
    for n in range(6):   # a tick each thirty seconds, and room for one look in each
        assert made.keys_look(web.written(first + 30 * n)) == 1
    assert begun == names * 2
    room = 3
    assert made.keys_look(web.written(first + 180)) == 2   # the one looked at within the minute is not due
    assert made.keys_look(web.written(first - 3600)) == 3 and made.keys_look(web.written(first - 3570)) == 0


def test_no_key_folder_no_look(url, clock):  # noqa: F811
    s, tenant, application, _c = console_of(url)
    try:
        made = application.console
        made.keys_said[tenant] = "key missing"
        assert made.keys_look(clock()) == 0
    finally:
        s.close()


def test_a_key_in_memory_whose_file_is_gone_is_shown_as_opening_the_token_and_no_page_says_otherwise(
        own):  # noqa: F811
    """AC-3 (finding 4 of P15.8b): the pages ask by the key the timer that sends would take - the one in memory."""
    s, tenant, start, path = own
    made, seats = start()
    os.rename(path, path + ".aside")
    before = s.installation_findings(open_only=False), s.installation_record()
    for role, c in seats.items():
        text = page(c, "/output")
        assert standing(text) is None and escaped(words.STARTED_OUTPUT_KEY.split("%s")[0]) not in text, role
    assert test_overview.steps(seats["administrator"].get("/overview").text)[1] == (
        "done", words.STARTED_OUTPUT[0], [])
    assert made.output_token(tenant, s.output(tenant)["token"]) == OWN_TOKEN   # and the timer's road opens it
    assert (s.installation_findings(open_only=False), s.installation_record()) == before and made.keys_said == {}
