"""ADR-0023 Amendment G (P10.3c): the count of other sessions leaves out the server's autovacuum workers and nothing else
(G-5); the marker test's remaining texts filled over the pages' own routes (A-14's rest, C-15); the three tests P10.3b
left (G-3). On SQLite and on each database RAQIB2_TEST_DATABASES names. None skips."""

import base64
import html
import io
import os
import re
import tempfile
import urllib.parse
import zipfile

import pytest
from cryptography.fernet import Fernet
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2.server import output, removal, store, web, words
from test_server_web import FACTOR_KEY, clock, fast_digests  # noqa: F401 - the console's clock, replaced; fast digests
from test_sso_console import lifted, provider  # noqa: F401 - the stand-in provider and the loopback lifted (fixtures)

AT = "2026-12-15T10:00:00.000Z"


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


# --- 0. G-5: the count of other sessions leaves out the server's autovacuum workers, and nothing else -----------------

class Said:
    """A stand-in engine of the database server's kind: it keeps each statement `others` gives it, written by that
    kind's own dialect with its values in place, and answers 0. No server is reached."""

    def __init__(self):
        self.dialect = store._url("postgresql+psycopg://db.example/raqib2").get_dialect()()   # no driver
        self.said = []

    def connect(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, statement):
        self.said.append(" ".join(str(statement.compile(dialect=self.dialect,
                                                        compile_kwargs={"literal_binds": True})).split()))
        return self

    def scalar_one(self):
        return 0


def test_the_count_s_statement_leaves_out_the_autovacuum_worker_by_the_server_s_kind_and_nothing_else():
    """G-5, as far as it is held with no server at hand: the statement `others` sends asks the server's own list for
    the sessions on this database but its own, and leaves out one kind alone - the server's "autovacuum worker", read
    from the kind the server gives each backend, never from a name a client sets; a backend whose kind is NULL is still
    counted (IS DISTINCT FROM, not !=). With `but`, that one session more, and nothing else."""
    engine = Said()
    assert store.others(engine) == 0 and store.others(engine, but=4242) == 0
    plain, held = engine.said
    where = ("WHERE pg_stat_activity.datname = current_database() AND pg_stat_activity.pid != pg_backend_pid() AND "
             "pg_stat_activity.backend_type IS DISTINCT FROM 'autovacuum worker'")
    assert plain == "SELECT count(*) AS count_1 FROM pg_stat_activity " + where
    assert held == plain + " AND pg_stat_activity.pid != 4242"
    for one in (plain, held):
        assert one.count("autovacuum") == 1 and "application_name" not in one and "usename" not in one


def stand_in_list(engine, rows):
    """The tests' own: a list of backends of the tests' choosing, read by `others` in place of the server's own - a
    temporary table of the list's name in the session of a one-connection engine (the server reads a session's own
    temporary tables before its catalogue, for that session alone; nothing outlives the session)."""
    with engine.connect() as c:
        c.exec_driver_sql("CREATE TEMPORARY TABLE pg_stat_activity (datname name, pid integer, backend_type text)")
        for datname, pid, kind in rows:
            c.exec_driver_sql("INSERT INTO pg_stat_activity VALUES (%s, %d, %s)" % (
                "current_database()" if datname is None else "'%s'" % datname, pid,
                "NULL" if kind is None else "'%s'" % kind))
        c.commit()


# the kinds of backend PostgreSQL 16 names in its list (its documentation of pg_stat_activity.backend_type), and a
# kind it does not name: each but "autovacuum worker" is counted where it is on the database
KINDS = ["autovacuum launcher", "logical replication launcher", "logical replication worker", "parallel worker",
         "background writer", "client backend", "checkpointer", "archiver", "startup", "walreceiver", "walsender",
         "walwriter", "background worker", "a kind not named"]


def test_others_counts_every_session_but_the_autovacuum_workers_and_a_client_named_as_one_is_counted(url):
    """G-5 on the database server itself. A database of the test's own, nobody else on it: 0. A client of its own whose
    name (application_name) is "autovacuum worker" is counted, and `but` its number leaves it out. Then, read by the
    server's own evaluation of the statement, a stand-in list of every kind the server names: on this database each
    kind is counted but the autovacuum workers (two of them, left out both), a backend of no kind (NULL) is counted,
    and nothing on another database is. On SQLite the kind keeps no list: 0."""
    if store.kind(url) == "sqlite":
        engine = store._engine(url)
        try:
            assert store.others(engine) == 0 and store.others(engine, but=1) == 0
        finally:
            engine.dispose()
        return
    own = store.TESTS_MADE(None, "g5-own")   # a database of the test's own, dropped after the test
    # one session each, kept open from first to last: no session of the test's own is ever still ending while counted
    alone = store.create_engine(store._url(own), poolclass=store.StaticPool)
    named = store.create_engine(store._url(own), poolclass=store.StaticPool,
                                connect_args={"application_name": "autovacuum worker"})
    try:
        assert store.others(alone) == 0   # nobody else on it (a real worker there would be left out as well)
        rows = [(None, 100 + i, kind) for i, kind in enumerate(KINDS)] + [
            (None, 201, "autovacuum worker"), (None, 202, "autovacuum worker"), (None, 203, None),
            ("elsewhere", 204, "client backend"), ("elsewhere", 205, "autovacuum worker")]
        stand_in_list(alone, rows)
        assert store.others(alone) == len(KINDS) + 1             # every kind named, and the one of no kind
        assert store.others(alone, but=101) == len(KINDS)        # but: one more left out, and only it
        with alone.connect() as c:
            c.exec_driver_sql("DROP TABLE pg_temp.pg_stat_activity")
            c.commit()
        assert store.others(alone) == 0   # the server's own list again: nobody else on it
        with named.connect() as c:
            pid = c.execute(store.select(store.func.pg_backend_pid())).scalar()
            assert c.execute(store.select(store.func.current_setting("application_name"))).scalar() == (
                "autovacuum worker")
            assert store.others(alone) == 1                  # a client named as a worker is a client, and counts
            assert store.others(alone, but=pid) == 0         # but: its number, left out
    finally:
        named.dispose()
        alone.dispose()


# --- 2. A-14's rest (C-15): the marker test's remaining texts, each filled over its page's own route ------------------

PASSWORD = "a long password of the tests"   # test_ingest's: the administrators' own, asked again at each guarded act
TOKEN = re.compile(r'<code class="mono">([0-9a-f]{32}\.[A-Za-z0-9_-]+)</code>')
ADDING = re.compile(r'<form method="post" action="/case/add" class="adding">(.*?)</form>', re.S)
DAY = "2026-11-28"


def form_of(page):
    return fx.FORM.search(page.text).group(1)


def guarded(c, path, **data):
    """A guarded act of a page: its form's value and the own password again (no second factor here)."""
    return c.post(path, data=dict({"form": form_of(c.get(path)), "mine": PASSWORD}, **data))


def over_the_pages(c, tenant, word, tmp_path, clock):
    """A customer filled over the console's and the API's own routes alone - a request to each page, never a call into
    the store - with a marker of its own in each text a person or an endpoint can put there: the endpoint's name and
    identity (enrolled by a token made on the enrolment page), its policy's name and blind spots (its beat), its lines'
    run and host, a finding's summary and a hole's detail (sent to the lines' route), an account, a group, a rule added (its id, title and program) and a rule
    turned off with its reason (the policy change's reason, which the record holds), an output's address, a case's
    name and note, the case holding its lines; then the case exported, a report's file taken, a timeline and a search
    read. Returns ({what: its marker}, {"case": the case's archive, "report": the report's file})."""
    m = {w: "%s-%s-marker" % (word, w) for w in (
        "endpoint", "host", "version", "policy", "blind", "run", "line-host", "summary", "hole", "account", "group",
        "added-title", "added-program", "reason", "collector", "case", "note")}
    m["added-id"] = "%s-ADDED-MARKER" % word.upper()
    made = guarded(c, "/enrolment", act="make", hours="", uses="")
    token = TOKEN.search(made.text).group(1)
    got = c.post("/api/v1/enrol", json={"name": m["endpoint"], "system": "linux", "engine": fx.ENGINE_VERSION,
                                        "token": token, "identity": {"host": m["host"], "system": "linux",
                                                                     "version": m["version"], "interfaces": []}})
    assert got.status_code == 200, got.text
    bearer = {"authorization": "Bearer " + got.json()["credential"]}
    beat = c.post("/api/v1/beat", headers=bearer, json={"beat": 60, "engine": fx.ENGINE_VERSION,
                                                         "policy": m["policy"], "blind": [m["blind"]]})
    assert beat.status_code == 200, beat.text
    lines = fx.engine_lines(tmp_path / ("%s.jsonl" % word), m["run"], m["line-host"], 60.0, [   # an alarm: kept whole
        ("watch", fx.at(1), None), ("finding", fx.at(2), {"summary": m["summary"], "path": "/srv/%s" % word}),
        ("hole", fx.at(3), m["hole"])])
    sent = c.post("/api/v1/lines", headers=bearer, json={"run": m["run"], "from": 0, "lines": [
        base64.b64encode(line).decode("ascii") for line in lines]})
    assert sent.status_code == 200, sent.text
    clock.t += 60   # the lines received before now: inside the span a page reads (its end not taken)
    assert notice(guarded(c, "/accounts", name=m["account"], role="analyst", password=PASSWORD,
                          again=PASSWORD)) == words.ACCOUNT_ADDED
    assert guarded(c, "/groups", act="make", name=m["group"]).status_code == 200
    gid = re.search(r'href="/group\?id=([0-9a-f]{32})"[^>]*>%s<' % m["group"], c.get("/groups").text).group(1)
    page = "/group?id=" + gid
    added = guarded(c, page, act="add", id=m["added-id"], title=m["added-title"], when="program",
                    values=m["added-program"], severity="high", fires=m["added-program"], quiet="ls")
    assert added.status_code == 200, notice(added)
    off = guarded(c, page, act="switch", rule="NET-TOOL", status="off", reason=m["reason"])
    assert off.status_code == 200, notice(off)
    output_set = guarded(c, "/output", act="set", address="https://%s.example:8088" % m["collector"],
                         token="made-up-token-0000-aaaa", enabled="on")
    assert notice(output_set) == words.OUTPUT_SET
    opened = c.post("/cases", data={"form": form_of(c.get("/cases")), "name": m["case"]})
    assert opened.status_code == 200, notice(opened)
    timeline = c.get("/timeline?name=" + m["endpoint"])
    forms = ADDING.findall(timeline.text)
    assert forms, "the timeline offers nothing to add"
    for f in forms:
        fields = dict(re.findall(r'name="([a-z]+)" value="([^"]*)"', f), **dict(re.findall(
            r'<textarea name="([a-z]+)"[^>]*>([^<]*)</textarea>', f)))
        assert c.post("/case/add", data=dict(fields, case="1")).status_code == 200
    case_page = c.get("/case?n=1")
    noted = c.post("/case", data={"form": form_of(case_page), "case": "1", "act": "note", "note": m["note"]})
    assert noted.status_code == 200, notice(noted)
    archive = c.post("/case/export", data={"form": form_of(case_page), "case": "1", "mine": PASSWORD})
    assert archive.status_code == 200 and archive.content[:2] == b"PK", notice(archive)
    shown = c.get("/reports?kind=alarms&grain=day&first=%s&last=%s" % (DAY, DAY))
    taken = c.post("/reports/file", data={"form": form_of(shown), "kind": "alarms", "grain": "day", "first": DAY,
                                          "last": DAY})
    assert taken.status_code == 200, taken.status_code
    found = c.post("/search", data={"form": form_of(c.get("/search")), "hours": "24", "words": m["note"]})
    assert found.status_code == 200, notice(found)
    return m, {"case": archive.content, "report": taken.content}


def notice(page):
    found = NOTICE.search(page.text)
    return html.unescape(found.group(1)) if found else None


NOTICE = re.compile(r'<p class="notice[^"]*"[^>]*>(.*?)</p>', re.S)


def archive_text(data):
    """Every member of a case's archive, read whole (its members are compressed): their names and contents."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return "\n".join(n + "\n" + z.read(n).decode("utf-8", "replace") for n in z.namelist())


def pages_of(c, endpoint, group):
    """A customer's own pages, each read by its own administrator - every page that shows what a customer put."""
    paths = ["/fleet", "/findings", "/record", "/accounts", "/enrolment", "/groups", "/group?id=" + group,
             "/group?id=" + store.ALL, "/settings", "/output", "/cases", "/case?n=1",
             "/reports?kind=alarms&grain=day&first=%s&last=%s" % (DAY, DAY), "/timeline?name=" + endpoint,
             "/endpoint?name=" + endpoint]
    shown = []
    for path in paths:
        got = c.get(path)
        assert got.status_code == 200, (path, got.status_code, notice(got))
        shown.append((path, got.text))
    found = c.post("/search", data={"form": form_of(c.get("/search")), "hours": "24", "words": "marker"})
    assert found.status_code == 200
    return shown + [("/search", found.text)]


def test_each_text_filled_over_its_page_is_in_its_own_store_alone_and_in_no_other_customer_s_page_export_or_record(
        url, tmp_path, tmp_path_factory, monkeypatch, clock):
    """Decision 3, A-14's rest (C-15): each text a customer puts, filled over the page's or the API's own route (a
    request to it, not a call into the store), with a marker of its own, is found in its own store - so that a text
    never written, or written elsewhere, fails - and in no other place: not the other customer's store, not the
    directory, no file under the state outside its own folder (SQLite), nothing in the temporary folder given to the
    process; and it is read back in none of the other customer's pages, its case's archive, its report's file, its
    whole export (`store-export`) or its record."""
    from test_stores import held_in
    temp = tmp_path / "temporary"
    temp.mkdir()
    monkeypatch.setenv("TMPDIR", str(temp))
    monkeypatch.setattr(tempfile, "tempdir", None)
    state = tmp_path / "state"
    state.mkdir()
    at = "sqlite:///" + str(state / "raqib2.db") if store.kind(url) == "sqlite" else url
    with store.open(at) as s:
        a, b = (tenant_add(s, n) for n in ("Alpha organisation", "Beta organisation"))
        application = web.app(s, factor_key=FACTOR_KEY,   # K-8 q-2: a policy on a database server is judged in
                              state=str(state) if store.kind(url) != "sqlite" else None)   # the state's own folder
        clients = {t: signed_in(application, n) for t, n in ((a, "alpha"), (b, "beta"))}
        marks, files = {}, {}
        for t, word in ((a, "alpha"), (b, "beta")):
            marks[t], files[t] = over_the_pages(clients[t], t, word, tmp_path, clock)
        groups = {t: next(g["id"] for g in s.group_list(t) if g["name"] == marks[t]["group"]) for t in (a, b)}
        shown = {t: pages_of(clients[t], marks[t]["endpoint"], groups[t]) for t in (a, b)}
        records = {t: "\n".join("%s %s" % (r["who"], r["what"]) for r in s.record(t, limit=store.BATCH_MOST))
                   for t in (a, b)}
        urls = {t: fx.store_url(s, t) for t in (a, b)}
    assert os.listdir(str(temp)) == []
    keys = tmp_path_factory.mktemp("keys")
    os.chmod(str(keys), 0o700)
    out = tmp_path_factory.mktemp("out")
    exports = {}
    for t, suffix in ((a, "alpha-organisation"), (b, "beta-organisation")):
        to = out / ("%s.db" % suffix)
        assert removal.export(at, suffix, "sqlite:///" + str(to), lambda line: None, keys=str(keys)) == (
            removal.DONE)
        exports[t] = to.read_bytes().decode("utf-8", "replace")
    for t, other in ((a, b), (b, a)):
        for what, mark in marks[t].items():
            assert held_in(urls[t], mark), (what, mark)          # written, in its own store
            assert not held_in(urls[other], mark), (what, mark)  # in no other customer's
            assert not held_in(at, mark), (what, mark)           # nor in the directory
            for path, text in shown[other]:                      # read back in none of the other's pages
                assert mark not in text, (what, mark, path)
            assert mark not in archive_text(files[other]["case"]), (what, mark)   # its case's archive
            assert mark.encode("utf-8") not in files[other]["report"], (what, mark)   # its report's file
            assert mark not in exports[other], (what, mark)       # its whole export
            assert mark not in records[other], (what, mark)       # its record
        own = "\n".join(text for _path, text in shown[t])        # not vacuous: each page read its own
        for what in ("endpoint", "account", "group", "case", "collector", "added-id", "reason"):
            assert marks[t][what] in own, what
        assert marks[t]["case"] in records[t] and marks[t]["reason"] in records[t]
        assert marks[t]["note"] in archive_text(files[t]["case"]) and marks[t]["run"] in exports[t]
    if store.kind(url) == "sqlite":
        files_ = [os.path.join(base, n) for base, _d, names in os.walk(str(state)) for n in names]
        assert files_
        for path in files_:
            with open(path, "rb") as handle:
                data = handle.read()
            for t in (a, b):
                inside = path.startswith(str(state / "stores" / t) + os.sep)
                for mark in marks[t].values():
                    assert (mark.encode("utf-8") in data) <= inside, (path, mark)


def tenant_add(s, name):
    tenant = store.new_tenant_id()
    s.tenant_add(tenant, name, web.now())
    salt = "0f" * web.SALT_BYTES
    s.account_add(tenant, "%s-admin" % name.split()[0].lower(), "administrator", web.kdf(), salt,
                  web.password_digest(PASSWORD, salt), web.now(), ("provider", "made"))
    return tenant


def signed_in(application, word):
    c = TestClient(application, base_url="http://console.example", follow_redirects=False)
    got = fx.signed_in(c, "%s-admin@%s-organisation" % (word, word), PASSWORD)
    assert got.status_code == 303, got.status_code
    return c


# --- 3. G-3: the key's command clearing an output's token and a client secret; a detached customer's collection road
#        and single sign-on's start, each answered as a customer no directory names ---------------------------------

@pytest.fixture
def keys(tmp_path_factory):
    folder = tmp_path_factory.mktemp("keys")
    os.chmod(str(folder), 0o700)
    return str(folder)


def test_customer_key_clear_empties_an_output_s_token_and_a_client_secret_its_key_cannot_open(url, keys):
    """E-5, G-3: an output's token and a single sign-on client secret sealed by a key nobody holds now are a key
    finding at the start; `customer-key --clear` names them by kind before it acts, refuses without
    --cannot-be-undone, and with it sets both empty - to be given again - keeps the rest of each setting, and ends the
    finding, its line in the customer's own record."""
    from test_sso_store import setting
    from test_stores_p103 import sealed_by, own_record, said
    factor, lost = Fernet.generate_key(), Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_add(s, "Alpha organisation")
        web.app(s, factor_key=factor, keys=keys).console.seal_as([a, "x"], "alpha secret")   # its own key made
        s.output_set(a, fx.output_settings("https://collector.example:8088", token=sealed_by(
            lost, [a, output.OWNER], "a token of a lost key")), AT, ("alpha-admin", "output set"))
        s.sso_set(a, setting(secret=sealed_by(lost, [a, web.SSO_OWNER], "a secret of a lost key")), AT,
                  ("alpha-admin", "sso set"))
        assert sorted(f["kind"] for f in s.sealed_fields(a)) == ["o", "s"]
    with store.open(url) as s:
        web.app(s, factor_key=factor, keys=keys)   # the start: the two fields its key does not open, a finding
        assert [f["kind"] for f in s.installation_findings() if f["tenant"] == a] == [store.KEY_KIND]
    out = said()
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, say=out) == removal.REFUSED
    assert "the output's token and the client secret given again" in out.lines[-1]
    assert removal._kinds({"o": 1, "s": 1}) in out.lines[-1]   # H-7: named by kind, counted
    assert "1 of the kind" in out.lines[-1] and out.lines[-1].count("of the kind") == 2
    with store.open(url) as s:
        assert sorted(f["kind"] for f in s.sealed_fields(a)) == ["o", "s"]   # refused: nothing changed
    out = said()
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=out) == removal.DONE
    assert "2 fields changed (%s)" % removal._kinds({"o": 1, "s": 1}) in "\n".join(out.lines)   # H-7: by kind
    assert "after, not opened by its key: none" in "\n".join(out.lines)
    with store.open(url) as s:
        assert s.sealed_fields(a) == []   # both set empty
        held_output, held_sso = s.output(a), s.sso(a)
        assert held_output["address"] == "https://collector.example:8088" and not held_output["token"]
        assert held_sso["issuer"] == setting()["issuer"] and not held_sso["secret"]
        assert [f for f in s.installation_findings() if f["tenant"] == a] == []   # the finding ended
        assert any("cleared done" in w for w in own_record(s, a))


def collected_by(application, credential, source):
    body = {"id": "aa" * 16, "part": 1, "kind": "lines", "place": 0, "before": "first",
            "lines": [base64.b64encode(b"a line").decode("ascii")]}
    c = TestClient(application, base_url="https://console.example", follow_redirects=False, client=(source, 50000))
    return c.post("/api/v1/collected", json=body, headers={"authorization": "Bearer " + credential})


def test_a_detached_customer_s_collection_road_is_answered_as_a_customer_no_directory_names(url, keys, clock):
    """E-7, G-3: an endpoint of a detached customer posting a part of a collection with its own credential gets the
    answer a credential of a customer no directory names gets - status and body alike - where before the detach the
    same request was bound to its customer (and answered as a part of no collection)."""
    with store.open(url) as s:
        a = tenant_add(s, "Alpha organisation")
        application = web.app(s)
        token = TOKEN.search(guarded(signed_in(application, "alpha"), "/enrolment", act="make", hours="",
                                     uses="").text).group(1)   # made on its page
        enrolled = TestClient(application, base_url="https://console.example").post("/api/v1/enrol", json={
            "name": "alpha-0.example", "system": "linux", "engine": fx.ENGINE_VERSION, "token": token})
        assert enrolled.status_code == 200, enrolled.text
        credential = enrolled.json()["credential"]
        assert credential.startswith(a)
        bound = collected_by(application, credential, "192.0.2.41")
        assert bound.status_code == 404   # bound to its customer: a part of no collection
    from test_stores_p103 import said
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    forged = store.new_tenant_id() + credential[len(a):]   # the same form, of a customer no directory names
    with store.open(url) as s:
        application = web.app(s)
        detached = collected_by(application, credential, "192.0.2.42")
        stranger = collected_by(application, forged, "192.0.2.43")
        assert (detached.status_code, detached.text) == (stranger.status_code, stranger.text)
        assert detached.status_code not in (200, 404)


def test_a_detached_customer_s_single_sign_on_start_is_answered_as_a_customer_no_directory_names(
        url, clock, provider, lifted, keys):
    """E-7, G-3: the start of single sign-on for a name of a detached customer whose sign-on was on gets the answer a
    name of a suffix no directory names gets - status, body and the cookies set alike - where before the detach it
    sent the browser to its provider."""
    from test_sso_console import ORIGIN, installation
    from test_stores_p103 import said
    from test_stores_p103b import same_answer
    got = installation(url, clock, provider)
    application = got["app"]

    def start(app, typed):
        c = TestClient(app, base_url=ORIGIN, follow_redirects=False)
        answer = c.get("/sign-in/oidc/start?" + urllib.parse.urlencode({"name": typed}))
        return answer, sorted(c.cookies.keys())
    before, _cookies = start(application, "person@alpha-organisation")
    assert before.status_code == 303 and before.headers["location"].startswith(provider.issuer)
    got["store"].close()
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    with store.open(url) as s:
        application = web.app(s, origin=ORIGIN, factor_key=FACTOR_KEY)
        detached, detached_cookies = start(application, "person@alpha-organisation")
        stranger, stranger_cookies = start(application, "person@not-held-organisation")
        assert same_answer(detached, stranger) and detached_cookies == stranger_cookies, (
            detached.status_code, stranger.status_code)
        assert detached.headers.get("location") == stranger.headers.get("location")
        assert provider.issuer not in detached.text + str(detached.headers.get("location"))
