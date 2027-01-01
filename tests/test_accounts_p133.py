"""ADR-0024 Amendment F (P13.3): what the review of P13.2 left of the first run. One reading of "a first run is open": a
code withdrawn is not (F-1); "no account was made" is said only where an account was looked for and none stood (F-2);
another code is offered only where the store would make one (F-3); a code the console closed is a line of the customer's
own record too (F-6), and where that fell between a making and its own giving's end the giving writes its line (F-7);
more open codes than one pass reads are said (F-8); a directory that fails while a code is judged is answered in words
(F-9). In process under starlette's test client, on SQLite and on each database RAQIB2_TEST_DATABASES names. A store
that fails is a call that raises; no database truly lost is measured, no two acts truly at once, and no real browser."""

import logging
import os

import pytest

import server_fixtures as fx
from raqib2.server import api, report, store, web, words
from test_accounts_p122 import recorded
from test_accounts_p123 import failing, flat
from test_accounts_p124 import DONE, JOURNAL, lost_at, own_lines
from test_accounts_p132 import names_no_one, raising, state_of_code
from test_accounts_p112 import journal
from test_server_provider import provider_installation, typed
from test_server_web import FACTOR_KEY, client, clock, escaped, first_run, made, sign_in, url  # noqa: F401
from test_server_web import add_account, fast_digests, form_of  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = ["StoreError", "Conflict", "Busy", "NotServed"]


@pytest.fixture(autouse=True)
def refusals(monkeypatch):
    """Refusals on purpose from the test client's one source: its free tries raised."""
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 60)


def said_of_no_account(answer):
    return "no account was made" in flat(answer.text)


# --- F-1: one reading of "a first run is open" ------------------------------------------------------------------------

def test_a_first_run_whose_code_was_withdrawn_leads_no_sign_in_to_it_also_after_a_restart(url, clock, capsys,
                                                                                         monkeypatch, caplog):
    """F-1 (S-2), in the state the review names: the administrator made, its code's closing failing at every look, and
    the code then withdrawn on the master page, which was reached in that state."""
    assert __import__("raqib2.cli", fromlist=["cli"]).main(
        ["server", "init", "--db", url, "--organisation", "Alpha organisation", "--provider"]) == 0
    printed = capsys.readouterr().out.splitlines()
    s = store.open(url)
    try:
        application, tenant = web.app(s, factor_key=FACTOR_KEY), printed[-1].partition(".")[0]
        with monkeypatch.context() as m:
            m.setattr(s._directory, "code_take", failing), m.setattr(s._directory, "code_stood", failing)
            assert first_run(client(application), printed[-1]).status_code == 200
            assert first_run(client(application), printed[2], name="op-one").status_code == 200
            op = client(application)
            assert typed(op, "op-one@provider").headers["location"] == "/provider"
            assert state_of_code(s, tenant) == "open"
            assert op.get("/provider").headers["location"] == "/second-factor"   # the master page's own condition
            s.customer_code_withdraw(tenant, web.now(), ("op-one@provider", words.record_code_withdrawn("op-one")))
        assert state_of_code(s, tenant) == "withdrawn"
        assert not s.first_run_open() and not s.first_run_open(at=web.now())
        assert s._directory.codes_open(web.now(), first=True) == []
        for one in (application, web.app(s, factor_key=FACTOR_KEY)):   # the console that stood, and one started again
            assert client(one).get("/sign-in").status_code == 200
            assert typed(client(one), "op-one@provider").headers["location"] == "/provider"
            assert sign_in(client(one), "Alpha organisation", "alpha-admin").headers["location"] == "/overview"
            assert client(one).get("/").headers["location"] == "/overview"
        again = first_run(client(application), printed[-1], name="another")   # and it is taken by nobody again
        assert again.status_code == 403 and escaped(words.FIRST_RUN_REFUSED) in again.text
        assert [a["name"] for a in s.accounts(tenant)] == ["alpha-admin"]
    finally:
        s.close()


def test_the_two_reads_of_an_open_first_run_agree_in_every_state_of_its_code(url, clock):
    """F-1: open, ended, withdrawn, taken, closed: the read that leads a sign-in there and the one the console closes
    by are one reading, and the code itself is taken in the open state alone."""
    s, code, _application = made(url)
    tenant, secret = code.split(".")
    digest, f, d = store.digest_of(secret), store.FIRST_RUN, s._directory
    before, now, after = web.written(clock.t - 60), web.now(), web.written(clock.t + 60)
    try:
        for ends, used, withdrawn, is_open in ((None, None, None, True), (after, None, None, True),
                                               (before, None, None, False), (None, None, before, False),
                                               (None, before, None, False), (None, before, before, False)):
            with d._write() as c:
                c.execute(store.update(f).values(ends=ends, used=used, withdrawn=withdrawn))
            state = (ends, used, withdrawn)
            assert s.first_run_open(at=now) is is_open, state
            assert bool(d.codes_open(now, first=True)) is is_open, state
            assert s.first_run_open(digest, now, tenant=tenant) is is_open, state
    finally:
        s.close()


# --- F-2: "no account was made", only where one was looked for --------------------------------------------------------

@DONE
@pytest.mark.parametrize("how", ["StoreError", "Busy", "NotServed"])
def test_a_code_given_again_while_the_store_is_still_down_is_answered_as_not_known(url, clock, monkeypatch, caplog,
                                                                                  how, done):
    """F-2 (S-1): the road a person takes: the first giving's commit is not answered and the store is down at once after
    it; the code is given again while nobody can look. The page says that it is not known and that signing in shows it,
    and it does."""
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        own, c = fx.store_of(s, tenant), client(application)
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            m.setattr(own, "accounts", raising(how))
            with monkeypatch.context() as once:
                lost_at(once, own, "account_add", lambda: own, done)
                first = first_run(c, code)
            assert first.status_code == 500 and escaped(words.FIRST_RUN_NOT_KNOWN) in first.text
            m.setattr(store.Stores, "_store_of", raising(how))
            again = first_run(c, code)
        assert again.status_code == 403 and escaped(words.FIRST_RUN_NOT_LOOKED) in again.text
        assert not said_of_no_account(again) and escaped(words.FIRST_RUN_REFUSED) not in again.text
        lines = journal(caplog)
        assert lines.count(words.LOG_FIRST_RUN_FAILED % how) == 1 and names_no_one(lines, tenant), lines
        if done:   # signing in shows it
            signed = sign_in(client(application), "Alpha organisation", "alpha-admin")
            assert signed.headers["location"] == "/overview"
        else:   # it leads back to the page, and the code given again makes the account, as the words say
            assert client(application).get("/sign-in").headers["location"] == "/first-run"
            assert first_run(c, code).status_code == 200
        assert [a["name"] for a in s.accounts(tenant)] == ["alpha-admin"]
        assert recorded(s, tenant).count(words.RECORD_FIRST_RUN) == 1
    finally:
        s.close()


@pytest.mark.parametrize("look", ["fails", "finds none"])
@pytest.mark.parametrize("how", KINDS)
def test_a_making_that_failed_says_that_none_was_made_only_where_the_look_found_none(url, clock, monkeypatch, how,
                                                                                     look):
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        with monkeypatch.context() as m:
            m.setattr(fx.store_of(s, tenant), "account_add", raising(how))
            if look == "fails":
                m.setattr(fx.store_of(s, tenant), "accounts", failing)
            answered = first_run(client(application), code)
        assert answered.status_code == 403
        assert escaped(words.FIRST_RUN_NOT_LOOKED if look == "fails" else words.FIRST_RUN_STORE_FAILED) in answered.text
        assert said_of_no_account(answered) is (look == "finds none")
        assert first_run(client(application), code).status_code == 200
    finally:
        s.close()


@pytest.mark.parametrize("which", ["the first operator", "a new operator"])
def test_an_operator_s_code_is_looked_at_again_before_it_is_said_that_none_was_made(url, clock, monkeypatch, which):
    """F-2 on the page's other codes, whose making and closing are one write: the code open still is the look."""
    s, code, application = made(url)
    try:
        assert first_run(client(application), code).status_code == 200
        s.provider_add(store.digest_of("the provider's code"), web.now())
        given, method = "the provider's code", "provider_take"
        if which == "a new operator":
            assert first_run(client(application), given, name="op-one").status_code == 200
            s.operator_code_add(store.digest_of("another code"), web.now(), web.written(clock.t + 3600), "op-one")
            given, method = "another code", "operator_code_take"
        for down in (True, False):
            with monkeypatch.context() as m:
                def then_down(*_args, **_kwargs):
                    if down:
                        m.setattr(s, "provider", failing), m.setattr(s, "operator_code_open", failing)
                    raise store.Conflict("the database failed (a made-up fault)")
                m.setattr(s, method, then_down)
                answered = first_run(client(application), given, name="op-two")
            assert answered.status_code == 403
            assert escaped(words.FIRST_RUN_NOT_LOOKED if down else words.FIRST_RUN_STORE_FAILED) in answered.text
            assert said_of_no_account(answered) is not down
        assert first_run(client(application), given, name="op-two").status_code == 200
    finally:
        s.close()


def test_the_console_s_own_look_that_fails_says_that_it_is_not_known_once_for_each_kind(url, clock, monkeypatch,
                                                                                         caplog):
    """F-2 in the console's own closing: an open first run whose customer cannot be read stays open, as it did, and the
    journal says that whether an account stands is not known - and that signing in shows it."""
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        assert client(application).get("/sign-in").headers["location"] == "/first-run"
        caplog.set_level(logging.INFO, logger=JOURNAL)
        assert not any("not known whether" in line for line in journal(caplog))   # none holds one: known, and not said
        with monkeypatch.context() as m:
            m.setattr(s._directory, "code_take", failing)
            assert first_run(client(application), code).status_code == 200
        for how in ("StoreError", "Busy", "StoreError"):
            with monkeypatch.context() as m:
                m.setattr(fx.store_of(s, tenant), "accounts", raising(how))
                for _ in range(2):
                    assert client(application).get("/sign-in").headers["location"] == "/first-run"
        lines = [line for line in journal(caplog) if "not known whether" in line]
        assert lines == [words.LOG_CODE_NOT_LOOKED % "StoreError", words.LOG_CODE_NOT_LOOKED % "Busy"], lines
        assert names_no_one(lines, tenant) and "signing in then shows it" in flat(lines[0])
        assert client(application).get("/sign-in").status_code == 200 and state_of_code(s, tenant) == "closed"
    finally:
        s.close()


# --- F-7: a code the console closed between a making and its own giving's end ----------------------------------------

def between(monkeypatch, s, tenant, then):
    """then() done once, after the making is written and before that giving goes on."""
    own = fx.store_of(s, tenant)
    real, done = own.account_add, []

    def making(*args, **kwargs):
        got = real(*args, **kwargs)
        if not done:
            done.append(True)
            then()
        return got
    monkeypatch.setattr(own, "account_add", making)
    return done


@pytest.mark.parametrize("road", ["a page", "the timer"])
def test_a_giving_whose_code_the_console_closed_between_writes_its_own_line_too(url, clock, monkeypatch, caplog, road):
    """F-7 (Q-2): the record holds both, truly: closed because an account stood, and that account made by that code."""
    fx.own_clock(monkeypatch)   # the timer's deadlines never fall: no pass of these is late by the machine's load
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        length = len(own_lines(s))
        caplog.set_level(logging.INFO, logger=JOURNAL)
        look = (lambda: client(application).get("/sign-in")) if road == "a page" else (
            lambda: api.Timer(s, application.console).tick())
        with monkeypatch.context() as m:
            done = between(m, s, tenant, look)
            answered = first_run(client(application), code)
        assert done and answered.status_code == 200 and escaped(words.first_run_done("alpha-admin")) in answered.text
        lines = own_lines(s)[length:]
        assert lines == [words.record_code_stood("alpha-organisation"), words.record_code_gave("alpha-organisation")]
        assert not any("alpha-admin" in line for line in lines)   # a customer's account is not named there
        assert s.installation_record_check() == [] and s.record_check(tenant) == []
        assert recorded(s, tenant) == [words.RECORD_FIRST_RUN, words.RECORD_CODE_CLOSED]
        assert state_of_code(s, tenant) == "closed"   # how it was closed stays as it was written
        said = [line for line in journal(caplog) if "(ADR-0024 " in line]
        assert said == [words.LOG_CODES_CLOSED % 1], said
        assert first_run(client(application), code, name="another").status_code == 403
        assert own_lines(s)[length:] == lines and [a["name"] for a in s.accounts(tenant)] == ["alpha-admin"]
    finally:
        s.close()


def test_an_ordinary_giving_writes_no_such_line_and_one_that_cannot_be_written_is_said(url, clock, monkeypatch, caplog):
    """F-7's other sides: nothing new is written where the giving took its code itself; and the line owed by one closed
    between that cannot be written refuses nothing and is a line of the journal (rule 4)."""
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        length = len(own_lines(s))
        caplog.set_level(logging.INFO, logger=JOURNAL)
        with monkeypatch.context() as m:
            def closed_then_down():
                assert client(application).get("/sign-in").status_code == 200
                m.setattr(store.Directory, "_installation_entry", failing)
            between(m, s, tenant, closed_then_down)
            assert first_run(client(application), code).status_code == 200
        assert own_lines(s)[length:] == [words.record_code_stood("alpha-organisation")]
        lines = journal(caplog)
        assert lines.count(words.LOG_CODE_GAVE_UNSAID % "StoreError") == 1 and names_no_one(lines, tenant), lines
        assert not any(line.startswith("a first administrator was made, but its one-time code") for line in lines)
        beta = store.new_tenant_id()
        s.customer_add(beta, "Beta organisation", "beta", web.now(), store.digest_of("code-b"),
                       web.written(clock.t + 3600))
        length = len(own_lines(s))
        assert first_run(client(application), beta + ".code-b", name="beta-admin").status_code == 200
        assert own_lines(s)[length:] == [] and state_of_code(s, beta) == "taken"
        assert recorded(s, beta) == [words.RECORD_FIRST_RUN]
    finally:
        s.close()


# --- F-3: another code, offered only where the store would make one ---------------------------------------------------

def offered(page, suffix):
    """Whether the master page's row of that suffix offers to make another code."""
    (row,) = [r for r in page.text.split('<li class="customer">')[1:] if "<dd><code>%s</code></dd>" % suffix in r]
    return 'name="act" value="code"' in row


def test_the_master_page_offers_another_code_only_where_the_store_would_make_one(url, clock, capsys, monkeypatch):
    """F-3 (S-3): each state of a code, with an account standing and without: what the page offers is what the store
    does when it is asked."""
    fx.own_clock(monkeypatch)
    p = provider_installation(url, clock, capsys)
    s, op, ends = p["store"], p["op"], web.written(clock.t + 3600)
    entry = ("op-one@provider", words.record_code_withdrawn("op-one"))
    try:
        held = {}
        for suffix in ("closed", "withdrawn", "ended", "withdrawn-held", "ended-held"):
            held[suffix] = t = store.new_tenant_id()
            s.customer_add(t, suffix + " organisation", suffix, web.now(), store.digest_of("code-" + suffix),
                           web.written(clock.t + 1) if suffix.startswith("ended") else ends)
        for suffix in ("withdrawn", "withdrawn-held"):
            s.customer_code_withdraw(held[suffix], web.now(), entry)
        for suffix in ("closed", "withdrawn-held", "ended-held"):
            add_account(s, held[suffix], "by-the-machine", "administrator")
        clock.t += 5
        s.codes_stood(web.now())
        states = {suffix: state_of_code(s, t) for suffix, t in held.items()}
        assert states == {"closed": "closed", "withdrawn": "withdrawn", "withdrawn-held": "withdrawn",
                          "ended": "ended", "ended-held": "ended"}
        page = op.get("/provider")
        assert page.status_code == 200 and escaped(words.CODE_STATES["closed"]) in page.text
        got = {suffix: offered(page, suffix) for suffix in held}
        assert got == {"closed": False, "withdrawn": True, "withdrawn-held": False, "ended": True, "ended-held": False}
        assert not offered(page, "alpha-organisation")   # taken: as ever
        for suffix, t in held.items():
            try:
                s.customer_code_make(t, store.digest_of("another " + suffix), web.now(), ends, entry)
                would = True
            except store.StoreError:
                would = False
            assert would is got[suffix], suffix
    finally:
        s.close()


# --- F-6: a code the console closed, in the customer's own record too -------------------------------------------------

@pytest.mark.parametrize("road", ["a giving", "a page", "the timer"])
def test_a_code_the_console_closed_is_a_line_of_the_customer_s_own_record_too(url, clock, monkeypatch, road):
    """F-6 (q-2): at each of the console's three looks: written there at once, as a withdrawal is, and once."""
    fx.own_clock(monkeypatch)
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        s.account_add(tenant, "by-the-machine", "administrator", fx.KDF, fx.SALT, fx.SECRET, web.now(), ("op", "made"))
        if road == "a giving":
            assert first_run(client(application), code).status_code == 403
        elif road == "a page":
            assert client(application).get("/sign-in").status_code == 200
        else:
            api.Timer(s, application.console).tick()
        assert state_of_code(s, tenant) == "closed" and s.owed() == []
        kept = s.record(tenant)
        assert [(r["who"], r["what"]) for r in kept] == [("op", "made"), (words.THE_CONSOLE, words.RECORD_CODE_CLOSED)]
        api.Timer(s, application.console).tick()
        assert len(s.record(tenant)) == 2 and s.record_check(tenant) == []
        assert report.act_kind(words.RECORD_CODE_CLOSED) == report.act_kind(words.record_code_withdrawn("op"))
    finally:
        s.close()


def test_the_line_owed_is_of_the_closing_s_own_write_and_waits_for_the_customer_s_store(url, clock, monkeypatch):
    """F-6: no closing without its line: where the line owed cannot be written the code stays open; where the customer's
    store takes none now, the line waits in the directory and the timer's pass writes it, once."""
    fx.own_clock(monkeypatch)
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    try:
        s.account_add(tenant, "by-the-machine", "administrator", fx.KDF, fx.SALT, fx.SECRET, web.now(), ("op", "made"))
        length = len(own_lines(s))
        with monkeypatch.context() as m:
            m.setattr(store.Directory, "_owe", staticmethod(failing))
            assert client(application).get("/sign-in").status_code == 200   # led to no first run: an account stands
        assert state_of_code(s, tenant) == "open" and own_lines(s)[length:] == [] and s.owed() == []
        with monkeypatch.context() as m:
            m.setattr(fx.store_of(s, tenant), "record_add", failing)
            assert client(application).get("/sign-in").status_code == 200
        assert state_of_code(s, tenant) == "closed" and recorded(s, tenant) == ["made"]
        assert [(o["tenant"], o["who"], o["what"]) for o in s.owed()] == [
            (tenant, words.THE_CONSOLE, words.RECORD_CODE_CLOSED)]
        for _ in range(2):
            api.Timer(s, application.console).tick()
        assert recorded(s, tenant) == ["made", words.RECORD_CODE_CLOSED] and s.owed() == []
        assert own_lines(s)[length:] == [words.record_code_stood("alpha-organisation")]
    finally:
        s.close()


# --- F-8: more codes open than one pass reads ------------------------------------------------------------------------

def test_more_open_codes_than_a_pass_reads_are_said_in_the_journal_once_while_it_lasts(url, clock, monkeypatch, caplog):
    fx.own_clock(monkeypatch)
    s, code, application = made(url)
    ends, more = web.written(clock.t + 7 * 24 * 3600), []
    try:
        assert first_run(client(application), code).status_code == 200
        for n in range(3):
            more.append(store.new_tenant_id())
            s.customer_add(more[-1], "Customer %d" % n, "customer-%d" % n, web.now(), store.digest_of("code-%d" % n),
                           ends)
        timer = api.Timer(s, application.console)
        caplog.set_level(logging.INFO, logger="raqib2.server.api")

        def said():
            return [r.getMessage() for r in caplog.records if "beyond the ones one pass looks at" in r.getMessage()]
        timer.tick()
        assert said() == []   # a pass reads them all: nothing is said
        monkeypatch.setattr(store, "BATCH", 2)
        timer.tick(), timer.tick()
        assert said() == [words.LOG_CODES_BEYOND % 1], said()
        s.customer_code_withdraw(more[0], web.now(), ("op", "withdrawn"))
        timer.tick()
        assert len(said()) == 1   # it ended: nothing is said
        s.customer_code_make(more[0], store.digest_of("another"), web.now(), ends, ("op", "made"))
        timer.tick()
        assert said() == [words.LOG_CODES_BEYOND % 1] * 2 and names_no_one(said(), *more)   # and began again
    finally:
        s.close()


# --- F-9: a directory that fails while a code is judged --------------------------------------------------------------

@pytest.mark.parametrize("where", ["the code of a customer", "the first operator's", "a new operator's", "the count"])
@pytest.mark.parametrize("how", KINDS)
def test_a_directory_that_fails_while_a_code_is_judged_is_answered_in_words(url, clock, monkeypatch, caplog, where,
                                                                            how):
    """F-9 (E-2's rest): never the fault page, never a 503, and nothing said of whether the code is right - a right
    code and a wrong one are answered alike; a line of the journal by its kind."""
    s, code, application = made(url)
    tenant = code.partition(".")[0]
    method = {"the code of a customer": "first_run_open", "the first operator's": "provider",
              "a new operator's": "operator_code_open", "the count": "attempt"}[where]
    if where == "the count" and issubclass(getattr(store, how), store.Conflict):
        how = "StoreError"   # a count another write kept from being taken, or busy, is asked again in a second, as ever
    try:
        given = [code, "f" * 32 + ".no-such-code"] if method in ("first_run_open", "attempt") else ["no-such-code"]
        texts = []
        caplog.set_level(logging.INFO, logger=JOURNAL)
        for one in given:
            c = client(application)
            with monkeypatch.context() as m:
                m.setattr(s, method, raising(how))
                answered = first_run(c, one)
            assert answered.status_code == 500 and escaped(words.FIRST_RUN_NOT_JUDGED) in answered.text, one
            for never in (words.FIRST_RUN_REFUSED, words.FIRST_RUN_STORE_FAILED, words.ERRORS[500], words.ERRORS[503]):
                assert escaped(never) not in answered.text, never
            texts.append(answered.text.replace(form_of(answered), ""))
        assert len(set(texts)) == 1 and not said_of_no_account(answered)
        lines = journal(caplog)
        assert lines.count(words.LOG_FIRST_RUN_NOT_JUDGED % how) == len(given) and names_no_one(lines, tenant), lines
        assert s.accounts(tenant) == [] and first_run(client(application), code).status_code == 200
    finally:
        s.close()


def test_the_words_of_the_first_run_and_readme_are_true_of_amendment_f():
    """F-2, F-9 (W-1, W-2): the words that send a person to the sign-in, and README's own account of both roads."""
    for said in (words.FIRST_RUN_NOT_LOOKED, words.FIRST_RUN_NOT_JUDGED):
        assert "shows" in flat(said) and "signing in" in flat(said) and "no account was made" not in flat(said), said
    assert "not known" in flat(words.FIRST_RUN_NOT_LOOKED) and "open still" not in flat(words.FIRST_RUN_NOT_LOOKED)
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        readme = " ".join(handle.read().split())
    for said in ("Amendment F, P13.3", "only where an account was looked for and none stood",
                 "the return of a fresh sign-in, which is answered 503 as the store's failure",
                 "raqib2 server installation-record", "the customer's own record too"):
        assert said in readme, said
    assert "single sign-on's start (as a suffix not held, by the same read) and its return; and on" not in readme
