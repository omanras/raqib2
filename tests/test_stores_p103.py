"""ADR-0023 decisions 7 and 8, Amendment B's B-5 (a) to (i), Amendment E's E-5 and E-7 (P10.3): a customer detached and
attached again, its whole store exported with a manifest, destroyed, and its key mended at the machine - each an
administrator's command on the product's own stores, its lines in both records, refused unless run as the directory's
owner. On SQLite and on each database RAQIB2_TEST_DATABASES names. None skips."""

import json
import os

import pytest
from cryptography.fernet import Fernet
from starlette.testclient import TestClient

import needs
import server_fixtures as fx
from raqib2 import __version__, cli
from raqib2.server import api, reading, removal, store, web, words
from test_server_web import clock  # noqa: F401 - the console's clock, replaced (a fixture)
from test_stores_p102 import PASSWORD, admin, tenant_of

AT = "2026-12-15T10:00:00.000Z"
SECRET = "s" * 43


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


@pytest.fixture
def keys(tmp_path_factory):
    """The installation's key folder, apart from the state (never inside it), 0700."""
    folder = tmp_path_factory.mktemp("keys")
    os.chmod(str(folder), 0o700)
    return str(folder)


@pytest.fixture
def out(tmp_path_factory):
    """A folder outside the installation's, for an export (F-7, S-5: never inside the state)."""
    return tmp_path_factory.mktemp("out")


def credential(s, tenant, word):
    """An endpoint of the tenant enrolled, its credential TENANT.ID.RANDOM."""
    token = store.digest_of("%s token" % word)
    s.token_add(tenant, token, fx.at(59, 59), 1, fx.at(32), ("%s-admin" % word, "a token"))
    id = store.digest_of("%s id" % word)[:32]
    s.enrol(tenant, token, "%s-endpoint.example" % word, "linux", fx.ENGINE_VERSION, id, store.digest_of(SECRET),
            fx.at(33), ("enrolment", "enrolled"))
    return "%s.%s.%s" % (tenant, id, SECRET)


def said():
    lines = []
    out = lambda line: lines.append(line)   # noqa: E731
    out.lines = lines
    return out


def own_record(s, tenant):
    row = s._directory.customer_row(tenant)
    own = s.act_store(row)
    try:
        return [r["what"] for r in own.record(tenant, limit=store.BATCH)]
    finally:
        own.close()


def roads(application, credential_, token, source):
    """The answers of the three roads for one customer: its sign-in, its ingest, its reading API."""
    c = TestClient(application, base_url="https://console.example", follow_redirects=False,
                   client=(source, 50000))
    signed = fx.signed_in(c, "alpha-admin@alpha-organisation", PASSWORD).status_code
    beat = c.post("/api/v1/beat", content=b"{}", headers={"authorization": "Bearer " + credential_})
    read = c.post(reading.PREFIX + "alarms", content="{}", headers={"authorization": "Bearer " + token,
                                                                    "content-type": "application/json"})
    return signed, beat.status_code, beat.text, read.status_code


def stranger_roads(application, source):
    c = TestClient(application, base_url="https://console.example", follow_redirects=False,
                   client=(source, 50000))
    signed = fx.signed_in(c, "alpha-admin@not-held", PASSWORD).status_code
    other = store.new_tenant_id()
    beat = c.post("/api/v1/beat", content=b"{}", headers={"authorization": "Bearer %s.%s.%s" % (
        other, store.digest_of("x")[:32], SECRET)})
    token, _id, _digest = reading.made_token(other)
    read = c.post(reading.PREFIX + "alarms", content="{}", headers={"authorization": "Bearer " + token,
                                                                    "content-type": "application/json"})
    return signed, beat.status_code, beat.text, read.status_code


# --- 1. store-detach and store-attach -----------------------------------------------------------------------------

def test_a_detached_customer_gets_the_one_refusal_on_sign_in_ingest_and_api_and_the_timer_skips_it(url, monkeypatch,
                                                                                                   keys):
    """E-7: detached, its sign-in, ingest and reading API are answered as a customer no directory names; a console that
    runs lets go of it at its timer's next pass; the timer's passes skip it without a finding; another is served."""
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 50)
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        admin(s, a, "alpha-admin")
        cred = credential(s, a, "alpha")
        token, _id = __import__("test_reading").made_token(s, a)
        application = web.app(s, origin="https://console.example")
        served = roads(application, cred, token, "192.0.2.11")
        first = stranger_roads(application, "192.0.2.14")
        assert served[0] == 303 and served[3] == 200 and served[1] != first[1]   # bound: its body judged, not refused
        out = said()
        assert removal.detach(url, "alpha-organisation", out, keys=keys) == removal.DONE
        assert any("detached" in line for line in out.lines)
        timer = api.Timer(s)
        timer.stores_tick(web.now())   # the timer's pass: let go
        assert a not in s.timer_tenants() and b in s.timer_tenants()
        detached = roads(application, cred, token, "192.0.2.12")
        stranger = stranger_roads(application, "192.0.2.13")
        assert detached[0] == stranger[0] == 403
        assert detached[1:3] == stranger[1:3] and detached[1] != 429   # the one answer, never "busy"
        assert detached[3] == stranger[3] != 200
        timer.tick()
        assert not [f for f in s.installation_findings() if f["tenant"] == a]   # skipped without a finding
        assert s._directory.customer_row(a)["state"] == store.DETACHED


def test_attach_is_only_of_a_detached_customer_whose_store_and_key_answer_the_directory(url, keys, tmp_path):
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        admin(s, a, "alpha-admin")
        web.app(s, factor_key=factor, keys=keys).console.seal_as([a, "x"], "alpha secret")   # its key made, kept
        kept = s.customer_key(a)
        assert kept is not None
    out = said()
    assert removal.attach(url, "alpha-organisation", out, keys=keys) == removal.REFUSED   # served: not detached
    assert "not detached" in out.lines[-1]
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    path = os.path.join(keys, a + web.KEY_SUFFIX)
    os.rename(path, path + ".aside")
    web.factor_key_make(path)   # another key in its place
    out = said()
    assert removal.attach(url, "alpha-organisation", out, keys=keys) == removal.REFUSED
    assert "not the one the directory names" in out.lines[-1]
    os.replace(path + ".aside", path)
    if store.kind(url) == "sqlite":   # its store not there: refused in words
        with store.open(url) as s:
            where = store._url(s.where(s._directory.customer_row(a))).database
        os.rename(where, where + ".aside")
        out = said()
        assert removal.attach(url, "alpha-organisation", out, keys=keys) == removal.REFUSED
        assert "does not answer the directory" in out.lines[-1]
        os.rename(where + ".aside", where)
    out = said()
    assert removal.attach(url, "alpha-organisation", out, keys=keys) == removal.DONE
    with store.open(url) as s:
        assert s._directory.customer_row(a)["state"] == store.SERVING and s.account(a, "alpha-admin") is not None
        mine = own_record(s, a)
        for act in ("detach begun", "detach done", "attach begun", "attach done"):
            assert any(act in w for w in mine), act


# --- 2. store-export ----------------------------------------------------------------------------------------------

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


def test_a_detached_sqlite_store_s_digest_is_said_before_and_after_and_a_change_refuses_the_export(tmp_path,
                                                                                                    monkeypatch, out):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = fx.fill(s, tmp_path, "alpha")
        mark = s.tenant(a["tenant"])["suffix"]
    assert removal.detach(url, mark, said()) == removal.DONE
    to = out / "alpha-export.db"
    assert removal.export(url, mark, "sqlite:///" + str(to), said()) == removal.DONE
    manifest = removal.manifest_of(str(to))
    both = manifest["source_sha256"]
    assert both["before"] == both["after"] and len(both["before"]) == 64
    real, calls = removal.file_digest, []

    def changing(path):
        calls.append(path)
        return real(path) if len(calls) != 2 else "0" * 64   # the store's file read after: changed
    monkeypatch.setattr(removal, "file_digest", changing)
    again = out / "again.db"
    out = said()
    assert removal.export(url, mark, "sqlite:///" + str(again), out) == removal.FAILED   # its lines were written
    assert "changed while it was read" in out.lines[-1] and not again.exists()
    assert not os.path.exists(str(again) + removal.MANIFEST_END)


def test_the_export_opens_the_store_for_reading_alone(url, tmp_path):
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        where = s.where(s._directory.customer_row(a))
    held = store.open_customer_held(where, a)
    try:
        with pytest.raises(store.StoreError):
            held.record_add(a, "who", "nothing", AT)
        with pytest.raises(store.DBAPIError, match="(?i)read-?only"):   # F-11: the refusal of a read-only opening
            with held._engine.connect() as c:
                c.exec_driver_sql("CREATE TABLE raqib2_written (a INTEGER)")
                c.commit()
    finally:
        held.close()


# --- 3. store-destroy ---------------------------------------------------------------------------------------------

def test_destroy_is_only_of_a_detached_customer_and_says_deleted_not_sanitised(url, keys, monkeypatch):
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a, b = tenant_of(s, "Alpha organisation"), tenant_of(s, "Beta organisation")
        admin(s, a, "alpha-admin")
        web.app(s, factor_key=factor, keys=keys).console.seal_as([a, "x"], "alpha secret")
        where = s.where(s._directory.customer_row(a))
    out = said()
    assert removal.destroy(url, "alpha-organisation", True, out, keys=keys) == removal.REFUSED   # served
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    out = said()
    assert removal.destroy(url, "alpha-organisation", True, out, keys=keys) == removal.REFUSED   # within a minute
    assert "let go of its store" in out.lines[-1]   # F-5: no console's word yet
    out = said()
    assert removal.destroy(url, "alpha-organisation", False, out, keys=keys, console_stopped=True) == removal.REFUSED
    assert any("deleted, not sanitised" in line for line in out.lines)
    written = []
    real = store.CustomerStore.record_add

    def kept(self, *args, **kw):
        written.append(args[2] if len(args) > 2 else kw.get("what"))
        return real(self, *args, **kw)
    monkeypatch.setattr(store.CustomerStore, "record_add", kept)
    out = said()
    assert removal.destroy(url, "alpha-organisation", True, out, keys=keys, console_stopped=True) == removal.DONE
    text = "\n".join(out.lines)
    for words_ in ("deleted, not sanitised", "not a cryptographic erase", "issues no certificate",
                   "every backup made before"):
        assert words_ in text
    assert any("destroy begun" in w for w in written)   # its own record's line, before its store left
    assert not os.path.exists(os.path.join(keys, a + web.KEY_SUFFIX))
    if store.kind(where) == "sqlite":
        assert not os.path.exists(os.path.dirname(store._url(where).database))
    else:
        assert fx.held_tables(where) == []
    with store.open(url) as s:
        row = s._directory.customer_row(a)
        assert row["state"] == store.DESTROYED and row["name"] == "" and row["store"] == "" and row["why"] == (
            row["made"][:10]) and row["suffix"] == "-" + a
        assert s.customer_key(a) is None and s.tenant_signing("alpha-organisation") is None
        line = [r["what"] for r in s.installation_record()][-1]
        for part in ("alpha-organisation", a, "deleted, not sanitised", "raqib2 %s" % __version__,
                     "of the kind %s" % store.kind(where), "its key's file", " at 20", "--console-stopped"):
            assert part in line, part
        assert s.provider_tenants() == [b]   # a destroyed customer is walked by none
        assert s.tenant(a) is None and s.account(a, "alpha-admin") is None   # the one refusal: as one never named


def test_a_destroyed_customer_s_roads_get_the_one_refusal(url, keys, monkeypatch):
    monkeypatch.setattr(web, "FREE_ATTEMPTS", 50)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        tenant_of(s, "Beta organisation")
        admin(s, a, "alpha-admin")
        cred = credential(s, a, "alpha")
        token, _id = __import__("test_reading").made_token(s, a)
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys, console_stopped=True) == removal.DONE
    with store.open(url) as s:
        application = web.app(s, origin="https://console.example")
        gone = roads(application, cred, token, "192.0.2.21")
        stranger = stranger_roads(application, "192.0.2.22")
        assert gone[0] == stranger[0] == 403 and gone[1:3] == stranger[1:3] and gone[3] == stranger[3]


# --- 4. customer-key (E-5) ----------------------------------------------------------------------------------------

def sealed_by(factor, owner, value):
    return Fernet(factor).encrypt(json.dumps([owner, value]).encode("utf-8")).decode("ascii")


def test_customer_key_reseals_from_a_key_given_and_refuses_one_that_opens_none(url, keys, tmp_path):
    factor = Fernet.generate_key()
    factor_file = tmp_path / "factor.key"
    factor_file.write_bytes(factor + b"\n")
    os.chmod(str(factor_file), 0o600)
    wrong = tmp_path / "wrong.key"
    wrong.write_bytes(Fernet.generate_key() + b"\n")
    os.chmod(str(wrong), 0o600)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        admin(s, a, "alpha-admin")
    value = sealed_by(factor, [a, "alpha-admin"], "ALPHAKEYBASE32")   # sealed by the factor key before, no key of its own
    fx.tamper(url, lambda st: st.update(st.ACCOUNTS).where(st.ACCOUNTS.c.tenant == a).values(factor_key=value))
    with store.open(url) as s:
        web.app(s, factor_key=factor, keys=keys)   # the start: a key finding, sealed no key
        assert [f["why"] for f in s.installation_findings() if f["tenant"] == a] == ["sealed no key f1"]
    out = said()
    assert removal.customer_key(url, "alpha-organisation", keys, reseal_from=str(wrong), say=out) == removal.REFUSED
    assert "opens none" in out.lines[-1] and not os.path.exists(os.path.join(keys, a + web.KEY_SUFFIX))
    out = said()
    assert removal.customer_key(url, "alpha-organisation", keys, reseal_from=str(factor_file), say=out) == removal.DONE
    assert any("its finding is ended" in line for line in out.lines)
    assert not any(factor.decode("ascii") in line for line in out.lines)   # no key is printed
    with store.open(url) as s:
        assert [f for f in s.installation_findings() if f["tenant"] == a] == []
        held = s.account(a, "alpha-admin")["factor_key"]
        assert held != value
        console = web.app(s, factor_key=factor, keys=keys).console
        assert console.unseal_as([a, "alpha-admin"], held) == "ALPHAKEYBASE32"
        assert any("resealed" in w and "done" in w for w in own_record(s, a))
        assert any("resealed" in r["what"] for r in s.installation_record())


def test_customer_key_clear_sets_empty_what_its_key_cannot_open_and_ends_the_account_s_sessions(url, keys):
    factor = Fernet.generate_key()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        admin(s, a, "alpha-admin")
        web.app(s, factor_key=factor, keys=keys).console.seal_as([a, "x"], "alpha secret")   # its key made
        s.session_add(a, store.digest_of("session"), "alpha-admin", "f" * 43, AT, fx.at(0), fx.at(0))
    value = sealed_by(Fernet.generate_key(), [a, "alpha-admin"], "LOST")   # sealed by a key nobody holds now
    fx.tamper(url, lambda st: st.update(st.ACCOUNTS).where(st.ACCOUNTS.c.tenant == a).values(factor_key=value))
    with store.open(url) as s:
        web.app(s, factor_key=factor, keys=keys)
        assert [f["why"] for f in s.installation_findings() if f["tenant"] == a] == ["key unopened f1"]
    out = said()
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, say=out) == removal.REFUSED   # no flag
    assert "would set empty 1 of the kind" in out.lines[-1]
    out = said()
    assert removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=out) == removal.DONE
    with store.open(url) as s:
        held = s.account(a, "alpha-admin")
        assert held["factor_key"] is None and held["factor_pending"] is None   # enrolled again
        assert s.session(a, store.digest_of("session")) is None   # never left signed in by it
        assert [f for f in s.installation_findings() if f["tenant"] == a] == []
        assert any("cleared done" in w for w in own_record(s, a))


# --- 5. the acts' rules: the owner, the lines, the master page -----------------------------------------------------

@needs.owners
def test_every_act_is_refused_unless_run_as_the_directory_s_owner(tmp_path, monkeypatch, keys):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
    me = os.geteuid()
    monkeypatch.setattr(os, "geteuid", lambda: me + 1)
    for act in (lambda out: removal.detach(url, "alpha-organisation", out),
                lambda out: removal.attach(url, "alpha-organisation", out),
                lambda out: removal.export(url, "alpha-organisation", "sqlite:///" + str(keys) + ".x.db", out),
                lambda out: removal.destroy(url, "alpha-organisation", True, out),
                lambda out: removal.customer_key(url, "alpha-organisation", keys, clear=True, undone=True, say=out)):
        out = said()
        assert act(out) == removal.REFUSED
        assert "directory's owner" in out.lines[-1] or "service's user's own" in out.lines[-1]
    assert not os.path.exists(str(keys) + ".x.db")
    monkeypatch.setattr(os, "geteuid", lambda: me)
    assert removal.owner_problem("postgresql+psycopg://db.example/raqib2", None) is not None   # a server: --keys


def test_the_commands_are_at_the_machine_and_each_act_s_lines_are_in_both_records(tmp_path, capsys, keys, out):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        b = tenant_of(s, "Beta organisation")
    assert cli.main(["server", "store-detach", "--db", url, "--organisation", "alpha-organisation"]) == 0
    assert cli.main(["server", "store-export", "--db", url, "--organisation", "alpha-organisation", "--to",
                     "sqlite:///" + str(out / "e.db")]) == 0
    assert cli.main(["server", "store-attach", "--db", url, "--organisation", "alpha-organisation"]) == 0
    out = capsys.readouterr().out
    assert "is detached" in out and "served again" in out and "SHA-256" in out
    assert "beta-organisation" not in out and b not in out   # D-2: one customer's act names no other
    with store.open(url) as s:
        mine = own_record(s, a)
        theirs = own_record(s, b)
        lines = [r["what"] for r in s.installation_record()]
    for act in ("detach begun", "detach done", "export begun", "export done", "attach begun", "attach done"):
        assert any(act in w for w in mine), act
        assert any(act in w and a in w for w in lines), act
    assert not any("detach" in w or "export" in w for w in theirs)


def test_the_master_page_shows_detached_and_destroyed_and_acts_on_neither(url, clock, capsys, keys):
    from test_server_provider import provider_installation
    from test_server_web import escaped
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        beta = tenant_of(s, "Beta organisation")
        gamma = tenant_of(s, "Gamma organisation")
        assert removal.detach(url, "beta-organisation", said(), keys=keys) == removal.DONE
        assert removal.detach(url, "gamma-organisation", said(), keys=keys) == removal.DONE
        api.Timer(s).stores_tick(web.now())   # the console lets go, and says so (F-5)
        assert removal.destroy(url, "gamma-organisation", True, said(), keys=keys) == removal.DONE
        api.Timer(s).stores_tick(web.now())
        page = op.get("/provider")
        assert page.status_code == 200
        why = s._directory.customer_row(beta)["why"]
        assert fx.told(words.customer_detached, store.detached_at(why), store.let_go_at(why)) in page.text
        assert escaped(words.customer_destroyed(s._directory.customer_row(gamma)["why"])) in page.text   # apart
        for tenant in (beta, gamma):
            assert 'name="tenant" value="%s"' % tenant not in page.text   # no act offered
            form = fx.FORM.search(op.get("/provider").text).group(1)
            refused = op.post("/provider", data={"form": form, "act": "enter", "role": "auditor", "tenant": tenant})
            assert refused.status_code == 409 and escaped(words.CUSTOMER_REMOVED) in refused.text
    finally:
        s.close()


def test_a_copy_refuses_an_installation_with_a_detached_customer_and_carries_no_destroyed_row(tmp_path, keys):
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
        tenant_of(s, "Beta organisation")
    assert removal.detach(url, "alpha-organisation", said()) == removal.DONE
    out = said()
    assert __import__("raqib2.server.copy", fromlist=["copy"]).copy(
        url, fx.sqlite_url(tmp_path, "copy.db"), say=out) == 2
    assert "detached" in out.lines[-1]
    assert removal.destroy(url, "alpha-organisation", True, said(), console_stopped=True) == removal.DONE
    out = said()
    assert __import__("raqib2.server.copy", fromlist=["copy"]).copy(
        url, fx.sqlite_url(tmp_path, "copy2.db"), say=out) == 0
    assert any("destroyed" in line for line in out.lines)


# --- 6. README, the installer's and the uninstaller's words ---------------------------------------------------------

def test_readme_and_the_scripts_say_detached_handed_over_destroyed_and_claim_no_conformance():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "README.md"), encoding="utf-8") as handle:
        readme = handle.read()
    flat = " ".join(readme.split())
    for said in ("**Detached**", "**Handed over**", "**Destroyed**", "deleted, not sanitised",
                 "issues no certificate of sanitisation", "not a cryptographic erase", "Detached does NOT mean moved",
                 "Handed over does NOT mean removed", "a logical copy in NIST SP 800-86's sense, not an image",
                 "NIST SP 800-88 Rev. 2", "conformance to neither, nor to any standard, is claimed",
                 "neither is quoted", "store-attach", "customer-key", "B-5 i"):
        assert said in flat, said
    for claim in ("conforms to", "compliant with", "complies with", "in conformance with", "certified"):
        assert claim not in flat.lower(), claim
    with open(os.path.join(root, "packaging", "linux", "install-server.sh"), encoding="utf-8") as handle:
        installer = handle.read()
    assert "store-detach, store-export" in installer and "deleted, not sanitised" in installer
    with open(os.path.join(root, "packaging", "linux", "uninstall.sh"), encoding="utf-8") as handle:
        uninstaller = handle.read()
    assert uninstaller.count("deleted, not sanitised") == 2 and "a detached customer's among them" in uninstaller
