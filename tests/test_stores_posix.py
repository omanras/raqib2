"""The customers' stores' tests that rest on a fact of POSIX (ADR-0028 C-2, P14.4): collected on Linux alone, by
the gate's list (tools/gate.py, LINUX_ALONE), which names this file in its line of what was not seen elsewhere.
The console is made for Linux (C-1). Each is here whole, word for word, as it was in the file its heading names
- but the last, of whose two cases the one that rests on such a fact is here and the other stays there (F-2) -
with the fact it rests on, read as failed on GitHub's Windows - or, where it says so, by reading alone: the run
was ended before it. On SQLite and on each database RAQIB2_TEST_DATABASES names."""

import base64
import json
import os

import pytest
from cryptography.fernet import Fernet
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2 import __version__, cli
from raqib2.server import api, removal, store, web, words
from test_store_making_p144 import INIT, MADE_ALREADY
from test_store_making_p145 import (ALPHA, adding_beside_another, beside, line_of, opened_by,
                                    past_the_two_minutes)
from test_stores import held_in
from test_stores_p102 import PASSWORD, admin, key_folder, tenant_of
from test_stores_p103 import keys, out, said  # noqa: F401
from test_stores_p103b import installation_lines
from test_stores_p105 import detached, text

AT = "2026-12-15T10:00:00.000Z"


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


# --- a file's and a folder's mode is what it was made with (0700, 0600) ---------------------------------------

# from tests/test_stores.py: the folder of a customer's store, 0700
def test_every_call_goes_to_its_customer_s_own_store_and_a_tenant_not_named_finds_nothing(url, tmp_path):
    with store.open(url) as s:
        a = fx.fill(s, tmp_path, "alpha")
        b = fx.fill(s, tmp_path, "beta", minute=1)
        urls = {t["tenant"]: fx.store_url(s, t["tenant"]) for t in (a, b)}
        assert len(set(urls.values()) | {url}) == 3   # a store of each one's own, and the directory apart
        if store.kind(url) == "sqlite":
            for t in (a, b):
                assert urls[t["tenant"]] == "sqlite:///" + str(tmp_path / "store.db.stores" / t["tenant"] / "raqib2.db")
                assert oct(os.stat(str(tmp_path / "store.db.stores" / t["tenant"])).st_mode & 0o777) == "0o700"
        stranger = store.new_tenant_id()   # named by no directory: answered as before, nothing made for it
        assert s.account(stranger, "alpha-admin") is None and s.tenant(stranger) is None and s.endpoints(stranger) == []
        with pytest.raises(store.Unknown):
            s.record_add(stranger, "who", "nothing", AT)
        with pytest.raises(store.StoreError):
            s.record("not a tenant")
    for mine, other in ((a, b), (b, a)):
        own = urls[mine["tenant"]]
        assert held_in(own, "%s act one" % mine["word"]) and not held_in(own, "%s act" % other["word"])
        assert not held_in(own, other["tenant"])
        assert set(fx.held_tables(own)) == {t.name for t in store.metadata.sorted_tables}
    assert not held_in(url, "alpha act") and not held_in(url, "beta act")
    assert set(fx.held_tables(url)) == set(store.DIRECTORY_TABLES)
    if store.kind(url) == "sqlite":
        assert sorted(os.listdir(str(tmp_path / "store.db.stores"))) == sorted([a["tenant"], b["tenant"]])
        assert store.stores_folder(str(tmp_path / "raqib2.db")) == str(tmp_path / "stores")   # the installer's


# from tests/test_stores.py: a customer's key file, 0600
def test_a_customer_s_fields_are_sealed_by_its_own_key_in_the_installation_s_key_folder(url, tmp_path):
    """Ruled, A: a key for each customer in the installation's key folder (0600), never in its store; one key opens one
    customer; A-10: a customer's field is never opened by the installation's key."""
    keys = tmp_path / "keys"
    keys.mkdir(mode=0o700)
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        console = web.app(s, factor_key=factor, keys=str(keys)).console
        sealed = console.seal_as([a, "alpha-admin"], "alpha secret")
        assert console.unseal_as([a, "alpha-admin"], sealed) == "alpha secret"
        assert console.unseal_as([b, "alpha-admin"], sealed) is None
        with pytest.raises(Exception):
            Fernet(factor).decrypt(sealed.encode("ascii"))   # the installation's key does not open it
        held = sorted(os.listdir(str(keys)))
        assert held == sorted([a + ".key", web.COUNTS_KEY])
        assert oct(os.stat(str(keys / (a + ".key"))).st_mode & 0o777) == "0o600"
        mine = Fernet(web.factor_key_read(str(keys / (a + ".key"))))
        assert json.loads(mine.decrypt(sealed.encode("ascii"))) == [[a, "alpha-admin"], "alpha secret"]
        before = Fernet(factor).encrypt(json.dumps([[b, "beta-admin"], "beta secret"]).encode("ascii")).decode("ascii")
        assert console.unseal_as([b, "beta-admin"], before) is None   # A-10: the factor key's road is removed
        assert console.seal_as([store.PROVIDER_SUFFIX, "op"], "x") and sorted(os.listdir(str(keys))) == held
        assert s._directory.count_key == base64.urlsafe_b64decode(web.factor_key_read(str(keys / web.COUNTS_KEY)))
        for t in (a, b):
            assert not held_in(fx.store_url(s, t), open(str(keys / (a + ".key"))).read().strip())


# from tests/test_stores_p103.py: an export's file, 0600
def test_the_export_is_the_whole_store_compared_with_its_manifest_and_never_written_over_a_file(url, tmp_path, keys,
                                                                                               out):
    with store.open(url) as s:
        a = fx.fill(s, tmp_path, "alpha")
        b = fx.fill(s, tmp_path, "beta", minute=1)
        mark = s.tenant(a["tenant"])["suffix"]
    to = out / "alpha-export.db"
    out = said()
    assert removal.export(url, mark, "sqlite:///" + str(to), out, keys=keys) == removal.DONE
    assert oct(os.stat(str(to)).st_mode & 0o777) == "0o600"
    manifest = removal.manifest_of(str(to))
    assert manifest["sha256"] == removal.file_digest(str(to)) and manifest["version"] == __version__
    assert manifest["form"] == store.VERSION and manifest["customer"]["tenant"] == a["tenant"]
    assert manifest["source_sha256"] is None and "SHA-256" in manifest["digest"]   # served: one read, no digest said
    assert any(manifest["sha256"] in line for line in out.lines)   # said on the terminal
    assert any('"rows"' in line for line in out.lines)
    with store.open(url) as s:
        for table in store.ORDER:   # the record: its closing line written after the file was made (F-4)
            assert manifest["rows"][table] == s.copy_count(a["tenant"], table) - (table == "record"), table
        assert manifest["heads"]["record"]["seq"] == len(s.record(a["tenant"], limit=store.BATCH)) - 1
    copied = store._customer_open("sqlite:///" + str(to), a["tenant"], marks=(store.EXPORT_MARK,))   # its mark read
    try:
        assert copied.record_check(a["tenant"]) == [] and copied.copy_heads(a["tenant"])
        assert any("export begun" in r["what"] for r in copied.record(a["tenant"], limit=store.BATCH))
    finally:
        copied.close()
    held = to.read_bytes()
    for other in fx.marks(b):   # D-2: nothing of another customer
        assert other.encode("utf-8") not in held
    engine = store._engine("sqlite:///" + str(to))   # a reader by SQL alone opens it
    try:
        with engine.connect() as c:
            assert c.exec_driver_sql("SELECT count(*) FROM raqib2_tenants").scalar() == 1
    finally:
        engine.dispose()
    out = said()
    assert removal.export(url, mark, "sqlite:///" + str(to), out, keys=keys) == removal.REFUSED   # never over a file
    assert "never written over a file" in out.lines[-1]
    with store.open(url) as s:
        lines = [r["what"] for r in s.installation_record()]
        assert any("export done: file SHA-256 %s" % manifest["sha256"] in w for w in lines)


# from tests/test_stores_p103b.py: an export's manifest, 0600: by reading alone
def test_the_export_carries_no_verifier_credential_or_token_digest_and_is_never_served(url, tmp_path, out, keys):
    with store.open(url) as s:
        filled = fx.fill(s, tmp_path, "alpha")
        a = filled["tenant"]
        admin(s, a, "alpha-admin")
        mark = s.tenant(a)["suffix"]
        held = s.account(a, "alpha-admin")
        token, _id = __import__("test_reading").made_token(s, a)
    to = out / "e.db"
    got = said()
    assert removal.export(url, mark, "sqlite:///" + str(to), got, keys=keys) == removal.DONE
    manifest = removal.manifest_of(str(to))
    assert oct(os.stat(str(to) + removal.MANIFEST_END).st_mode & 0o777) == "0o600"
    assert manifest["mark"] == store.EXPORT_MARK
    assert manifest["not_carried"]["verifiers"]["count"] == 1 and manifest["not_carried"]["tokens"]["count"] == 1
    assert manifest["not_carried"]["credentials"]["count"] == 1 and manifest["not_carried"]["read_tokens"]["count"] == 1
    bytes_ = to.read_bytes()
    for secret in (held["digest"], filled["token"], store.digest_of("alpha secret")):
        assert secret.encode("ascii") not in bytes_
    with pytest.raises(store.Marked):   # never opened as a store to serve
        store._customer_open("sqlite:///" + str(to), a)
    copied = store._customer_open("sqlite:///" + str(to), a, marks=(store.EXPORT_MARK,))
    try:
        assert copied.account(a, "alpha-admin")["digest"] == "" and copied.copy_rows(a, "read_tokens")[0]["ended"] is not None
        assert copied.copy_count(a, "tokens") == 0
    finally:
        copied.close()
    manifest_digest = __import__("hashlib").sha256((to.parent / (to.name + removal.MANIFEST_END)).read_bytes()).hexdigest()
    assert any(manifest_digest in line for line in got.lines)   # its own SHA-256 said on the terminal


# --- a mode and an owner are judged, and refused where others can reach ---------------------------------------

# from tests/test_stores_p102.py: a key's file open to others (0644) is unreadable to the console
def test_a_key_missing_unreadable_or_another_is_never_made_anew_and_each_customer_is_a_finding(url, tmp_path):
    """A-9 and A-15: the directory keeps each customer's key's identifier from its making. A key's file missing,
    unreadable, or of another identifier is never made anew: its sealed fields read as not set, a sealing is refused in
    words, its pages say so, and a finding of the installation with an alarm is opened for each customer - all three,
    not the first found."""
    keys = key_folder(tmp_path)
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a, b, c = (tenant_of(s, n) for n in ("Alpha organisation", "Beta organisation", "Gamma organisation"))
        admin(s, a, "alpha-admin")
        console = web.app(s, factor_key=factor, keys=str(keys)).console
        sealed = {t: console.seal_as([t, "x"], "%s secret" % t) for t in (a, b, c)}
        for t in (a, b, c):
            held = web.factor_key_read(str(keys / (t + web.KEY_SUFFIX)))
            assert s.customer_key(t) == web.key_id_of(held) and len(s.customer_key(t)) == store.KEY_ID
        assert s.installation_findings() == []
    os.unlink(str(keys / (a + web.KEY_SUFFIX)))                      # missing
    os.chmod(str(keys / (b + web.KEY_SUFFIX)), 0o644)                # unreadable: open to others
    other = keys / (c + web.KEY_SUFFIX)                              # another: a key of another identifier
    os.unlink(str(other))
    web.factor_key_make(str(other))
    s = store.open(url)
    try:
        application = web.app(s, factor_key=factor, keys=str(keys))
        console = application.console
        found = {f["tenant"]: (f["kind"], f["why"]) for f in s.installation_findings()}
        assert found == {a: (store.KEY_KIND, "key missing"), b: (store.KEY_KIND, "key unreadable"),
                         c: (store.KEY_KIND, "key another")}
        lines = [r["what"] for r in s.installation_record()]
        for t, suffix, why in ((a, "alpha-organisation", "key missing"), (b, "beta-organisation", "key unreadable"),
                               (c, "gamma-organisation", "key another")):
            assert words.record_key_trouble(suffix, store.WHY[why]) in lines
            assert console.unseal_as([t, "x"], sealed[t]) is None   # read as not set
            with pytest.raises(web.KeyMissing):
                console.seal_as([t, "x"], "anew")
        assert not (keys / (a + web.KEY_SUFFIX)).exists()   # never made anew
        assert web.key_id_of(web.factor_key_read(str(other))) != s.customer_key(c)
        assert s.customer_key(a) is not None
        c_ = TestClient(application, base_url="http://console.example", follow_redirects=False)
        assert fx.signed_in(c_, "alpha-admin@alpha-organisation", PASSWORD).status_code == 303
        page = c_.get("/accounts")
        assert page.status_code == 200 and "It is never made anew" in page.text   # its page says so; no fault page
        assert len(s.installation_findings()) == 3   # one open row each, not opened again
    finally:
        s.close()
    web.factor_key_make(str(keys / (a + web.KEY_SUFFIX)))   # a key made by hand in its place: another, refused too
    with store.open(url) as s:
        web.app(s, factor_key=factor, keys=str(keys))
        assert {f["why"] for f in s.installation_findings() if f["tenant"] == a} == {"key another"}


# from tests/test_stores_p102.py: a key folder open to others (0755) is refused at the start; where no mode is
#   judged the console serves, and the test waits for its end
def test_the_key_folder_s_mode_owner_and_place_are_judged_at_the_start(tmp_path, capsys):
    """A-9: `--keys` open to others, inside the state, or inside a stores' folder is refused before anything starts."""
    db = fx.sqlite_url(tmp_path, "raqib2.db")
    with store.open(db) as s:
        tenant_of(s, "Alpha organisation")
    loose = tmp_path / "loose"
    loose.mkdir()
    os.chmod(str(loose), 0o755)
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "keys").mkdir(mode=0o700)
    inside = tmp_path / "stores" / "keys"
    inside.mkdir(mode=0o700)
    os.chmod(str(inside), 0o700)
    for folder, said, more in ((loose, "can be reached by others (mode 755)", []),
                               (state / "keys", "inside the state", ["--state", str(state)]),
                               (inside, "inside a stores' folder", []),
                               (tmp_path / "none", "no folder", [])):
        assert cli.main(["server", "run", "--db", db, "--keys", str(folder)] + more) == 2
        assert said in capsys.readouterr().err
    assert web.keys_problem(str(key_folder(tmp_path)), state=str(state), stores=str(tmp_path / "stores")) is None


# --- a file held open can be renamed and removed, and its lock is held until after it -------------------------

# from tests/test_stores_p102c.py: a store's file renamed under an engine kept open
def test_a_store_really_stopped_under_an_engine_kept_open_is_busy_then_not_served_unreachable(url, tmp_path):
    """D-6: on PostgreSQL the test's own customer database is closed to connections and its sessions ended, by its
    name alone (never the server, never another database); on SQLite its file is made one that cannot be opened (D-4).
    The calls are busy, and two passes make it not served: unreachable, with its finding."""
    with store.open(url) as s:
        f = [fx.fill(s, tmp_path, w, minute=i) for i, w in enumerate(("alpha", "beta"))]
    a = f[0]["tenant"]
    s = store.open(url)
    try:
        timer = api.Timer(s, web.app(s).console)
        own_url = fx.store_url(s, a)
        assert fx.store_of(s, a) is fx.store_of(s, a)   # its engine kept open
        stopped = fx.stopped(own_url, url)
        fx.store_of(s, a)._engine.dispose()   # its idle connections ended with it (on SQLite, the pool's own); kept open
        try:
            with pytest.raises(store.Busy):
                s.endpoints(a)
            for _ in range(store.UNREACHABLE_PASSES):
                timer.tick()
            assert s.not_served() == {a: "unreachable"}
            assert {(x["tenant"], x["kind"], x["why"]) for x in s.installation_findings()} == {
                (a, store.NOT_SERVED_KIND, "unreachable"), (a, store.PASS_KIND, "fault")}   # C-2: its pass failed
        finally:
            stopped()
        assert s.endpoints(f[1]["tenant"])
    finally:
        s.close()


# from tests/test_stores_p103d.py: the exclusive lock is held at the file's removal (elsewhere let go just before)
def test_destroy_on_sqlite_holds_its_store_s_exclusive_lock_to_the_removal_and_is_refused_where_it_cannot_be_had(
        tmp_path, keys, monkeypatch):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        path = store._url(fx.store_url(s, a)).database
    detached(url, keys)
    engine = store._engine("sqlite:///" + path)
    reader = engine.connect()
    store._by_hand(reader, "HELD", "sqlite")   # a read held: its shared lock
    reader.execute(store.select(store.TENANTS.c.tenant)).all()
    try:
        got = said()
        assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.REFUSED
        assert "exclusive lock cannot be had" in got.lines[-1] and os.path.exists(path)
        with store.open_acts(url) as s:
            assert not any("destroy begun" in w for w in installation_lines(s))
    finally:
        reader.close()
        engine.dispose()
    real, locked = os.unlink, []

    def unlinking(one, *args, **kw):
        if one == path:   # at the removal, no other connection can read it
            other = store._engine("sqlite:///" + path, wait=0)
            try:
                with other.connect() as c:
                    c.execute(store.select(store.TENANTS.c.tenant)).all()
                locked.append(False)
            except Exception:
                locked.append(True)
            finally:
                other.dispose()
        return real(one, *args, **kw)
    monkeypatch.setattr(os, "unlink", unlinking)
    assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys, console_stopped=True) == removal.DONE
    assert locked == [True] and not os.path.exists(path)


# from tests/test_stores_p107.py: the lock is closed after the file's removal, not before it
def test_a_failure_of_the_database_library_at_the_lock_s_close_after_the_unlink_ends_failed_naming_store_gone(
        tmp_path, keys, monkeypatch):
    """M-8 (S-6): the database library fails as the store's lock is closed, after its file was unlinked - the run ends
    FAILED in the product's words, which name --store-gone, never in a trace."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        path = store._url(fx.store_url(s, a)).database
    detached(url, keys)
    real, takes = store.store_locked, []

    def locked(where_, tenant):
        held = real(where_, tenant)
        takes.append(tenant)
        if len(takes) == 2:   # the removal's take
            connection = held._connection

            class Failing:
                def close(self):
                    connection.close()
                    raise store.SQLAlchemyError("the library failed")
            held._connection = Failing()
        return held
    monkeypatch.setattr(store, "store_locked", locked)
    got = said()
    end = removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True)
    monkeypatch.undo()
    assert end == removal.FAILED and not os.path.exists(path), text(got)
    assert "FAILED" in got.lines[-1] and "run it again with --store-gone" in got.lines[-1]
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED


# from tests/test_stores_p105.py: the same: by reading alone
def test_the_main_file_is_known_as_removed_at_its_unlink_whatever_fails_after_it(tmp_path, keys, monkeypatch):
    """K-4 (S-6): the lock's close fails after the store's file was unlinked - the run still says to run it again with
    --store-gone, never without it."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = fx.store_url(s, a)
    detached(url, keys)
    real, takes = store.store_locked, []

    def locked(where_, tenant):
        held = real(where_, tenant)
        takes.append(tenant)
        if len(takes) == 2:   # the removal's take: its close fails after the unlink
            real_close = held.close

            def failing():
                real_close()
                raise store.StoreError("the lock's close failed")
            held.close = failing
        return held
    monkeypatch.setattr(store, "store_locked", locked)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.FAILED
    monkeypatch.undo()
    assert not os.path.exists(store._url(where).database)
    assert "removed by this run: its store's file" in got.lines[-1]
    assert "run it again with --store-gone" in got.lines[-1]


# --- a path under a file is "not a directory", and not "not there" --------------------------------------------

# from tests/test_stores_p124.py: ENOTDIR, the look at a store's path that fails
MOMENTS = {   # just after this call of the run a part of the store's path is made no folder
    "before what it holds is read": (store, "sessions_on", removal.REFUSED),
    "before its lock is first tried": (store, "customer_holds", removal.REFUSED),
    "before its begun line": (removal, "who_at_machine", removal.FAILED),
    "before its accounts' names are read": (removal, "_counting", removal.FAILED),
    "before its removal": (store.Stores, "customer", removal.FAILED)}


@pytest.mark.parametrize("moment", sorted(MOMENTS))
def test_a_look_at_the_store_s_path_that_fails_is_said_in_words_and_the_run_is_closed(tmp_path, keys,  # noqa: F811
                                                                                      monkeypatch, moment):
    """R-1 (S-5): the customer's folder made a file under the run - the system's own word of the path is then neither a
    file nor "not there": the run ends in words, removes nothing, and its closing line stands wherever its begun line
    does; with the folder put back a run again ends done."""
    where = fx.sqlite_url(tmp_path)
    with store.open(where) as s:
        a = tenant_of(s, "Alpha organisation")
        own = fx.store_url(s, a)
    assert web.factor_key_make(os.path.join(keys, web.COUNTS_KEY))   # the counts' key: the names are looked for
    assert removal.detach(where, "alpha-organisation", said(), keys=keys) == removal.DONE
    folder = os.path.dirname(store._url(own).database)
    place, name, ends = MOMENTS[moment]
    real, done = getattr(place, name), []

    def then(*args, **kwargs):
        got = real(*args, **kwargs)
        if not done:
            os.rename(folder, folder + ".aside")
            with open(folder, "wb"):
                done.append(True)
        return got
    out = said()
    with monkeypatch.context() as m:
        m.setattr(place, name, then)
        ended = removal.destroy(where, "alpha-organisation", True, out, keys=keys, console_stopped=True)
    assert done and ended == ends, out.lines
    assert any("could not be looked at (NotADirectoryError)" in line for line in out.lines), out.lines
    assert os.path.isfile(os.path.join(folder + ".aside", store.STORE_FILE))   # nothing of it removed
    with store.open_acts(where) as s:
        acts = [r["what"] for r in s.installation_record(limit=store.BATCH_MOST) if ": destroy " in r["what"]]
        assert s._directory.customer_row(a)["state"] == store.DETACHED
    if ends == removal.FAILED:
        assert len(acts) == 2 and "destroy begun" in acts[0] and "destroy failed: at its store" in acts[1], acts
        assert "removed by this run: nothing" in acts[1]
    else:
        assert acts == [] and "nothing was changed" in out.lines[-1]
    os.unlink(folder)
    os.rename(folder + ".aside", folder)
    out = said()
    assert removal.destroy(where, "alpha-organisation", True, out, keys=keys, console_stopped=True) == removal.DONE, (
        out.lines)
    assert not os.path.lexists(folder)


# from tests/test_stores_p124.py: the same, under --store-gone
def test_a_look_that_fails_under_store_gone_is_never_read_as_nothing_there(tmp_path, keys, monkeypatch):  # noqa: F811
    """R-1 under --store-gone: at the act, a path that could not be looked at is not a store that is gone: the run fails
    before its row, in words, and its row is not written destroyed."""
    where = fx.sqlite_url(tmp_path)
    with store.open(where) as s:
        a = tenant_of(s, "Alpha organisation")
        path = store._url(fx.store_url(s, a)).database
    assert removal.detach(where, "alpha-organisation", said(), keys=keys) == removal.DONE
    os.unlink(path)
    folder, real, done = os.path.dirname(path), store.Stores.customer, []

    def then(*args, **kwargs):
        got = real(*args, **kwargs)
        if not done:
            os.rename(folder, folder + ".aside")
            with open(folder, "wb"):
                done.append(True)
        return got
    out = said()
    with monkeypatch.context() as m:
        m.setattr(store.Stores, "customer", then)
        assert removal.destroy(where, "alpha-organisation", True, out, keys=keys, console_stopped=True,
                               store_gone=True) == removal.FAILED
    assert done and "could not be looked at (NotADirectoryError)" in out.lines[-1], out.lines
    with store.open_acts(where) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED
        assert "destroy failed: at its store" in s.installation_record(limit=store.BATCH_MOST)[-1]["what"]


# --- a link's own text is read back as it was written ---------------------------------------------------------

# from tests/test_store_making_p145.py (ADR-0028 E-1): a link at the place of an installation's directory
def test_unless_made_reads_a_whole_store_of_an_older_form_through_a_link_and_a_making_is_refused_there(
        tmp_path, capsys):
    """As before C-5: "made already", whatever its form; without --unless-made the link is refused as it was."""
    (tmp_path / "elsewhere").mkdir()
    there, link = tmp_path / "elsewhere" / "raqib2.db", tmp_path / "raqib2.db"
    assert cli.main(INIT + ["--db", "sqlite:///" + str(there)]) == 0
    os.symlink(str(there), str(link))
    command = INIT + ["--db", "sqlite:///" + str(link)]
    capsys.readouterr()
    assert cli.main(command + ["--unless-made"]) == 0 and capsys.readouterr().out == MADE_ALREADY
    engine = store._engine("sqlite:///" + str(there))
    with engine.begin() as c:
        c.execute(store.update(store.DIRECTORY).values(version=store.DIRECTORY_VERSION - 1))
    engine.dispose()
    before = there.read_bytes()
    assert cli.main(command + ["--unless-made"]) == 0
    assert "the store is made already, of an older form" in capsys.readouterr().out
    assert cli.main(command) == 2 and "%s is a link: it is not read" % link in capsys.readouterr().err
    assert there.read_bytes() == before and os.readlink(str(link)) == str(there)


# --- a file held open is removed, and another made at its place -----------------------------------------------

# from tests/test_store_making_p145.py (ADR-0028 E-1): the first's directory, held open by its own run
def test_an_init_whose_place_another_took_shows_no_code_and_says_that_another_took_it(
        url, tmp_path, capsys, monkeypatch):
    """SHOULD 7: the other init runs whole: on SQLite it removes the first's file and makes its own there, and
    the library's word of it - a database that may only be read - was the first's only word."""
    command, printed = INIT + ["--db", url] + line_of(url, tmp_path, "alpha"), []

    def other():
        capsys.readouterr()
        with past_the_two_minutes(monkeypatch):
            assert cli.main(command) == 0
        printed.append(capsys.readouterr().out)
    done = beside(monkeypatch, "made_whole", other)
    assert cli.main(command) == 2 and done
    got = capsys.readouterr()
    assert got.out == "" and got.err == "raqib2 server init: refused: %s\n" % store.DIRECTORY_TAKEN, got
    assert "another took its place" in got.err and "none is shown" in got.err
    opened_by(url, ALPHA, printed[0])


# from tests/test_store_making_p145.py (ADR-0028 E-1): the first's store, held open by its own run - of the test
# there the one case that rests on it; the case where the other finishes it is there
@pytest.mark.parametrize("ends", ["removes it and makes its own"])
def test_an_adding_whose_place_another_took_by_removing_it_shows_no_code_and_says_so(
        url, tmp_path, capsys, monkeypatch, ends):
    """SHOULD 1: the first ended well and printed a code that the second's had replaced. By the removal too: on
    SQLite the first's file is removed with its folder, and the other's is under an id of its own."""
    adding_beside_another(url, tmp_path, capsys, monkeypatch, ends)
