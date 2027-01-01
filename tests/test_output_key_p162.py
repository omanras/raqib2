"""ADR-0029 Amendment AK (P16.2): AK-2, an output that holds no token says so - in the failure its pass keeps, in a
trial's answer and its line; AK-3, no output is set, or turned on, with no token - by its form as a browser sends
it, and by the store itself; AK-5, the console looks again, on the server's timer, at a key it holds as in trouble:
what a look says, once; what it does not write; whose key it reads; and how often. Made-up keys and tokens alone;
no test waits for a minute: each sets the one clock the console reads. AK-1 and AK-4 are held in
tests/test_administration_pages.py. Amendment AL (P16.2b): AL-1, a look takes no key out of the console's memory, and
no road says a key well that did not count what it does not open; AL-2, an output is turned off with no token; AL-3, a
look keeps no identifier. Amendment AM (P16.2c): AM-1, a look's late reads are a family of their own; AM-2, the notice
to an organisation's people where its key's file is in trouble and the console works with the key it holds; AM-3, what
is said of an earlier destination that held no token. On SQLite and on each database that RAQIB2_TEST_DATABASES
names."""

import logging
import os
import threading
import types

import pytest

import server_fixtures as fx
import test_overview
from raqib2.server import api, apart, store, web, words
from test_administration_pages import TOKEN as OWN_TOKEN
from test_administration_pages import held_token, own, page, standing  # noqa: F401 - own: a fixture
from test_console_forms import Browser, marks  # noqa: F401 - marks: a fixture
from test_output import TOKEN, Stand, filled, outputs, resolver
from test_output import console as console_of
from test_server_provider import act, code_now, give_code, turn_on
from test_server_web import add_account, client, clock, escaped, fast_digests, sign_in, url  # noqa: F401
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


@pytest.mark.parametrize("given", ({"enabled": False}, {"address": OTHER, "token": fx.SEALED_OTHER}),
                         ids=("turned-off", "another-address"))
@pytest.mark.parametrize("token, why", ((fx.SEALED_KEY, words.OUTPUT_KEY_UNOPENED), ("", words.OUTPUT_TOLD_UNHELD)),
                         ids=("held-not-opened", "none-held"))
def test_the_destination_before_a_change_is_said_to_have_held_no_token_only_where_it_held_none(
        url, tmp_path, token, why, given):  # noqa: F811
    """AM-3: by what was kept of it at the change - in the answer the page shows and in the alarm of a change not
    taken; and nothing is sent to it."""
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant, stand = a["tenant"], Stand()
        held_token(url, tenant, token)
        row = s.output_set(tenant, fx.output_settings(**dict({"token": None}, **given)), fx.at(52),
                           (a["who"], "the output changed"))
        assert row["told"]["token"] == token and row["token"] == given.get("token", token)
        sender = outputs(s, stand, {(tenant, fx.SEALED_OTHER): TOKEN})   # no key opens the one before
        assert sender.offer(tenant, fx.at(53)) is True
        row = s.output(tenant)
        assert row["told"] is None and row["told_answer"] == words.output_told_not(why)
        (finding,) = [f["detail"] for f in s.findings(tenant) if f["kind"] == store.OUTPUT_UNTOLD]
        other = {words.OUTPUT_KEY_UNOPENED, words.OUTPUT_TOLD_UNHELD} - {why}
        assert why in finding and not [w for w in other if w in finding + row["told_answer"]]
        assert {call["host"] for call in stand.calls} == ({"other.example"} if "address" in given else set())
    assert "held no token" in words.OUTPUT_TOLD_UNHELD and "key" not in words.OUTPUT_TOLD_UNHELD


# --- AK-3: no output is set, or turned on, with no token ---

def test_the_store_leaves_no_output_on_with_no_token_where_none_is_held_and_takes_it_turned_off(
        url, tmp_path):  # noqa: F811
    """AK-3, AL-2: refused where it would be left on, or its destination changed - and then nothing is changed; turned
    off, or kept off, with none it is taken, and what the form says is kept."""
    with store.open(url) as s:
        a = filled(s, tmp_path)
        tenant, who = a["tenant"], (a["who"], "the output set")
        held_token(url, tenant, "")

        def refused():
            before = (s.output(tenant), s.record(tenant), s.findings(tenant))
            for given in ({"enabled": True}, {"address": OTHER, "enabled": True}, {"address": OTHER, "enabled": False},
                          {"trust": store.TRUST_BEGIN + " made up", "enabled": False}):
                with pytest.raises(store.TokenNone):   # never "the one held": that one is SecretNeeded itself
                    s.output_set(tenant, fx.output_settings(**dict({"token": None, "index": "main"}, **given)),
                                 fx.at(52), who)
                assert (s.output(tenant), s.record(tenant), s.findings(tenant)) == before, given
            return before
        before = refused()
        assert before[0]["enabled"] == 1
        for n, index in enumerate(("main", "second")):   # turned off, then kept off: each as its form says
            row = s.output_set(tenant, fx.output_settings(token=None, index=index, enabled=False), fx.at(53 + n), who)
            assert (row["enabled"], row["token"], row["target_index"]) == (0, "", index)
            assert row["address"] == before[0]["address"] and len(s.record(tenant)) == len(before[1]) + n + 1
        refused()   # turned on from off: as it was
        row = s.output_set(tenant, fx.output_settings(token=fx.SEALED_KEY), fx.at(55), who)   # one given: taken
        assert row["enabled"] == 1 and row["token"] == fx.SEALED_KEY
        row = s.output_set(tenant, fx.output_settings(token=None, index="main"), fx.at(56), who)   # one held: kept
        assert (row["target_index"], row["token"]) == ("main", fx.SEALED_KEY)
        with pytest.raises(store.SecretNeeded) as said:
            s.output_set(tenant, fx.output_settings(OTHER, token=None, index="main"), fx.at(57), who)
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

        def refused(*forms):
            before = s.output(tenant), s.record(tenant)
            for typed in forms:
                got = sent(**typed)
                assert answer(got) == (["OUTPUT_TOKEN_NEEDED_NONE"], 400), typed
                assert "the one held" not in got.text and (s.output(tenant), s.record(tenant)) == before, typed
                assert '<details class="opens" id="act-set" open>' in got.text
        refused({"enabled": True}, {"address": OTHER}, {"address": OTHER, "enabled": True})
        assert answer(sent(index="main")) == (["OUTPUT_SET"], 200)   # AL-2: kept off with none, as the form says
        assert (s.output(tenant)["enabled"], s.output(tenant)["target_index"]) == (0, "main")
        fx.tamper(url, lambda st: st.update(st.OUTPUTS).where(st.OUTPUTS.c.tenant == tenant).values(enabled=1))
        refused({}, {"enabled": True}, {"address": OTHER}, {"address": OTHER, "enabled": False})
        assert answer(sent(enabled=False)) == (["OUTPUT_SET"], 200)   # AL-2: turned off, its token's field empty
        assert (s.output(tenant)["enabled"], s.output(tenant)["token"]) == (0, "")
        assert s.record(tenant)[-1]["what"] == words.record_output(["turned off"])
        assert answer(sent(token=TOKEN, enabled=True)) == (["OUTPUT_SET"], 200)   # one given
        assert s.output(tenant)["enabled"] == 1 and application.console.output_token(
            tenant, s.output(tenant)["token"]) == TOKEN
        assert answer(sent(index="second")) == (["OUTPUT_SET"], 200)   # one held, none given: as today
        assert answer(sent(address=OTHER)) == (["OUTPUT_SECRET_AGAIN"], 400)
        assert s.output(tenant)["address"] == "https://collector.example:8088"
    finally:
        s.close()
    assert "holds none" in words.OUTPUT_TOKEN_NEEDED_NONE and "Nothing was changed." in words.OUTPUT_TOKEN_NEEDED_NONE
    assert "An output is not turned on, or left on, with no token" in words.OUTPUT_TOKEN_NEEDED_NONE   # AL-2


@pytest.mark.parametrize("trouble", ("key missing", "key unreadable", "key another"))
def test_an_output_with_no_token_is_turned_off_by_its_form_while_the_organisation_s_key_is_in_trouble(
        own, url, clock, marks, trouble):  # noqa: F811
    """AL-2: the box unticked and the token's field empty, whatever state the key is in. A token typed is met by the
    key's page, as before: nothing is sealed without a key, and nothing is changed."""
    s, tenant, start, path = own
    held_token(url, tenant, "")
    in_trouble(path, trouble)
    made, seats = start()
    assert made.keys_said == {tenant: trouble} and s.output(tenant)["enabled"] == 1
    b, before = Browser(seats["administrator"], clock), (s.output(tenant), s.record(tenant))

    def sent(**typed):
        shown = b.open("/output")
        return b.send(shown, shown.form("set"), typed)
    for typed in ({"token": TOKEN}, {"token": TOKEN, "enabled": False}):
        got = sent(**typed)
        assert got.status_code == 503 and escaped(words.key_missing(trouble)) in got.text
        assert TOKEN not in got.text and (s.output(tenant), s.record(tenant)) == before, typed
    got = sent()   # left on, with none
    assert got.status_code == 400 and escaped(words.OUTPUT_TOKEN_NEEDED_NONE) in got.text
    assert (s.output(tenant), s.record(tenant)) == before
    got = sent(enabled=False)
    assert got.status_code == 200 and ">%s</p>" % escaped(words.OUTPUT_SET) in got.text
    assert (s.output(tenant)["enabled"], s.output(tenant)["token"]) == (0, "")
    assert s.record(tenant)[-1]["what"] == words.record_output(["turned off"])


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
        self.stand = made.outputs.transport = Stand()   # nothing is called: an output that is on sends to the stand,
        made.outputs.resolver, made.outputs.threaded = resolver, False   # in the tick itself (AL-5)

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


def in_trouble(path, trouble):
    """The organisation's key put aside, and where the trouble asks it, another file in its place."""
    os.rename(path, path + ".aside")
    if trouble == "key another":
        assert web.factor_key_make(path)
    if trouble == "key unreadable":
        assert web.factor_key_make(path)
        with open(path, "wb") as handle:
            handle.write(b"made up, and no key\n")


def put_back(path):
    """The organisation's own key where it was, whatever stood in its place."""
    if os.path.lexists(path):
        os.remove(path)
    os.rename(path + ".aside", path)


def factors(url_, s, tenant, n):
    """So many accounts, each with a second factor sealed by a key that is not this organisation's."""
    for name in ["alpha-other-%d" % i for i in range(n)]:
        add_account(s, tenant, name, "auditor")
        fx.tamper(url_, lambda st: st.update(st.ACCOUNTS).where(
            st.ACCOUNTS.c.tenant == tenant, st.ACCOUNTS.c.name == name).values(factor_key=fx.SEALED_KEY))


def mended(url_, tenant):
    """Those second factors taken away."""
    fx.tamper(url_, lambda st: st.update(st.ACCOUNTS).where(
        st.ACCOUNTS.c.tenant == tenant, st.ACCOUNTS.c.factor_key == fx.SEALED_KEY).values(factor_key=None))


def without_identifier(url_, tenant):
    fx.tamper(url_, lambda st: st.delete(st.CUSTOMER_KEYS).where(st.CUSTOMER_KEYS.c.tenant == tenant))


@pytest.fixture
def looks(sending, url):  # noqa: F811
    """sending, its output turned off: a look alone is seen."""
    off(url, sending[1])
    return sending


@pytest.fixture
def sending(own, clock, caplog, monkeypatch):  # noqa: F811
    """start(): a console started now over the organisation of own, its output on, and its Looks; and the browsers
    signed in to it."""
    s, tenant, start, path = own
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


@pytest.mark.parametrize("trouble", ("key missing", "key another", "key unreadable", "key unopened o1",
                                     "sealed no key o1"))
def test_a_key_still_in_trouble_in_the_same_way_is_looked_at_each_minute_and_nothing_is_written(
        looks, url, trouble):  # noqa: F811
    s, tenant, started, path = looks
    if trouble == "key unopened o1":
        held_token(url, tenant, fx.SEALED_KEY)
    else:
        in_trouble(path, trouble)
    if trouble == "sealed no key o1":
        without_identifier(url, tenant)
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


def test_a_key_that_comes_to_be_unreadable_is_said_so_once_by_a_look_and_well_when_it_reads_again(
        looks):  # noqa: F811
    """AL-5: the one kind no look was tried on."""
    s, tenant, started, path = looks
    os.rename(path, path + ".aside")
    look, seats = started()
    before = look.kept()
    os.rename(path + ".aside", path)
    in_trouble(path, "key unreadable")
    assert look.after(60) == [tenant]
    after = look.kept()
    assert after["said"] == {tenant: "key unreadable"} and look.lines(before) == []
    assert [(f["why"], f["ended"]) for f in after["findings"]] == [("key unreadable", None)]
    assert after["log"] == before["log"] + [(web.LOG.name, words.LOG_KEY_TROUBLE)]
    assert escaped(words.key_missing(store.WHY["key unreadable"])) in page(seats["auditor"], "/output")
    assert look.after(60) == [tenant] and look.kept() == after
    put_back(path)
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


# --- AL-1: a look only looks ---

@pytest.mark.parametrize("trouble", ("key missing", "key unreadable", "key another"))
def test_what_the_key_in_memory_opened_before_a_look_it_opens_after_it(sending, url, clock, trouble):  # noqa: F811
    """AL-1, AL-5: the start found a key that does not open one field, and holds it. Its file comes to trouble, and a
    look says so, on the clock the output's pass hangs on too. By the key in memory a person's code is still taken, at
    a sign-in and at a guarded act, single sign-on's secret still opens, and the output is still sent; and none of it
    ends the alarm. With the file back the alarm is that of what was counted; mended, the key is well."""
    s, tenant, started, path = sending
    _look, seats = started()
    key, _spare = turn_on(seats["administrator"], clock)
    factors(url, s, tenant, 1)
    look, seats = started()
    b = seats["administrator"]
    secret = look.made.seal_as([tenant, web.SSO_OWNER], "a-made-up-secret")
    assert look.made.keys_said == {tenant: "key unopened f1"}
    held, before = look.made.customer_keys[tenant], look.kept()

    def serves(calls, answer=200):
        """A sign-in with its code, an act with its code (answer: 409 where the trial asked before it waits still, and
        403 would be a code not taken), the secret, and what the output's pass has sent past so many calls."""
        c = client(b.app)
        assert sign_in(c, "Alpha organisation", "alpha-administrator").status_code == 303
        got = give_code(c, code_now(key))
        assert got.status_code == 303 and c.get("/overview").status_code == 200
        clock.t += web.STEP
        assert act(c, clock, "/output", key=key, act="trial").status_code == answer
        assert look.made.sso_secret(tenant, secret) == "a-made-up-secret"
        assert look.made.seal_as([tenant, web.SSO_OWNER], "x") and look.made.customer_keys == {tenant: held}
        row = s.output(tenant)
        assert row["enabled"] == 1 and row["failures"] == 0 and len(look.stand.calls) > calls
        assert {call["headers"]["Authorization"] for call in look.stand.calls} == {"Splunk " + OWN_TOKEN}
    look.after(0)
    serves(0)
    in_trouble(path, trouble)
    for _minute in range(2):
        calls = len(look.stand.calls)
        assert look.after(60) == [tenant] and look.made.keys_said == {tenant: trouble}   # the look, and it alone
        serves(calls)
        assert look.made.keys_said == {tenant: trouble} and look.lines(before) == []
    put_back(path)
    serves(0, answer=409)   # an opening between the two looks
    assert look.made.keys_said == {tenant: trouble}
    assert look.after(60) == [tenant] and look.made.keys_said == {tenant: "key unopened f1"}
    assert [(f["why"], f["ended"]) for f in s.installation_findings(open_only=False)] == [("key unopened f1", None)]
    mended(url, tenant)
    assert look.after(60) == [tenant] and look.lines(before) == [well()] and look.made.keys_said == {}
    assert look.made.customer_keys[tenant] is not held
    held = look.made.customer_keys[tenant]   # the key found well is the one held from here on
    serves(0)


def test_a_key_not_opening_what_is_held_moved_and_put_back_is_judged_again_and_its_alarm_stands(
        looks, url, clock):  # noqa: F811
    """AL-1, MUST 1 of the review, step by step: the start finds "key unopened f2" and holds the key; the file is moved
    aside; a look says it missing; the file is put back; a person's code is opened at a sign-in; the next look counts
    again. At no step does the finding end, or the record say the key well."""
    s, tenant, started, path = looks
    _look, seats = started()
    key, _spare = turn_on(seats["analyst"], clock)
    factors(url, s, tenant, 2)
    look, seats = started()
    before = look.kept()
    alarm = escaped(words.installation_findings(1))

    def stands(why):
        now_ = look.kept()
        assert now_["said"] == {tenant: why} and look.lines(before) == []
        assert [(f["why"], f["ended"]) for f in now_["findings"]] == [(why, None)]
        assert alarm in seats["administrator"].get("/overview").text
    stands("key unopened f2")
    os.rename(path, path + ".aside")
    assert look.after(60) == [tenant]
    stands("key missing")
    os.rename(path + ".aside", path)
    got = give_code(seats["analyst"], code_now(key))
    assert got.status_code == 303 and seats["analyst"].get("/overview").status_code == 200
    stands("key missing")
    assert look.after(60) == [tenant]
    stands("key unopened f2")
    for _minute in range(2):
        assert look.after(60) == [tenant]
        stands("key unopened f2")


@pytest.mark.parametrize("looked", (False, True), ids=("before-a-look", "after-a-look"))
def test_an_opening_that_reads_the_key_s_file_says_it_well_only_where_it_opens_what_is_held(
        looks, url, looked):  # noqa: F811
    """AL-1: no road says a key well that did not count. The start found no file, so this console holds no key; what is
    put back does not open one field. A look leaves the memory as it was, and an act reads the file: it opens what it
    opens, and the alarm stands, as what was counted. Where the count could not be read, nothing is said."""
    s, tenant, started, path = looks
    sealed = s.output(tenant)["token"]
    factors(url, s, tenant, 1)
    os.rename(path, path + ".aside")
    look, _seats = started()
    before = look.kept()
    assert before["said"] == {tenant: "key missing"} and look.made.customer_keys == {}
    os.rename(path + ".aside", path)
    if looked:
        assert look.after(60) == [tenant] and look.made.keys_said == {tenant: "key unopened f1"}
        assert look.made.customer_keys == {}   # trouble: nothing is taken out, and nothing put in
    real, said_ = look.made.sealed_kinds, look.kept()

    def unanswered(customer, sealer):
        raise store.NotServed("not served")
    look.made.sealed_kinds = unanswered
    assert look.made.output_token(tenant, sealed) == OWN_TOKEN and look.kept() == said_
    look.made.sealed_kinds, look.made.customer_keys = real, {}
    assert look.made.output_token(tenant, sealed) == OWN_TOKEN
    after = look.kept()
    assert after["said"] == {tenant: "key unopened f1"} and look.lines(before) == []
    assert [(f["why"], f["ended"]) for f in after["findings"]] == [("key unopened f1", None)]
    assert look.after(60) == [tenant] and look.kept() == after
    mended(url, tenant)
    assert look.after(60) == [tenant] and look.lines(before) == [well()] and look.kept()["said"] == {}


def test_a_key_in_memory_whose_file_is_gone_is_held_still_after_a_look(looks, url):  # noqa: F811
    """AL-1: what it opened before the look it opens after it, and it seals as it did, as in 0.33.0; the key a look
    finds well is the one held."""
    s, tenant, started, path = looks
    held_token(url, tenant, fx.SEALED_KEY)
    look, _seats = started()
    held = look.made.customer_keys[tenant]
    sealed = look.made.seal_as([tenant, web.output.OWNER], TOKEN)
    os.rename(path, path + ".aside")
    assert look.after(60) == [tenant] and look.kept()["said"] == {tenant: "key missing"}
    assert look.made.customer_keys[tenant] is held and look.made.output_token(tenant, sealed) == TOKEN
    held_token(url, tenant, look.made.seal_as([tenant, web.output.OWNER], TOKEN))
    os.rename(path + ".aside", path)
    assert look.after(60) == [tenant] and look.kept()["said"] == {}
    assert look.made.customer_keys[tenant] is not held
    assert look.made.output_token(tenant, s.output(tenant)["token"]) == TOKEN


# --- AM-2: the notice, where the key's file is in trouble and the console works with the key it holds ---

NOTHING_SET = "nothing of them can be set"
KEY_PAGES = ("/output", "/accounts", "/settings", "/second-factor")   # where the notice stands


@pytest.mark.parametrize("trouble", ("key missing", "key unreadable", "key another", "sealed no key f1,o1"))
def test_the_notice_says_the_console_works_with_the_key_it_holds_and_what_is_lost_if_the_file_is_not_back(
        looks, url, trouble):  # noqa: F811
    """AM-2, by the console's memory alone. A look says the file in trouble while a key is held: no page says that
    nothing can be set, and what the notice says instead is so. Where the memory holds none, 0.33.0's words."""
    s, tenant, started, path = looks
    factors(url, s, tenant, 1)
    look, seats = started()
    counted = "key unopened f1"
    cause = store.WHY["key missing" if trouble.startswith("sealed") else trouble]

    def shown(wanted, *others):
        """The one notice on each page that has it, by each role; no other of a key in trouble on any; nothing
        written, and no key's file read for it."""
        kept_ = look.kept(), s.record(tenant), dict(look.made.customer_keys)
        for role, c in seats.items():
            for where in PAGES:
                text = c.get(where).text
                assert text.count(escaped(wanted)) == (where in KEY_PAGES) if wanted else True, (role, where)
                assert not [w for w in others if escaped(w) in text], (role, where)
                assert (NOTHING_SET in text) is (where in KEY_PAGES and NOTHING_SET in (wanted or "")), (role, where)
        assert (look.kept(), s.record(tenant), dict(look.made.customer_keys)) == kept_
    shown(words.key_missing(words.finding_why(counted, store.WHY)))   # what the start counted: AM-2 changes no word
    in_trouble(path, trouble)
    if trouble.startswith("sealed"):
        without_identifier(url, tenant)
    assert look.after(60) == [tenant] and look.made.keys_said == {tenant: trouble}
    held, before = words.key_missing_held(cause), words.key_missing(words.finding_why(trouble, store.WHY))
    shown(held, before, words.key_missing(cause))
    assert test_overview.steps(seats["administrator"].get("/overview").text)[1][1] == words.STARTED_OUTPUT_OFF
    sealed = look.made.seal_as([tenant, web.output.OWNER], "a-token-set-meanwhile")   # it can be set, and is read
    assert look.made.output_token(tenant, sealed) == "a-token-set-meanwhile"
    token = s.output(tenant)["token"]
    held_token(url, tenant, "")   # on, and no token held: the page and the Overview's step say that one can be set
    fx.tamper(url, lambda st: st.update(st.OUTPUTS).where(st.OUTPUTS.c.tenant == tenant).values(enabled=1))
    shown(held, before)
    assert test_overview.steps(seats["administrator"].get("/overview").text)[1] == (
        "to-do", "%s %s" % (words.STARTED_OUTPUT_NO_TOKEN, words.STARTED_OUTPUT_TOKEN_DO), ["/output"])
    held_token(url, tenant, token), off(url, tenant)

    class Nothing:
        """A store none of whose reads is there."""
    real, seat = look.made.store, types.SimpleNamespace(tenant=tenant)
    look.made.store, look.made.keys = Nothing(), None
    assert look.made.key_missing(seat) == held
    look.made.store, look.made.keys = real, os.path.dirname(path)
    kept_ = dict(look.made.customer_keys)
    look.made.customer_keys.clear()   # a memory emptied: no key is held
    shown(before, held)
    look.made.customer_keys.update(kept_)
    put_back(path)
    mended(url, tenant)
    assert look.after(60) == [tenant] and look.made.keys_said == {}
    shown(None, held, before)
    os.rename(path, path + ".aside")   # and started again with no file: what was sealed meanwhile is not read
    look, seats = started()
    assert look.made.customer_keys == {} and look.made.output_token(tenant, sealed) is None
    shown(words.key_missing(words.finding_why(look.made.keys_said[tenant], store.WHY)), held)
    assert NOTHING_SET in before and NOTHING_SET not in held and "read as not set" not in held
    assert "still holds the key it read before, at its start or since, and works with it" in held
    assert "What is sealed until the key's file is back will not be read after this console's next start" in held


# --- AL-5: the look and the output's pass on the one clock ---

def test_with_the_output_on_a_look_says_the_key_well_and_the_pass_of_the_same_tick_sends(
        sending):  # noqa: F811
    """While the key is away the pass fails as it did, and ends no alarm; put back, the look of the tick says it well,
    by the timer, and then the pass opens the token and sends."""
    s, tenant, started, path = sending
    os.rename(path, path + ".aside")
    look, _seats = started()
    before = look.kept()
    s.record_add(tenant, "alpha-administrator", "a made-up line, so that something waits", look.at())
    look.after(60)
    row = s.output(tenant)
    assert (row["failure"], row["failures"]) == (words.OUTPUT_KEY_UNOPENED, 1) and look.stand.calls == []
    assert {k: v for k, v in look.kept().items()} == before
    os.rename(path + ".aside", path)
    look.at.t += 60
    assert look.read.count(tenant) == 2 and look.after(0) == [tenant]   # the look alone: the pass takes its key
    assert look.lines(before) == [well()] and look.made.keys_said == {}
    assert s.output(tenant)["failures"] == 0 and look.stand.calls
    assert look.stand.calls[0]["headers"]["Authorization"] == "Splunk " + OWN_TOKEN
    after = look.kept()
    assert look.after(60) == [] and look.kept() == after


@pytest.mark.parametrize("left", (0, 1), ids=("opens-all", "one-field-unopened"))
def test_the_output_s_pass_that_comes_before_the_look_counts_too(sending, url, left):  # noqa: F811
    """AL-1, AL-6: the tick before a look is due: the pass reads the file put back, and sends. It ends the alarm where
    the key opens what is held, by the words of an act, as before; where one field is not opened the alarm stands."""
    s, tenant, started, path = sending
    factors(url, s, tenant, left)
    os.rename(path, path + ".aside")
    look, _seats = started()
    before = look.kept()
    s.record_add(tenant, "alpha-administrator", "a made-up line, so that something waits", look.at())
    os.rename(path + ".aside", path)
    assert look.after(30) == [tenant] and look.stand.calls   # the pass alone: no look is due
    assert look.made.keys_said == ({tenant: "key unopened f1"} if left else {})
    assert look.lines(before) == ([] if left else [(words.SERVER_START, well()[1])])
    assert [f["ended"] is None for f in look.kept()["findings"]] == [bool(left)]
    after = look.kept()
    assert look.after(30) == ([tenant] if left else []) and look.kept() == after


# --- AL-3: a look keeps no identifier ---

def test_a_wrong_key_s_file_looked_at_is_not_kept_as_this_customer_s_and_the_right_one_is_not_another_s(
        looks, url):  # noqa: F811
    """Finding 6 of the review: sealed fields and no key; a wrong file is put there, and a look comes; then the right
    one. A start keeps its identifier, as before."""
    s, tenant, started, path = looks
    sealed = s.output(tenant)["token"]
    os.rename(path, path + ".aside")
    without_identifier(url, tenant)
    look, _seats = started()
    before = look.kept()
    assert before["said"] == {tenant: "sealed no key o1"}
    assert web.factor_key_make(path)
    for _minute in range(2):
        assert look.after(60) == [tenant] and look.made.keys_said == {tenant: "key unopened o1"}
        assert s.customer_key(tenant) is None and look.made.customer_keys == {}
    put_back(path)
    assert look.after(60) == [tenant] and look.made.keys_said == {} and look.lines(before) == [well()]
    assert [f["why"] for f in look.kept()["findings"]] == ["key unopened o1"] and s.customer_key(tenant) is None
    assert look.made.output_token(tenant, sealed) == OWN_TOKEN
    look, _seats = started()
    assert look.made.keys_said == {} and s.customer_key(tenant) == web.key_id_of(web.factor_key_read(path))


# --- whose, and how often ---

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


FAMILIES = {"look": ("key",), "timer": ("timer", "lapse", "recheck", "retry", "owed", "code"),
            "page": ("page", "report")}


@pytest.mark.parametrize("family", sorted(FAMILIES))
def test_eight_late_reads_of_one_family_keep_no_read_of_another_from_beginning(monkeypatch, family):
    """AM-1 (F-10, T-2): the looks at a key are a family of their own. With eight looks late a customer's pass is begun
    and a page's read is begun; with eight late of either, a look is begun; and of its own none more is."""
    clock_, gate, reads = fx.own_clock(monkeypatch), fx.Gate(), apart.Apart()
    kinds = FAMILIES[family]
    try:
        for n in range(8):
            one = "%032x" % n
            assert reads.each(kinds[n % len(kinds)], [one], lambda t: clock_.moved(11) or gate.wait(),
                              apart.TIMER_SECONDS) == {one: (apart.LATE, None)}
        assert len(reads.running_late()) == 8
        for other, those in FAMILIES.items():
            for kind in those:
                assert reads.each(kind, ["b" * 32], lambda t: "read", apart.TIMER_SECONDS) == {
                    "b" * 32: (apart.CROWDED, None) if other == family else (apart.DONE, "read")}, (family, kind)
    finally:
        gate.set()


def test_looks_that_hang_keep_no_customer_s_pass_from_beginning_and_are_logged(
        looks, monkeypatch, caplog):  # noqa: F811
    """AM-1, finding 1 of the review, on the server's timer: nine customers' keys held as in trouble, and each look
    hangs. Four run late in the first tick and four in the next, and the ninth is not begun; at every tick the
    customer is passed, and no finding says otherwise. Each tick's looks late, cut or not begun are one line of the
    log (AL-4). The looks let go, the ninth is looked at."""
    s, tenant, started, _path = looks
    look, _seats = started()
    made, names = look.made, ["%032x" % n for n in range(1, 10)]
    made.apart = look.timer.apart = apart.Apart()
    clock_, gate, looked, passed = fx.own_clock(monkeypatch), fx.Gate(), [], []
    one_at_a_time = threading.Lock()

    def hung(customer, seen, moment):   # the fourth of a tick, once it runs, moves the clock to their deadline
        with one_at_a_time:
            made.keys_looked[customer] = moment
            looked.append(customer)
            if not gate.is_set() and len(looked) % apart.AT_ONCE == 0:
                clock_.moved(apart.TIMER_SECONDS)
        gate.wait()
    real = look.timer.tenant_pass
    monkeypatch.setattr(made, "key_look", hung)
    monkeypatch.setattr(look.timer, "tenant_pass", lambda t, at, before: passed.append(t) or real(t, at, before))
    made.keys_said.update(dict.fromkeys(names, "key missing"))

    def tick(skipped, late):
        caplog.clear()
        del passed[:]
        look.after(30)
        assert passed == [tenant] and s.passed(tenant) == look.at()
        assert [f for f in s.installation_findings(open_only=False) if f["kind"] == store.PASS_KIND] == []
        assert [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING] == (
            [words.LOG_TIMER_SKIPPED % ("key", skipped)] if skipped else [])
        assert len(made.apart.running_late("key")) == late == len(made.apart.running_late())
        assert made.apart.each("page", [tenant], lambda t: "read", apart.PAGE_SECONDS) == {tenant: (apart.DONE, "read")}
    try:
        tick(9, 4)   # four late, five cut
        tick(5, 8)   # of the five due: four late, one cut
        assert sorted(looked) == names[:8]
        tick(5, 8)   # four run still, and the ninth is not begun
        assert sorted(looked) == names[:8]
    finally:
        gate.set()
    fx.until(lambda: not made.apart.running_late(), "the end of the late looks")
    tick(0, 0)
    assert names[8] in looked


def test_looks_late_cut_or_not_begun_are_counted_in_one_line_of_the_log_as_the_timer_s_other_steps(
        looks, caplog):  # noqa: F811
    """AL-4: the line of Timer.apart_run, naming no customer; a fault by its kind, as before; none where each ended."""
    _s, _tenant, started, _path = looks
    made = started()[0].made
    ends = {"%032x" % n: end for n, end in enumerate((
        (apart.LATE, None), (apart.CUT, None), (apart.CUT_BEGUN, None), (apart.RUNNING, None), (apart.CROWDED, None),
        (apart.DONE, None), (apart.FAULT, ValueError("made up"))), 1)}
    made.apart = type("Given", (), {"each": lambda self, kind, tenants, read, seconds, whole=None: {
        t: ends[t] for t in tenants}})()
    made.keys_said.update(dict.fromkeys(ends, "key missing"))
    caplog.clear()
    assert made.keys_look(fx.at(0)) == 4   # those begun
    assert sorted(r.getMessage() for r in caplog.records if r.name == web.LOG.name) == sorted([
        words.LOG_TIMER % "ValueError", words.LOG_TIMER_SKIPPED % ("key", 5)])
    ends.update(dict.fromkeys(ends, (apart.DONE, None)))
    caplog.clear()
    assert made.keys_look(fx.at(0)) == 7 and not caplog.records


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
