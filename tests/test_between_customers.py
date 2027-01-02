"""ADR-0029 Amendment AO (P16.3): an operator between two customers is told what was done. The store leaves the customer
an operator is inside before it writes the entry into another, and that order stays; here each refusal that can follow
the leaving is run - the store itself doing all it does but the one thing said to fail - and held against what the
records hold, what the session is bound to, the words, and the frame of the page that says them. Then the provider's
other acts that write before they can be refused: the removal of an operator, a customer's code made and withdrawn, a
customer added. Amendment AP (P16.3b): what the page cannot read - another session of the operator left, the entry's
line written - is said as what may be so, in every state, and never denied; a leaving kept is said as kept. On SQLite
and on each database that RAQIB2_TEST_DATABASES names."""

import html
import re

import pytest

from raqib2.server import store, web, words
from test_provider_pages import provided  # noqa: F401
from test_server_provider import code_now, give_code, typed
from test_server_web import PASSWORD, client, clock, escaped, fast_digests, form_of, url  # noqa: F401

ALPHA, BETA, GAMMA = "Alpha organisation", "Beta organisation", "Gamma organisation"
REASON = "typedByAPerson in the reason"
ANSWER = re.compile(r'<p class="notice (alarm|calm) answer" role="status">(.*?)</p>', re.S)
LEFT = words.session_left(ALPHA)
NOWHERE, MAY = words.SESSION_NOWHERE, words.ENTER_MAY_BE
# the clauses themselves, as AP-1 to AP-3 rule them: held here in letters, whatever raqib2/server/words.py holds
KEPT = ("is kept and is written there when its store can be written - for a customer that is detached, when it is "
        "attached - and it is lost with a customer that is destroyed first")
OTHERS_MAY = "every other session of this operator that was inside a customer may have been left there first"
LINE_MAY = "the record of the customer asked for may hold the line of this entry"
DENIES = re.compile(r"[Nn]othing( else)? (was|is) (changed|done|written)|(record|page)s? (says?|shows?) (so|whether)")


def conflict():
    return store.Conflict("busy (a test)")


def unsure():
    """A failure at a commit, as the store marks it: whether the write was taken is not known from it."""
    exc = store.Conflict("the commit was not answered (a test)")
    exc.unsure = True
    return exc


def then(real, act_=None, fails=None, only=None):
    """A method of the store that does what it does (real; None: nothing), then act_, and then fails."""
    def method(self, *given, **named):
        if only is not None and given[0] != only:
            return real(self, *given, **named)
        got = real(self, *given, **named) if real is not None else None
        if act_ is not None:
            act_()
        if fails is not None:
            raise fails()
        return got
    return method


def never(real, fails, only=None):
    """A method of the store that fails before it does anything (only: for that first value given, and else does it)."""
    def method(self, *given, **named):
        if only is not None and given[0] != only:
            return real(self, *given, **named)
        raise fails()
    return method


@pytest.fixture
def between(provided, clock):  # noqa: F811
    """The provider's page with three customers, and its operator's session inside none yet."""
    p = dict(provided, clock=clock)
    p["digest"] = store.digest_of(p["op"].cookies.get(web.SESSION_COOKIE).partition(".")[2])
    return p


def asks(p, act_, **sent):
    got = p["op"].post("/provider", data=dict(sent, act=act_, form=form_of(p["op"].get("/provider")), mine=PASSWORD,
                                              code=code_now(p["key"])))
    p["clock"].t += web.STEP
    return got


def enters(p, customer, role="administrator"):
    return asks(p, "enter", tenant=customer, role=role, reason=REASON)


def lines(p, name):
    """(how many entries, how many leavings) the customer's own record holds of the operator."""
    held = [r["what"] for r in p["store"].record(p[name])]
    return (sum(held.count(words.record_entered("op-one", role, REASON if role == "administrator" else ""))
                for role in web.ENTER_ROLES),
            sum(held.count(words.record_left("op-one", role)) for role in web.ENTER_ROLES))


def message(got):
    ((tone, said),) = ANSWER.findall(got.text)
    assert tone == "alarm"
    return html.unescape(said)


def framed(got, organisation=None, role=None):
    """AO-5: the page's frame is that of the customer the session is inside - its name, the line that says so, its
    places and the way out - or of none."""
    text = got.text
    inside = [] if organisation is None else [escaped(words.entered(organisation, role, "op-one"))]
    assert [s.strip() for s in re.findall(r'<div class="notice alarm entered" role="status">(.*?)\n', text)] == inside
    (org,) = re.findall(r'<span class="org">.*?<strong>([^<]*)</strong></span>', text)
    assert org == (organisation or words.PROVIDER_NAV)
    assert ('href="/overview"' in text) == ('name="act" value="leave"' in text) == (organisation is not None)
    (person,) = re.findall(r"<summary><strong>op-one@provider</strong>(.*?)</summary>", text)
    assert re.findall(r'class="role">([^<]*)<', person) == ([role] if role else [])


def holds_no_other(p):
    """Rule 11: no customer's record names another; X: the page says back nothing that was sent."""
    for name, own in (("alpha", ALPHA), ("beta", BETA), ("gamma", GAMMA)):
        said = " ".join(r["what"] for r in p["store"].record(p[name]))
        assert not [other for other in (ALPHA, BETA, GAMMA) if other != own and other in said], name


def moved_to(p, name, role="auditor"):
    """Another entry of the same session, bound at the very moment."""
    return lambda: p["store"]._directory.bind(p["digest"], "op-one", p[name], role, None) or pytest.fail("not bound")


# the faults: (the name, what is set: (owner, method, its stand-in)), each made for the installation p
def faults(p):
    s, d, beta = store.Stores, store.Directory, p["beta"]
    record, bind, unbind, leave = store.Store.record_add, d.bind, d.unbind, s.operator_leave
    begun, given = [], s._store_of

    def store_of(self, tenant):   # served as the page reads it, and no more once the entry has begun
        if begun and tenant == beta:
            raise store.NotServed("its store is not served (a test)")
        return given(self, tenant)

    def detach(name):
        return lambda: p["store"].detach(p[name], p["clock"]()) or pytest.fail("not detached")

    def detached_and_ended(self, digest, operator):
        detach("alpha")()
        assert p["store"].operator_leave(digest, p["clock"](), "op-one@provider", web.Console.left_words("op-one"),
                                         end=True)
        return False
    return {
        "Alpha is detached, and the line is not taken": [
            (d, "confirmed", then(d.confirmed, detach("alpha"))),
            (store.Store, "record_add", never(record, conflict, only=beta))],
        "Alpha is detached, and the session ended": [(d, "confirmed", detached_and_ended)],
        "detached before the leaving": [(d, "operator_entries", then(d.operator_entries, detach("beta")))],
        "the line is not taken": [(store.Store, "record_add", never(record, conflict, only=beta))],
        "no record takes a line": [(store.Store, "record_add", never(record, conflict))],
        "the binding is not taken": [(d, "bind", never(bind, conflict))],
        "its store is not served": [(s, "_store_of", store_of), (d, "confirmed", then(
            d.confirmed, lambda: begun.append(True)))],
        "detached after the leaving": [(s, "operator_leave", then(leave, lambda: p["store"].detach(beta, p["clock"]())))],
        "detached at the line": [(store.Store, "record_add", then(
            record, lambda: p["store"].detach(beta, p["clock"]()), only=beta))],
        "detached before": [(d, "confirmed", then(d.confirmed, lambda: p["store"].detach(beta, p["clock"]())))],
        "moved at the leaving": [(s, "operator_leave", then(leave, moved_to(p, "gamma")))],
        "moved at the line": [(store.Store, "record_add", then(record, moved_to(p, "gamma"), only=beta))],
        "entered there by another": [(s, "operator_leave", then(leave, moved_to(p, "beta")))],
        "entered where it was by another": [(s, "operator_leave", then(leave, moved_to(p, "alpha")))],
        "ended at the line": [(store.Store, "record_add", then(
            record, lambda: p["store"]._directory.operator_session_end(p["digest"]), only=beta))],
        "ended before": [(d, "confirmed", lambda self, digest, operator: bool(
            p["store"].operator_leave(digest, p["clock"](), "op-one@provider", web.Console.left_words("op-one"),
                                      end=True)) and False)],
        "the binding's commit, not taken": [(d, "bind", never(bind, unsure))],
        "the binding's commit, taken": [(d, "bind", then(bind, fails=unsure))],
        "the line's commit, taken": [(store.Store, "record_add", then(record, fails=unsure, only=beta))],
        "the leaving is not taken": [(d, "unbind", never(unbind, conflict))],
        "the leaving's commit, not taken": [(d, "unbind", never(unbind, unsure))],
        "the leaving's commit, taken": [(d, "unbind", then(unbind, fails=unsure))],
        "the owed line is not read": [(d, "owed_row", never(d.owed_row, conflict))]}


# from inside Alpha as its administrator, into Beta: the fault; the answer's status; its words; where the session is
# then; the entries and leavings Beta's record gained, and Alpha's; the lines still owed
STILL = words.session_inside(ALPHA, "administrator")
BETWEEN = [
    ("the line is not taken", 503, (words.ENTER_FAILED, LEFT, NOWHERE, MAY), None, (0, 0), (0, 1), 0),
    ("no record takes a line", 503, (words.ENTER_FAILED, LEFT, NOWHERE, MAY), None, (0, 0), (0, 0), 1),
    ("its store is not served", 503, (words.ENTER_FAILED, LEFT, NOWHERE, MAY), None, (0, 0), (0, 1), 0),
    ("the owed line is not read", 503, (words.ENTER_FAILED, LEFT, NOWHERE, MAY), None, (0, 0), (0, 0), 1),
    ("the binding is not taken", 503, (words.ENTER_FAILED, LEFT, NOWHERE, MAY), None, (1, 0), (0, 1), 0),
    ("detached after the leaving", 409, (words.ENTER_REMOVED, LEFT, NOWHERE, MAY), None, (1, 0), (0, 1), 0),
    ("detached at the line", 409, (words.ENTER_REMOVED, LEFT, NOWHERE, MAY), None, (1, 0), (0, 1), 0),
    ("moved at the leaving", 409, (words.ENTER_MOVED, LEFT, words.session_inside(GAMMA, "auditor"), MAY), "gamma",
     (0, 0), (0, 1), 0),
    ("moved at the line", 409, (words.ENTER_MOVED, LEFT, words.session_inside(GAMMA, "auditor"), MAY), "gamma", (1, 0),
     (0, 1), 0),
    ("entered there by another", 409, (words.ENTER_MOVED, LEFT, words.session_inside(BETA, "auditor"), MAY), "beta",
     (0, 0), (0, 1), 0),
    ("entered where it was by another", 409, (words.ENTER_MOVED, words.session_inside(ALPHA, "auditor"), MAY), "alpha",
     (0, 0), (0, 1), 0),
    ("the binding's commit, not taken", 503, (words.ENTER_NOT_KNOWN, LEFT, NOWHERE, MAY), None, (1, 0), (0, 1), 0),
    ("the binding's commit, taken", 503, (words.ENTER_NOT_KNOWN, LEFT, words.session_inside(
        BETA, "administrator"), MAY), "beta", (1, 0), (0, 1), 0),
    ("the line's commit, taken", 503, (words.ENTER_NOT_KNOWN, LEFT, NOWHERE, MAY), None, (1, 0), (0, 1), 0),
    ("the leaving's commit, taken", 503, (words.ENTER_NOT_KNOWN, LEFT, NOWHERE, MAY), None, (0, 0), (0, 0), 1),
    # the session is inside Alpha still, and nothing was written: the page cannot know the second
    ("detached before", 409, (words.ENTER_REMOVED, STILL, MAY), "alpha", (0, 0), (0, 0), 0),
    ("the leaving is not taken", 503, (words.ENTER_FAILED, STILL, MAY), "alpha", (0, 0), (0, 0), 0),
    ("the leaving's commit, not taken", 503, (words.ENTER_NOT_KNOWN, STILL, MAY), "alpha", (0, 0), (0, 0), 0)]


def refused_entry(p, monkeypatch, fault, role="administrator"):
    """The entry into Beta asked with that fault; the answer, and what each record gained by it. AP-1, AP-2: whatever
    the refusal and wherever the session stood, the page says what may be so, and denies nothing."""
    before = {name: lines(p, name) for name in ("alpha", "beta")}
    with monkeypatch.context() as other:
        for owner, method, stand_in in faults(p)[fault]:
            other.setattr(owner, method, stand_in)
        got = enters(p, p["beta"], role)
    said = message(got) if ANSWER.search(got.text) else html.unescape(
        re.search(r'<p class="code">409</p>\n<p>(.*?)</p>', got.text, re.S).group(1))   # the error page's own words
    assert said.endswith(" " + MAY) and OTHERS_MAY in said and LINE_MAY in said and not DENIES.search(said)
    return got, *(tuple(a - b for a, b in zip(lines(p, name), before[name])) for name in ("beta", "alpha"))


@pytest.mark.parametrize("fault,status,said,now,of_beta,of_alpha,owed", BETWEEN, ids=[b[0] for b in BETWEEN])
def test_an_entry_refused_from_inside_another_customer_says_what_was_left_and_where_the_session_is(
        between, monkeypatch, fault, status, said, now, of_beta, of_alpha, owed):
    p, s = between, between["store"]
    assert enters(p, p["alpha"]).status_code == 303
    got, beta, alpha = refused_entry(p, monkeypatch, fault)
    assert (got.status_code, beta, alpha) == (status, of_beta, of_alpha) and len(s.owed()) == owed
    session = s.operator_session(p["digest"])
    assert session["tenant"] == (p[now] if now else None)
    assert message(got) == " ".join(said) and "typedByAPerson" not in got.text
    framed(got, {"alpha": ALPHA, "beta": BETA, "gamma": GAMMA}.get(now), session["role"])
    holds_no_other(p)
    framed(p["op"].get("/provider"), {"alpha": ALPHA, "beta": BETA, "gamma": GAMMA}.get(now), session["role"])
    if owed:   # "or is kept and is written there when its store can be written"
        assert s.owed_write() == 1 and s.owed() == [] and lines(p, "alpha") == (1, 1)


# from inside none: nothing was left, and the page says of no leaving of this session that it was made
ALONE = [
    ("the line is not taken", 503, (words.ENTER_FAILED, NOWHERE, MAY), None, (0, 0)),
    ("its store is not served", 503, (words.ENTER_FAILED, NOWHERE, MAY), None, (0, 0)),
    ("the binding is not taken", 503, (words.ENTER_FAILED, NOWHERE, MAY), None, (1, 0)),
    ("detached before", 409, (words.ENTER_REMOVED, NOWHERE, MAY), None, (0, 0)),
    ("detached at the line", 409, (words.ENTER_REMOVED, NOWHERE, MAY), None, (1, 0)),
    ("moved at the line", 409, (words.ENTER_MOVED, words.session_inside(GAMMA, "auditor"), MAY), "gamma", (1, 0)),
    ("the line's commit, taken", 503, (words.ENTER_NOT_KNOWN, NOWHERE, MAY), None, (1, 0)),
    ("the binding's commit, not taken", 503, (words.ENTER_NOT_KNOWN, NOWHERE, MAY), None, (1, 0)),
    ("the binding's commit, taken", 503, (words.ENTER_NOT_KNOWN, words.session_inside(BETA, "administrator"), MAY),
     "beta", (1, 0))]


@pytest.mark.parametrize("fault,status,said,now,of_beta", ALONE, ids=[a[0] for a in ALONE])
def test_an_entry_refused_from_inside_no_customer_denies_no_line_and_speaks_of_no_leaving_of_its_own(
        between, monkeypatch, fault, status, said, now, of_beta):
    p = between
    got, beta, alpha = refused_entry(p, monkeypatch, fault)
    assert (got.status_code, beta, alpha) == (status, of_beta, (0, 0)) and p["store"].owed() == []
    session = p["store"].operator_session(p["digest"])
    assert session["tenant"] == (p[now] if now else None) and message(got) == " ".join(said)
    framed(got, {"beta": BETA, "gamma": GAMMA}.get(now), session["role"])


# --- AP-1: another session of the same operator, inside a customer, where the entry of this one is refused ---

@pytest.fixture
def browsers(between):
    """The operator signed in by a second browser too, and inside Alpha there; the first one's session inside none."""
    p = between
    second = client(p["app"])
    assert typed(second, "op-one@provider").headers["location"] == "/sign-in/code"
    assert give_code(second, code_now(p["key"])).status_code == 303
    p["clock"].t += web.STEP
    p["second"] = store.digest_of(second.cookies.get(web.SESSION_COOKIE).partition(".")[2])
    assert p["second"] != p["digest"] and enters(dict(p, op=second), p["alpha"], "auditor").status_code == 303
    assert p["store"].operator_session(p["second"])["tenant"] == p["alpha"]
    assert p["store"].operator_session(p["digest"])["tenant"] is None and lines(p, "alpha") == (1, 0)
    return p


# the fault; the refusal; where this session is read to be; whether the other one was left; Alpha's leavings gained;
# Beta's entries gained; the lines still kept
OTHERS = [
    ("the line is not taken", words.ENTER_FAILED, None, True, 1, 0, 0),
    ("no record takes a line", words.ENTER_FAILED, None, True, 0, 0, 1),
    ("the binding is not taken", words.ENTER_FAILED, None, True, 1, 1, 0),
    ("detached after the leaving", words.ENTER_REMOVED, None, True, 1, 1, 0),
    ("detached at the line", words.ENTER_REMOVED, None, True, 1, 1, 0),
    ("moved at the line", words.ENTER_MOVED, "gamma", True, 1, 1, 0),
    ("the binding's commit, not taken", words.ENTER_NOT_KNOWN, None, True, 1, 1, 0),
    ("the binding's commit, taken", words.ENTER_NOT_KNOWN, "beta", True, 1, 1, 0),
    ("the leaving's commit, taken", words.ENTER_NOT_KNOWN, None, True, 0, 0, 1),
    ("Alpha is detached, and the line is not taken", words.ENTER_FAILED, None, True, 0, 0, 1),
    ("detached before", words.ENTER_REMOVED, None, False, 0, 0, 0),   # "may have been left": it was not
    ("the leaving is not taken", words.ENTER_FAILED, None, False, 0, 0, 0)]


@pytest.mark.parametrize("fault,refusal,now,left,of_alpha,of_beta,kept", OTHERS, ids=[o[0] for o in OTHERS])
def test_an_entry_refused_says_that_another_session_of_the_operator_may_have_been_left_and_never_that_none_was(
        browsers, monkeypatch, fault, refusal, now, left, of_alpha, of_beta, kept):
    p, s = browsers, browsers["store"]
    got, beta, alpha = refused_entry(p, monkeypatch, fault)   # holds that nothing is denied
    assert (beta, alpha, len(s.owed())) == ((of_beta, 0), (0, of_alpha), kept)
    assert s.operator_session(p["second"])["tenant"] == (None if left else p["alpha"])
    session = s.operator_session(p["digest"])
    assert session["tenant"] == (p[now] if now else None)
    organisation = {"beta": BETA, "gamma": GAMMA}.get(now)
    assert message(got) == " ".join((refusal, words.session_inside(organisation, session["role"]) if now else NOWHERE,
                                     MAY))
    framed(got, organisation, session["role"])
    holds_no_other(p)


@pytest.mark.parametrize("fault", ["ended at the line", "ended before"])
def test_a_session_that_ended_is_told_of_the_operator_s_other_one_and_of_the_line_as_what_may_be(
        browsers, monkeypatch, fault):
    p = browsers
    got, beta, alpha = refused_entry(p, monkeypatch, fault)
    made_ = fault == "ended at the line"   # before it the store is asked nothing more: the other one is where it was
    assert got.status_code == 409 and (beta, alpha) == (((1, 0), (0, 1)) if made_ else ((0, 0), (0, 0)))
    assert p["store"].operator_session(p["second"])["tenant"] == (None if made_ else p["alpha"])
    assert escaped(" ".join((words.ENTER_MOVED, words.SESSION_ENDED, MAY))) in got.text and ALPHA not in got.text


# --- AP-3: a leaving that is kept, and when it is written ---

def kept_until_attached(p, name, held):
    """held() lines are in that detached customer's record of the one kept for it: none while it is detached, however
    often the timer passes; and it is written when the customer is attached."""
    s = p["store"]
    before = held()
    assert s.customer(p[name])["state"] == store.DETACHED and len(s.owed()) == 1
    assert s.owed_write() == 0 and s.owed_write() == 0 and len(s.owed()) == 1 and held() == before
    assert s.attach(p[name]) and s.owed_write() == 1 and s.owed() == [] and held() == before + 1


def test_a_detached_customer_s_leaving_is_kept_and_said_as_kept_and_is_lost_where_it_is_destroyed_first(
        between, monkeypatch):
    p, s = between, between["store"]
    fault = "Alpha is detached, and the line is not taken"
    assert enters(p, p["alpha"]).status_code == 303
    got, beta, alpha = refused_entry(p, monkeypatch, fault)
    assert got.status_code == 503 and (beta, alpha) == ((0, 0), (0, 0))
    assert message(got) == " ".join((words.ENTER_FAILED, LEFT, NOWHERE, MAY)) and KEPT in message(got)
    framed(got)
    kept_until_attached(p, "alpha", lambda: lines(p, "alpha")[1])
    assert enters(p, p["alpha"]).status_code == 303
    assert message(refused_entry(p, monkeypatch, fault)[0]) == " ".join((words.ENTER_FAILED, LEFT, NOWHERE, MAY))
    assert len(s.owed()) == 1 and s.destroyed(p["alpha"], p["clock"]()) and s.owed() == []   # "lost"


def test_another_role_in_a_customer_detached_at_that_moment_is_refused_and_its_leaving_kept(between, monkeypatch):
    """The review's nearest state: the row is written first at the machine, and each leaving follows it."""
    p, s = between, between["store"]
    assert enters(p, p["beta"], "auditor").status_code == 303
    got, beta, _alpha = refused_entry(p, monkeypatch, "detached before the leaving")
    assert got.status_code == 409 and beta == (1, 0)   # the entry's line, and not yet the leaving's
    assert message(got) == " ".join((words.ENTER_REMOVED, words.session_left(BETA), NOWHERE, MAY))
    assert KEPT in message(got)
    assert s.operator_session(p["digest"])["tenant"] is None
    framed(got)
    kept_until_attached(p, "beta", lambda: lines(p, "beta")[1])


def test_a_session_that_ended_inside_a_detached_customer_is_told_of_a_leaving_kept(between, monkeypatch):
    p = between
    assert enters(p, p["alpha"]).status_code == 303
    got, beta, alpha = refused_entry(p, monkeypatch, "Alpha is detached, and the session ended")
    assert got.status_code == 409 and (beta, alpha) == ((0, 0), (0, 0))
    assert escaped(" ".join((words.ENTER_MOVED, words.SESSION_ENDED, MAY))) in got.text and ALPHA not in got.text
    assert KEPT in html.unescape(got.text)
    kept_until_attached(p, "alpha", lambda: lines(p, "alpha")[1])


def test_each_sentence_of_a_line_kept_says_when_it_is_written_and_none_that_the_timer_writes_it():
    for said in (words.session_left(ALPHA), words.SESSION_ENDED, words.OPERATOR_LEFT, words.CODE_VOIDED):
        assert KEPT in said and "timer" not in said and "owed" not in said, said
    for said in (words.ENTER_MOVED, words.ENTER_REMOVED, words.ENTER_FAILED, words.ENTER_NOT_KNOWN, MAY):
        assert not DENIES.search(said) and "timer" not in said, said
    assert OTHERS_MAY in MAY and LINE_MAY in MAY


@pytest.mark.parametrize("fault", ["ended at the line", "ended before"])
@pytest.mark.parametrize("inside", [True, False])
def test_an_entry_of_a_session_that_ended_is_answered_with_no_page_of_the_provider_s_and_no_customer_s_name(
        between, monkeypatch, fault, inside):
    p = between
    if inside:
        assert enters(p, p["alpha"]).status_code == 303
    got, beta, alpha = refused_entry(p, monkeypatch, fault)
    assert p["store"].operator_session(p["digest"]) is None and got.status_code == 409
    assert beta == (1 if fault == "ended at the line" else 0, 0) and alpha == (0, 1 if inside else 0)
    assert escaped(" ".join((words.ENTER_MOVED, words.SESSION_ENDED, MAY))) in got.text
    assert not [name for name in (ALPHA, BETA, GAMMA, "typedByAPerson", "<form", "op-one") if name in got.text]
    assert p["op"].get("/provider").headers["location"] == "/sign-in"


@pytest.mark.parametrize("fault,refusal", [("the line is not taken", words.ENTER_FAILED),
                                           ("the binding's commit, not taken", words.ENTER_NOT_KNOWN)],
                         ids=["refused", "not known"])
@pytest.mark.parametrize("inside", [True, False])
def test_where_the_session_cannot_be_read_after_a_refusal_that_is_said_and_no_customer_s_frame_is_shown(
        between, monkeypatch, inside, fault, refusal):
    p, read = between, store.Directory.operator_session
    if inside:
        assert enters(p, p["alpha"]).status_code == 303
    asked = []

    def operator_session(self, digest):   # read as the request is bound, and not when it is asked again
        asked.append(digest)
        if len(asked) == 3:   # the page the form is from, the act's own, and the one after the refusal
            raise conflict()
        return read(self, digest)
    monkeypatch.setattr(store.Directory, "operator_session", operator_session)
    got, *_gained = refused_entry(p, monkeypatch, fault)
    assert got.status_code == 503 and len(asked) == 3
    assert message(got) == " ".join((refusal, words.SESSION_UNREAD_LEFT if inside else words.SESSION_UNREAD, MAY))
    framed(got)


def test_a_customer_destroyed_since_is_not_named_and_no_record_of_it_is_spoken_of(between, monkeypatch):
    """Its row keeps its day alone: played here, for a destroy waits for the console's own word."""
    p, whole = between, store.Stores.customer
    assert enters(p, p["alpha"]).status_code == 303

    def customer(self, tenant):
        row = whole(self, tenant)
        return dict(row, name="", suffix="-" + tenant, state=store.DESTROYED) if (
            tenant == p["alpha"] and self.operator_session(p["digest"])["tenant"] is None) else row
    monkeypatch.setattr(store.Stores, "customer", customer)
    got, *_gained = refused_entry(p, monkeypatch, "the line is not taken")
    assert message(got) == " ".join((words.ENTER_FAILED, words.SESSION_LEFT_DESTROYED, NOWHERE, MAY))


# from inside Beta as its auditor, into Beta as its administrator: the fault; the refusal; whether the page says that
# the session was left; its role in Beta then; Beta's entries and leavings gained
SAME = [
    ("the binding is not taken", words.ENTER_FAILED, True, None, (1, 1)),
    ("detached before", words.ENTER_REMOVED, False, "auditor", (0, 0)),
    ("the binding's commit, not taken", words.ENTER_NOT_KNOWN, True, None, (1, 1)),
    ("the binding's commit, taken", words.ENTER_NOT_KNOWN, False, "administrator", (1, 1))]


@pytest.mark.parametrize("fault,refusal,left,role,of_beta", SAME, ids=[a[0] for a in SAME])
def test_the_same_customer_by_another_role_refused_is_left_too(
        between, monkeypatch, fault, refusal, left, role, of_beta):
    p, s = between, between["store"]
    assert enters(p, p["beta"], "auditor").status_code == 303
    got, beta, _alpha = refused_entry(p, monkeypatch, fault)
    assert message(got) == " ".join((refusal,) + ((words.session_left(BETA),) if left else ()) + (
        words.session_inside(BETA, role) if role else NOWHERE, MAY))
    session = s.operator_session(p["digest"])
    assert session["tenant"] == (p["beta"] if role else None) and session["role"] == role and beta == of_beta
    framed(got, BETA if role else None, role)


def test_a_refusal_reads_the_directory_alone_and_an_entry_made_reads_nothing_more(between, monkeypatch):
    """AO-6: one read of the session, on a refusal's road alone, and of no customer's store."""
    p, whole = between, web.Console.entry_refused
    assert enters(p, p["alpha"]).status_code == 303
    running, stores, sessions = [], [], []
    given, read = store.Stores._store_of, store.Directory.operator_session

    def entry_refused(self, *given_):
        running.append(True)
        try:
            return whole(self, *given_)
        finally:
            running.append(False)
    monkeypatch.setattr(web.Console, "entry_refused", entry_refused)
    monkeypatch.setattr(store.Stores, "_store_of", lambda self, tenant: (
        stores.append(tenant) if running[-1:] == [True] else None) or given(self, tenant))
    monkeypatch.setattr(store.Directory, "operator_session", lambda self, digest: (
        sessions.append(digest) if running[-1:] == [True] else None) or read(self, digest))
    assert enters(p, p["beta"]).status_code == 303 and running == []
    with monkeypatch.context() as other:
        other.setattr(store.Directory, "bind", never(None, conflict))
        assert enters(p, p["gamma"]).status_code == 503
    assert running == [True, False] and stores == [] and sessions == [p["digest"]]


# --- AO-4: an operator removed ---

@pytest.fixture
def two(between):
    """A second operator, whose own session is inside Beta."""
    p, s = between, between["store"]
    key = s.operator("op-one")
    s.operator_add("op-two", key["kdf"], key["salt"], key["digest"], p["clock"](), "op-one")
    p["theirs"] = "b2" * 32
    s.operator_session_add(p["theirs"], "op-two", "a-form-value-of-the-test", *[p["clock"]()] * 3)
    p["whats"] = web.Console.left_words("op-two")
    assert s.operator_enter_one(p["theirs"], "op-two", p["beta"], "auditor", None, p["clock"](), "op-two@provider",
                                "entered", p["whats"])
    return p


def removal_faults(p):
    s, d = store.Stores, store.Directory
    leave, remove, unbind = s.operator_leave, d.operator_remove, d.unbind
    bind = d.bind

    def again(name):
        return then(leave, lambda: bind(p["store"]._directory, p["theirs"], "op-two", p[name], "auditor", None))
    return {
        "it is the last now": [(s, "operator_leave", then(leave, lambda: remove(
            p["store"]._directory, "op-one", "op-two")))],
        "it entered another": [(s, "operator_leave", again("gamma"))],
        "it entered the same again": [(s, "operator_leave", again("beta"))],
        "the removal is not taken": [(d, "operator_remove", never(remove, conflict))],
        "the removal's commit, not taken": [(d, "operator_remove", never(remove, unsure))],
        "the removal's commit, taken": [(d, "operator_remove", then(remove, fails=unsure))],
        "the owed line is not read": [(d, "owed_row", never(d.owed_row, conflict))],
        "the leaving's commit, taken": [(d, "unbind", then(unbind, fails=unsure))],
        "the leaving is not taken": [(d, "unbind", never(unbind, conflict))],
        "the leaving's commit, not taken": [(d, "unbind", never(unbind, unsure))]}


KNOWN, NOT_KNOWN = words.OPERATOR_STAYS, words.OPERATOR_REMOVAL_NOT_KNOWN
# the fault; the words; whether the operator stands; where its session is; whether Beta's record holds its leaving
REMOVALS = [
    ("it is the last now", (KNOWN, words.OPERATOR_LEFT), True, None, True),
    ("it entered another", (KNOWN, words.OPERATOR_LEFT), True, "gamma", True),
    ("it entered the same again", (KNOWN, words.OPERATOR_LEFT), True, "beta", True),
    ("the removal is not taken", (KNOWN, words.OPERATOR_LEFT), True, None, True),
    ("the removal's commit, not taken", (NOT_KNOWN, words.OPERATOR_LEFT), True, None, True),
    ("the removal's commit, taken", (NOT_KNOWN, words.OPERATOR_LEFT), False, None, True),
    ("the owed line is not read", (KNOWN, words.OPERATOR_LEFT), True, None, False),
    ("the leaving's commit, taken", (NOT_KNOWN, words.OPERATOR_LEFT), True, None, False),
    ("the leaving is not taken", (KNOWN, words.OPERATOR_LEFT_NONE), True, "beta", False),
    ("the leaving's commit, not taken", (NOT_KNOWN,), True, "beta", False)]


@pytest.mark.parametrize("fault,said,stands,now,written", REMOVALS, ids=[r[0] for r in REMOVALS])
def test_an_operator_s_removal_refused_says_that_it_left_a_customer_first_and_names_none(
        two, monkeypatch, fault, said, stands, now, written):
    p, s = two, two["store"]
    with monkeypatch.context() as other:
        for owner, method, stand_in in removal_faults(p)[fault]:
            other.setattr(owner, method, stand_in)
        got = asks(p, "remove", name="op-two")
    assert got.status_code == 400 and message(got) == " ".join(said)
    assert (s.operator("op-two") is not None) == stands
    assert ('<td data-label="%s">op-two</td>' % words.ACCOUNT_NAME in got.text) == stands   # the page says it
    session = s.operator_session(p["theirs"])
    assert (session["tenant"] if session else None) == (p[now] if now else None)
    assert ([r["what"] for r in s.record(p["beta"])].count(p["whats"]["auditor"]) == 1) == written
    assert len(s.owed()) == (0 if written or now == "beta" else 1)
    assert not [name for name in (ALPHA, BETA, GAMMA) if name in message(got)]   # rule 11
    assert words.record_operator_removed("op-two") not in [r["what"] for r in s.installation_record()]


def test_an_operator_s_removal_refused_after_it_left_a_detached_customer_says_that_the_leaving_is_kept(
        two, monkeypatch):
    p, s = two, two["store"]
    leaves = lambda: [r["what"] for r in s.record(p["beta"])].count(p["whats"]["auditor"])   # noqa: E731
    with monkeypatch.context() as other:
        other.setattr(store.Directory, "operator_entries", then(
            store.Directory.operator_entries, lambda: s.detach(p["beta"], p["clock"]())))
        other.setattr(store.Directory, "operator_remove", never(None, conflict))
        got = asks(p, "remove", name="op-two")
    assert got.status_code == 400 and message(got) == "%s %s" % (KNOWN, words.OPERATOR_LEFT) and leaves() == 0
    assert KEPT in message(got)
    assert s.operator_session(p["theirs"])["tenant"] is None
    kept_until_attached(p, "beta", leaves)


def test_where_an_operator_s_entries_cannot_be_read_again_it_is_said_and_one_inside_none_has_the_words_it_had(
        two, monkeypatch):
    p, s, read = two, two["store"], store.Directory.operator_entries
    asked = []

    def operator_entries(self, operator):
        asked.append(operator)
        if len(asked) == 2:
            raise conflict()
        return read(self, operator)
    with monkeypatch.context() as other:
        other.setattr(store.Directory, "operator_entries", operator_entries)
        other.setattr(store.Directory, "owed_row", never(None, conflict))
        got = asks(p, "remove", name="op-two")
    assert message(got) == "%s %s" % (KNOWN, words.OPERATOR_LEFT_UNREAD) and asked == ["op-two"] * 2
    assert s.operator_session(p["theirs"])["tenant"] is None
    for name in ("op-one", "nobody of that name"):
        assert message(asks(p, "remove", name=name)) == words.OPERATOR_NOT_REMOVED
    with monkeypatch.context() as other:
        other.setattr(store.Directory, "operator_remove", never(None, conflict))
        assert message(asks(p, "remove", name="op-two")) == words.OPERATOR_NOT_REMOVED   # inside none: nothing left
        other.setattr(store.Directory, "operator_remove", never(None, unsure))
        assert message(asks(p, "remove", name="op-two")) == NOT_KNOWN


# --- AO-4: a customer's code made and withdrawn, and a customer added ---

def made_lines(p, name):
    return [r["what"] for r in p["store"].record(p[name])].count(words.record_code_made("op-one"))


@pytest.mark.parametrize("name,fault,status,said,written,kept", [
    ("beta", "detached", 409, words.CODE_REMOVED, 1, False), ("beta", "not taken", 400, words.CODE_NOT_MADE, 1, False),
    ("beta", "the line is not taken", 400, words.CODE_NOT_MADE, 0, False),
    ("alpha", "an account is held", 400, words.CODE_NOT_MADE, 0, False),
    ("beta", "its commit, not taken", 400, words.CODE_NOT_KNOWN, 1, False),
    ("beta", "its commit, taken", 400, words.CODE_NOT_KNOWN, 1, True)])
def test_a_code_refused_after_its_line_was_written_does_not_say_that_nothing_was(
        between, monkeypatch, name, fault, status, said, written, kept):
    p, s, put = between, between["store"], store.Directory.code_put
    before = s.customer_code(p[name])

    def detached(self, *given):
        assert p["store"].detach(p["beta"], p["clock"]())
        return put(self, *given)
    with monkeypatch.context() as other:
        if fault == "the line is not taken":
            other.setattr(store.Store, "record_add", never(None, conflict))
        else:
            other.setattr(store.Directory, "code_put", {
                "detached": detached, "not taken": never(put, conflict), "an account is held": put,
                "its commit, not taken": never(put, unsure), "its commit, taken": then(put, fails=unsure)}[fault])
        p["clock"].t += 60
        got = asks(p, "code", tenant=p[name])
    assert got.status_code == status and message(got) == said and made_lines(p, name) == written
    assert (s.customer_code(p[name]) != before) == kept and 'class="made"' not in got.text
    assert not re.search("[Nn]othing was changed", said)


def test_a_withdrawal_that_failed_after_the_code_was_voided_says_that_it_was(between, monkeypatch):
    p, s, d = between, between["store"], store.Directory
    state = lambda: web.code_state(s.customer_code(p["beta"]), web.now())   # noqa: E731
    of_installation = lambda: [r["what"] for r in s.installation_record()].count(   # noqa: E731
        words.record_customer_code("beta", "withdrawn"))

    def withdraws(name, **set_):
        with monkeypatch.context() as other:
            for method, stand_in in set_.items():
                other.setattr(d, method, stand_in)
            return asks(p, "withdraw", tenant=p[name])
    assert message(withdraws("gamma")) == words.CODE_NOT_OPEN   # none was open
    got = withdraws("beta", code_withdraw=never(None, conflict))
    assert got.status_code == 400 and message(got) == words.CODE_NOT_VOIDED and state() == "open" and s.owed() == []
    assert message(withdraws("beta", code_withdraw=never(None, unsure))) == words.STORE_ACT_NOT_KNOWN
    got = withdraws("beta", owed_row=never(None, conflict))
    assert got.status_code == 400 and message(got) == words.CODE_VOIDED and state() == "withdrawn"
    assert len(s.owed()) == 1 and of_installation() == 0
    assert s.owed_write() == 1 and words.record_code_withdrawn("op-one") in [r["what"] for r in s.record(p["beta"])]
    assert asks(p, "code", tenant=p["beta"]).status_code == 200 and state() == "open"
    p["clock"].t += 60   # another code, withdrawn as the customer is detached: its line is kept (AP-3)
    got = withdraws("beta", code_withdraw=then(d.code_withdraw, lambda: s.detach(p["beta"], p["clock"]())),
                    owed_row=never(None, conflict))
    assert got.status_code == 400 and message(got) == words.CODE_VOIDED and state() == "withdrawn"
    assert KEPT in message(got)
    kept_until_attached(p, "beta", lambda: [r["what"] for r in s.record(p["beta"])].count(
        words.record_code_withdrawn("op-one")))
    read, armed = d.customer_code, []

    def code_withdraw(self, *_given):
        armed.append(True)
        raise conflict()

    def customer_code(self, tenant):   # the one read after the failure, and not those of the page that says it
        if armed:
            armed.pop()
            raise conflict()
        return read(self, tenant)
    got = withdraws("beta", code_withdraw=code_withdraw, customer_code=customer_code)
    assert armed == [] and message(got) == words.STORE_ACT_NOT_KNOWN   # not read again: it is not known


def test_an_adding_that_failed_after_its_row_was_written_does_not_say_that_nothing_was(between, monkeypatch):
    p, s = between, between["store"]
    named = lambda name: s._directory.customer_named(name)   # noqa: E731
    got = asks(p, "customer", name=BETA, suffix="delta")   # held: nothing is made
    assert got.status_code == 400 and message(got) == words.CUSTOMER_HELD
    with monkeypatch.context() as other:
        other.setattr(store, "_customer_made", never(None, lambda: store.StoreError("the database failed (a test)")))
        got = asks(p, "customer", name="Delta organisation", suffix="delta")
    assert got.status_code == 400 and message(got) == words.CUSTOMER_HELD
    assert named("Delta organisation")["state"] == store.BEING_MADE
    row = re.search(r'<li class="customer">\n<div class="customer-row">\n<h3 [^>]*>Delta organisation</h3>.*?</li>',
                    got.text, re.S).group(0)
    assert escaped(store.WHY["being made"]) in row and "<form" not in row   # "its row in the list says so"
    p["clock"].t += store.MAKING_SECONDS + 1
    got = asks(p, "customer", name="Delta organisation", suffix="beta")   # taken away, and then refused for its suffix
    assert got.status_code == 400 and message(got) == words.CUSTOMER_HELD and named("Delta organisation") is None
    assert not re.search("[Nn]othing was changed", words.CUSTOMER_HELD)
    got = asks(p, "customer", name="Delta organisation", suffix="delta")   # "begun anew"
    assert got.status_code == 200 and named("Delta organisation")["state"] == store.SERVING
