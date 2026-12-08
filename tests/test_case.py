"""ADR-0017 (P5.2): investigation, second - a case and its export with a manifest of hashes; the verifier. On SQLite
and on each database RAQIB2_TEST_DATABASES names; none skips. Two tenants hold the same names, rules, order numbers
and cases (decision 8). A test of the verifier's refusals uses plain wrong archives: a file changed, a name missing, a
name outside the archive's own folder written as a plain string."""

import ast
import hashlib
import io
import json
import os
import random
import re
import subprocess
import sys
import zipfile

import pytest
from raqib import event

import server_fixtures as fx
from raqib2 import cli, verify
from raqib2.server import case, proof, store, web, words
from test_investigation import console, organisation, recorded, searched, when
from test_server_provider import code_now, provider_installation
from test_server_web import (PASSWORD, add_account, client, clock, escaped, fast_digests,  # noqa: F401
                             form_of, sign_in)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def sent(s, tmp_path, tenant, word, endpoint="same-endpoint.example"):
    """A run the engine wrote, sent by the agent's run of sending: its findings kept whole, its starts counted alone,
    so that a run's count, chain value and kept lines are what an endpoint's own file proves. Returns the file."""
    s.endpoint_heard(tenant, endpoint, fx.ENGINE_VERSION, "p-1", [], when(0))
    path = tmp_path / ("%s-sent.jsonl" % word)
    lines = fx.engine_lines(path, "same-run", "same-host.example", 60.0, [
        ("watch", when(1), None),
        ("finding", when(2), {"summary": "Same Words in a summary", "path": "/srv/same", "rule": "SAME-RULE",
                              "image": "same-program", "attack": ["T1059.001"]}),
        ("watch", when(3), None),
        ("finding", when(4), {"summary": "other words", "path": "/srv/same", "rule": "OTHER-RULE"})])
    for i, line in enumerate(lines):
        s.take_run(tenant, endpoint, "same-sending", i, line, when(10 + i))
    return path


def filled_case(s, tmp_path, tenant, word, who="same-admin"):
    """A tenant's case 1, of the same name in every tenant: its kept lines, a finding of the server's own, its run,
    and a note."""
    path = sent(s, tmp_path, tenant, word)
    s.gap_add(tenant, "same-endpoint.example", "%s gap detail" % word, when(20))
    number = s.case_make(tenant, "Same case", when(30), who, lambda n: words.record_case_made(n, "Same case"))
    kept = [e["seq"] for e in s.events(tenant)]
    s.case_add(tenant, number, when(31), who, lambda g: words.record_case_added(number, "Same case", g), lines=kept,
               findings=[f["seq"] for f in s.findings(tenant) if f["kind"] == store.GAP],
               runs=[("same-endpoint.example", "same-sending")])
    s.case_note(tenant, number, "%s note\nof two lines" % word, when(32), who,
                lambda n, d: words.record_case_noted(number, "Same case", n, d))
    return number, path, kept


def files_of(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    return {i.filename.partition("/")[2]: z.read(i) for i in z.infolist()}, z.infolist()


# --- decision 1 and 12: the store's eighth form, a case's acts, the findings' own check --------------------------

def test_the_eighth_form_keys_every_table_of_a_case_by_tenant_first_and_is_copied():
    for table in (store.CASES, store.CASE_ITEMS, store.CASE_NOTES, store.CASE_ACTS):
        assert [c.name for c in table.primary_key.columns][0] == "tenant", table.name
        name = [k for k, v in store.TABLES.items() if v is table][0]
        assert name in store.ORDER and name in store.SMALL and name in store.KEYS
    assert store.VERSION == 8 and 7 in store.STEPS
    assert store.CASE_LINES_MOST == 2000 and store.CASE_FINDINGS_MOST == 2000 and store.CASE_RUNS_MOST == 500
    assert store.CASE_BYTES_MOST == 48 * 1024 * 1024 and store.CASE_EXPORTED in store.FINDING_KINDS


def test_a_store_of_the_seventh_form_is_moved_forward_and_nothing_held_changes(url, tmp_path):
    with store.open(url) as s:
        a = organisation(s, tmp_path, "alpha")
        before = fx.everything(s, a["tenant"])
    made = store._engine(url)
    with made.begin() as c:
        for table in (store.CASE_ACTS, store.CASE_NOTES, store.CASE_ITEMS, store.CASES):
            table.drop(c)
        c.execute(store.update(store.SCHEMA).values(version=7))
    made.dispose()
    with pytest.raises(store.Older):
        store.open_source(url)
    with store.open(url) as s:
        assert s.version == 8 and s.cases(a["tenant"]) == []
        after = fx.everything(s, a["tenant"])
        assert {k: v for k, v in after.items() if k not in ("counts", "rows")} == {
            k: v for k, v in before.items() if k not in ("counts", "rows")}


def test_a_case_is_made_added_to_noted_closed_and_made_anew_each_act_one_line_of_the_record(url, tmp_path):
    with store.open(url) as s:
        tenant = organisation(s, tmp_path, "alpha")["tenant"]
        s.gap_add(tenant, "same-endpoint.example", "same gap detail", when(20))
        held = len(s.record(tenant))
        number = s.case_make(tenant, "A case", when(30), "who", lambda n: "made %d" % n)
        assert number == 1 and s.case(tenant, 1)["state"] == store.CASE_OPEN
        got = s.case_add(tenant, 1, when(31), "who", lambda g: "added", lines=[1, 2, 2], findings=[1])
        assert got == {"lines": 2, "findings": 1, "runs": 0, "again": 0, "size": sum(
            len(e["line"]) for e in s.events(tenant, limit=2))}
        again = s.case_add(tenant, 1, when(31), "who", lambda g: "added again", lines=[1, 3])
        assert again["lines"] == 1 and again["again"] == 1   # a thing added twice is one item
        assert s.case_add(tenant, 1, when(31), "who", lambda g: "nothing", lines=[1]) == {
            "lines": 0, "findings": 0, "runs": 0, "again": 1, "size": 0}   # nothing added: nothing written
        for wrong in ({"lines": [99]}, {"findings": [99]}, {"runs": [("same-endpoint.example", "no-such-run")]},
                      {"runs": [("no-such.example", "x")]}):
            with pytest.raises(store.Unknown, match="not held"):
                s.case_add(tenant, 1, when(31), "who", lambda g: "x", **wrong)
        assert s.case_note(tenant, 1, "a note\n\tof lines", when(32), "who", lambda n, d: "noted %d %s" % (n, d)) == 1
        for text in ("", "x" * (store.NOTE_MOST + 1), "a" + chr(7)):
            with pytest.raises(store.StoreError, match="note:"):
                s.case_note(tenant, 1, text, when(32), "who", lambda n, d: "x")
        with pytest.raises(store.StoreError, match="only from a closed one"):
            s.case_anew(tenant, 1, "anew", when(33), "who", lambda n: "x")
        s.case_close(tenant, 1, when(33), "who", "closed")
        for act in (lambda: s.case_add(tenant, 1, when(34), "who", lambda g: "x", lines=[4]),
                    lambda: s.case_note(tenant, 1, "late", when(34), "who", lambda n, d: "x"),
                    lambda: s.case_close(tenant, 1, when(34), "who", "x")):
            with pytest.raises(store.Closed):
                act()
        assert s.case_anew(tenant, 1, "A case again", when(35), "who", lambda n: "anew %d" % n) == 2
        new = s.case(tenant, 2)
        assert new["source"] == 1 and new["state"] == store.CASE_OPEN and (new["lines"], new["findings"]) == (3, 1)
        assert [r["seq"] for r in s.case_part(tenant, 2, "lines")] == [1, 2, 3] and s.case_part(tenant, 2, "notes") == []
        assert [r["what"] for r in s.record(tenant)][held:] == [
            "made 1", "added", "added again", "noted 1 %s" % hashlib.sha256(b"a note\n\tof lines").hexdigest(),
            "closed", "anew 2"]
        acts = s.case_part(tenant, 1, "acts")
        assert [a["kind"] for a in acts] == ["made", "added", "added", "noted", "closed", "made anew"]
        assert [r["seq"] for r in s.case_part(tenant, 1, "record")] == [a["record_seq"] for a in acts]
        assert [a["kind"] for a in s.case_part(tenant, 2, "acts")] == ["made from"]
        assert s.record_check(tenant) == []
        for name in ("", "x" * (store.NAME + 1), "a" + chr(10) + "b"):
            with pytest.raises(store.StoreError, match="name:"):
                s.case_make(tenant, name, when(36), "who", lambda n: "x")
        assert not hasattr(store.Store, "case_delete") and [c["number"] for c in s.cases(tenant)] == [2, 1]


def test_an_adding_past_a_bound_is_refused_whole_naming_the_bound(url, tmp_path, monkeypatch):
    with store.open(url) as s:
        tenant = organisation(s, tmp_path, "alpha")["tenant"]
        s.case_make(tenant, "A case", when(30), "who", lambda n: "made")
        for what, bound, given in (("lines", "CASE_LINES_MOST", {"lines": [1, 2, 3]}),
                                   ("size", "CASE_BYTES_MOST", {"lines": [1, 2]})):
            monkeypatch.setattr(store, bound, 2 if what == "lines" else 10)
            with pytest.raises(store.Bound) as refused:
                s.case_add(tenant, 1, when(31), "who", lambda g: "x", **given)
            assert (refused.value.what, refused.value.most) == (what, 2 if what == "lines" else 10)
            assert s.case(tenant, 1)["lines"] == 0 and s.case_part(tenant, 1, "lines") == []   # nothing added
            monkeypatch.undo()
        with pytest.raises(store.StoreError, match="at most"):
            s.case_add(tenant, 1, when(31), "who", lambda g: "x", lines=list(range(1, store.CASE_ADD_MOST + 2)))


def test_the_store_checks_its_own_findings_chain_over_a_range_as_it_checks_the_record(url, tmp_path):
    with store.open(url) as s:
        tenant = organisation(s, tmp_path, "alpha")["tenant"]
        for minute in range(20, 26):
            s.gap_add(tenant, "same-endpoint.example", "gap %d" % minute, when(minute))
        assert s.findings_check(tenant) == [] and s.findings_check(tenant, after=2, limit=3) == []
        fx.tamper(url, lambda st: st.update(st.FINDINGS).where(st.FINDINGS.c.tenant == tenant,
                                                               st.FINDINGS.c.seq == 4).values(detail="changed"))
        assert s.findings_check(tenant) == ["finding 4: its line is not its row's"]
        assert s.findings_check(tenant, after=4) == [] and s.findings_check(tenant, after=1, limit=2) == []
        fx.tamper(url, lambda st: st.update(st.FINDINGS).where(st.FINDINGS.c.tenant == tenant,
                                                               st.FINDINGS.c.seq == 5).values(prev="ab" * 32))
        assert "finding 5: its prev is not the digest of the finding before it" in s.findings_check(tenant)
        assert s.findings_check(tenant, after=99) == ["finding 99: not there"]


# --- decisions 3 to 10: the export ---------------------------------------------------------------------------------

def test_the_export_holds_each_file_named_by_its_manifest_in_the_common_form(url, tmp_path):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Same organisation", when(0))
        number, _path, kept = filled_case(s, tmp_path, tenant, "alpha")
        s.take(tenant, "same-endpoint.example", "not ascii: ".encode("ascii") + bytes([0xd9, 0x85, 0xff]), when(25))
        s.take_run(tenant, "same-endpoint.example", "r-digest", 0, None, when(26), counted={
            "sha256": "ab" * 32, "prev": "cd" * 32, "host": "same-host.example", "run": "x", "n": 4})
        extra = [e["seq"] for e in s.events(tenant)][-2:]
        s.case_add(tenant, number, when(33), "who", lambda g: "added", lines=extra)
        got = case.made(s, tenant, number, "same-admin", when(40))
    files, infos = files_of(got["data"])
    assert sorted(files) == [i.filename.partition("/")[2] for i in infos]   # names sorted
    assert {i.filename.partition("/")[0] for i in infos} == {"raqib2-case-1"}
    assert all(i.compress_type == zipfile.ZIP_STORED and i.date_time == case.DATE and i.create_system == case.SYSTEM
               and i.external_attr == case.MODE and i.extra == b"" and i.comment == b"" for i in infos)
    manifest = files.pop(case.MANIFEST)
    assert got["manifest"] == hashlib.sha256(manifest).hexdigest()
    listed = [line.split("  ", 1) for line in manifest.decode("ascii").splitlines()]
    assert [n for _d, n in listed] == sorted(files) and all(hashlib.sha256(files[n]).hexdigest() == d
                                                            for d, n in listed)
    with store.open(url) as s:
        for e in s.events(tenant):
            assert files[case.LINE_FILE % e["seq"]] == e["line"]   # byte for byte, the line's end aside
    rows = [json.loads(x) for x in files[case.LINES].splitlines()]
    assert [r["whole"] for r in rows] == [True] * (len(rows) - 1) + [False] and rows[-1]["said"] == (
        words.ARCHIVE_LINE_DIGEST_ONLY)
    runs = [json.loads(x) for x in files[case.RUNS].splitlines()]
    assert runs[0]["count"] == 4 and runs[0]["whole"] == 2 and runs[0]["counted"] == 2 and runs[0]["chain"]
    exported = json.loads(files[case.EXPORT])
    assert exported["state"] == "open" and exported["final"] is False and exported["export"] == 1
    assert exported["heads"]["record"]["seq"] == 4 and exported["findings_chain"]["check"] == []
    about = files[case.ABOUT].decode("ascii")
    for said in words.ARCHIVE_HOLDS_NOT + words.ARCHIVE_CAN + words.ARCHIVE_CANNOT + (
            words.ARCHIVE_NOT_SIGNED, words.ARCHIVE_CHAIN_RULE):
        assert said in about, said
    notes = json.loads(files[case.CASE])["notes"]
    assert notes[0]["text"] == "alpha note\nof two lines" and notes[0]["sha256"] == hashlib.sha256(
        b"alpha note\nof two lines").hexdigest()
    assert all(isinstance(v, bytes) for v in files.values()) and all(
        v.isascii() for n, v in files.items() if not n.startswith("lines/"))


def test_the_same_case_exported_twice_gives_the_same_bytes_but_in_the_two_files_that_must_differ(url, tmp_path):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Same organisation", when(0))
        number, _path, _kept = filled_case(s, tmp_path, tenant, "alpha")
        first = case.made(s, tenant, number, "same-admin", when(40))
        s.case_exported(tenant, number, first["export"], when(40), "same-admin", "exported", "detail",
                        first["manifest"], first["size"])
        second = case.made(s, tenant, number, "other-admin", when(41))
    one, two = files_of(first["data"])[0], files_of(second["data"])[0]
    assert set(one) == set(two)
    assert sorted(n for n in one if one[n] != two[n]) == sorted(case.DIFFER)
    assert json.loads(two[case.EXPORT])["export"] == 2 and b"exported" in two[case.RECORD]


def test_an_export_at_its_bounds_gives_nothing_and_a_chain_past_its_own_is_left_out_and_said(url, tmp_path,
                                                                                             monkeypatch):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Same organisation", when(0))
        number, _path, _kept = filled_case(s, tmp_path, tenant, "alpha")
        with pytest.raises(case.Past) as past:
            case.made(s, tenant, number, "who", when(40), most=1000)
        assert (past.value.what, past.value.most) == ("size", 1000)
        for k in range(30):   # every read bounded: notes past the archive's bound end the reading, in its words
            s.case_note(tenant, number, "n" * 3000, when(33), "who", lambda n, d: "noted")
        read = []
        real = s.case_part
        s.case_part = lambda *a, **k: (read.append(a[2]), real(*a, **k))[1]
        try:
            with pytest.raises(case.Past) as past:
                case.made(s, tenant, number, "who", when(40), most=40000)
        finally:
            del s.case_part
        assert past.value.what == "size" and read[-1] == "notes"   # ended in the reading of the notes
        ticks = iter(range(0, 10 ** 6, 100))
        with pytest.raises(case.Past) as past:
            case.made(s, tenant, number, "who", when(40), clock=lambda: next(ticks))
        assert (past.value.what, past.value.most) == ("time", case.SECONDS_MOST)
        s.gap_add(tenant, "same-endpoint.example", "another gap", when(21))
        s.case_add(tenant, number, when(33), "who", lambda g: "added", findings=[2])
        monkeypatch.setattr(store, "FINDINGS_RANGE_MOST", 1)
        files = files_of(case.made(s, tenant, number, "who", when(40))["data"])[0]
        assert case.CHAIN not in files
        assert json.loads(files[case.EXPORT])["findings_chain"]["left_out"] == words.archive_chain_left_out(2, 1)
        with pytest.raises(store.Unknown):
            case.made(s, tenant, 99, "who", when(40))


def test_the_archive_is_made_in_memory_and_never_on_the_server_s_disk():
    """Decision 6: case.py opens no file and names no folder; its archive is written into memory alone."""
    with open(case.__file__, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {
        n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert "open" not in names and not imported & {"os", "tempfile", "shutil", "pathlib"}
    calls = [ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func) ==
             "zipfile.ZipFile"]
    assert calls == ["zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_STORED, allowZip64=False)"]
    assert "buffer = io.BytesIO()" in ast.unparse(tree)


# --- decision 8: one tenant -----------------------------------------------------------------------------------------

def test_two_tenants_of_the_same_names_rules_order_numbers_and_cases_each_export_their_own_alone(url, tmp_path):
    with store.open(url) as s:
        tenants = {}
        for word in ("alpha", "beta"):
            tenant = store.new_tenant_id()
            s.tenant_add(tenant, "Same organisation %s" % word, when(0))
            tenants[word] = (tenant, filled_case(s, tmp_path, tenant, word))
        (a, (na, _pa, ka)), (b, (nb, _pb, kb)) = tenants["alpha"], tenants["beta"]
        assert na == nb == 1 and ka == kb   # the same numbers of cases and of lines
        got = {word: case.made(s, t, 1, "same-admin", when(40)) for word, (t, _x) in tenants.items()}
        for word, other in (("alpha", "beta"), ("beta", "alpha")):
            text = repr(files_of(got[word]["data"])[0])
            mine, theirs = tenants[word][0], tenants[other][0]
            assert mine in text and theirs not in text
            assert "%s gap detail" % word in text and "%s gap detail" % other not in text
            assert "%s note" % word in text and "%s note" % other not in text
            assert "organisation %s" % other not in text
        assert s.case_part(b, 1, "lines") != [] and [r["seq"] for r in s.case_part(b, 1, "lines")] == kb


# --- decision 11: the verifier ----------------------------------------------------------------------------------------

def test_the_verifier_s_derivations_are_the_store_s_and_the_engine_s():
    rng = random.Random(17)
    for _ in range(200):
        raw = bytes(rng.randrange(256) for _ in range(rng.randrange(40)))
        assert verify.digest(raw) == event.digest(raw) and verify.bare(raw) == event.bare(raw)
        value = rng.choice([store.CHAIN_FIRST, "ab" * 32])
        assert verify.chain_value(value, event.digest(raw)) == store.chain_value(value, event.digest(raw))
        said = {"tenant": "ab" * 16, "n": rng.randrange(1, 9), "at": when(rng.randrange(60)), "what": raw.hex(),
                "detail": "%r" % raw}
        assert verify.line(verify.chained(said, "first")) == event.line(event.chained(said, "first"))
    assert verify.FIRST == event.FIRST == store.CHAIN_FIRST
    text = b"one\ntwo\r\nthree\npart"
    assert list(verify.lines_of(io.BytesIO(text))) == list(proof.lines_of(io.BytesIO(text)))
    assert verify.ARCHIVE_MOST == case.ARCHIVE_MOST and verify.MANIFEST == case.MANIFEST
    assert verify.LINE_FILE == case.LINE_FILE and verify.ENTRIES_MOST >= store.CASE_LINES_MOST + 10


def test_the_verifier_is_the_standard_library_alone_outside_the_server():
    with open(verify.__file__, encoding="ascii") as handle:
        tree = ast.parse(handle.read())
    names = {a.name.partition(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {
        n.module.partition(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert names and all(name in sys.stdlib_module_names for name in names), names
    assert not verify.__file__.startswith(os.path.join(ROOT, "raqib2", "server"))
    done = subprocess.run([sys.executable, "-I", "-S", "-c", "import sys; sys.path.insert(0, %r); "
                           "from raqib2 import verify; print(sorted(m for m in sys.modules if m.startswith("
                           "('raqib', 'sqlalchemy', 'starlette'))))" % ROOT], capture_output=True, text=True,
                          timeout=300)
    assert done.stdout.strip() == "['raqib2', 'raqib2.verify']", done.stderr


def archive_at(s, tmp_path, tenant, number, name="case.zip"):
    got = case.made(s, tenant, number, "same-admin", when(40))
    path = tmp_path / name
    path.write_bytes(got["data"])
    return path, got


def rewritten(path, out, change):
    """A plain wrong archive: the archive's entries written again, each as change(name, bytes) gives it - (name,
    bytes), or None: left out - stored as the console stores them."""
    with zipfile.ZipFile(path) as z:
        entries = [(i.filename, z.read(i)) for i in z.infolist()]
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as z:
        for name, data in entries:
            got = change(name, data)
            if got is not None:
                z.writestr(zipfile.ZipInfo(got[0], date_time=case.DATE), got[1])
    return out


def test_the_verifier_agrees_with_an_archive_and_the_endpoint_s_own_file_and_says_the_manifest_s_digest(url, tmp_path):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Same organisation", when(0))
        number, engine_file, _kept = filled_case(s, tmp_path, tenant, "alpha")
        path, got = archive_at(s, tmp_path, tenant, number)
    said = []
    assert verify.verify(str(path), [("same-endpoint.example", str(engine_file))], say=said.append) == verify.AGREES
    assert "the manifest's SHA-256: %s" % got["manifest"] in said and said[-1] == "raqib2 verify: AGREES (exit 0)"
    assert "run same-sending of same-endpoint.example: the file's first 4 lines are the lines it counted" in said
    assert "the kept lines of same-endpoint.example among the lines its runs counted: 2 of 2" in said
    assert verify.verify(str(path), say=said.append, expected=got["manifest"]) == verify.AGREES
    assert verify.verify(str(path), say=said.append, expected="00" * 32) == verify.DOES_NOT
    changed = tmp_path / "changed.jsonl"
    changed.write_bytes(engine_file.read_bytes().replace(b"other words", b"other WORDS"))
    said = []
    assert verify.verify(str(path), [("same-endpoint.example", str(changed))], say=said.append) == verify.DOES_NOT
    assert any("not the lines it counted" in x for x in said) and any("not among" in x for x in said)
    assert cli.main(["verify", str(path), "--file", "same-endpoint.example", str(engine_file)]) == 0
    assert cli.main(["verify", str(path), "--digest", got["manifest"]]) == 0
    assert cli.main(["verify", str(path), "--digest", "not-a-digest"]) == 2


def test_the_verifier_refuses_plain_wrong_archives_with_its_three_codes(url, tmp_path):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Same organisation", when(0))
        number, _engine_file, kept = filled_case(s, tmp_path, tenant, "alpha")
        path, _got = archive_at(s, tmp_path, tenant, number)
    line_name = "raqib2-case-1/" + case.LINE_FILE % kept[0]
    wrong = {
        "a file changed": (rewritten(path, tmp_path / "1.zip", lambda n, d: (n, d.replace(b"Same", b"SAME")
                                                                              if n == line_name else d)),
                           verify.DOES_NOT),
        "a name missing": (rewritten(path, tmp_path / "2.zip", lambda n, d: None if n == line_name else (n, d)),
                           verify.DOES_NOT),
        "a name not in the manifest": (rewritten(path, tmp_path / "3.zip", lambda n, d: (
            n.replace("ABOUT.txt", "ABOUT-again.txt"), d)), verify.DOES_NOT),
        "a name outside the archive's own folder": (rewritten(path, tmp_path / "4.zip", lambda n, d: (
            "another-folder/ABOUT.txt" if n.endswith("ABOUT.txt") else n, d)), verify.UNREADABLE),
        "a name with a step up": (rewritten(path, tmp_path / "5.zip", lambda n, d: (
            "raqib2-case-1/../ABOUT.txt" if n.endswith("ABOUT.txt") else n, d)), verify.UNREADABLE),
        "a name twice": (rewritten(path, tmp_path / "6.zip", lambda n, d: (
            n.replace("ABOUT.txt", "case.json"), d)), verify.UNREADABLE),
    }
    for what, (archive, code) in wrong.items():
        said = []
        assert verify.verify(str(archive), say=said.append) == code, (what, said)
        assert said[-1].endswith("(exit %d)" % code)
    flipped = bytearray(path.read_bytes())
    at = bytes(flipped).index(b"Same Words")
    flipped[at] = ord("s")   # a byte changed in place: the archive's own check of the entry fails
    (tmp_path / "7.zip").write_bytes(bytes(flipped))
    assert verify.verify(str(tmp_path / "7.zip"), say=lambda x: None) == verify.DOES_NOT
    (tmp_path / "8.zip").write_bytes(b"not an archive at all")
    assert verify.verify(str(tmp_path / "8.zip"), say=lambda x: None) == verify.UNREADABLE
    with zipfile.ZipFile(path) as z, zipfile.ZipFile(tmp_path / "9.zip", "w", zipfile.ZIP_DEFLATED) as out:
        for info in z.infolist():
            out.writestr(info.filename, z.read(info))   # compressed: not as the console stores it
    assert verify.verify(str(tmp_path / "9.zip"), say=lambda x: None) == verify.UNREADABLE
    assert verify.verify(str(tmp_path / "no-such.zip"), say=lambda x: None) == verify.UNREADABLE


# --- decisions 1, 2, 5, 7, 9, 10 on the console's pages -----------------------------------------------------------------

def test_the_new_paths_are_pinned_for_the_log_and_the_fleet_s_button_says_find(url, tmp_path, clock):
    for path in ("/cases", "/case", "/case/add", "/case/export"):
        assert path in web.PATHS
    s, tenant, application, c = console(url, clock)
    try:
        routes = [r.path for r in application.console.routes()]
        assert all(routes.count(p) == 1 for p in ("/cases", "/case", "/case/add", "/case/export"))
        assert words.FLEET_FIND == "Find" and "<button type=\"submit\">Find</button>" in c.get("/fleet").text
        assert 'href="/cases"' in c.get("/fleet").text
    finally:
        s.close()


def made_on_the_page(c, name="Same case"):
    page = c.get("/cases")
    return c.post("/cases", data={"form": form_of(page), "name": name})


def test_a_case_is_made_added_to_from_the_timeline_and_the_search_noted_and_closed_on_its_pages(url, tmp_path,
                                                                                               clock):
    s, tenant, application, c = console(url, clock)
    try:
        sent(s, tmp_path, tenant, "alpha")
        s.gap_add(tenant, "same-endpoint.example", "same gap detail", when(20))
        timeline = c.get("/timeline?name=same-endpoint.example")
        assert escaped(words.CASE_ADD_NONE_OPEN) in timeline.text
        made_ = made_on_the_page(c)
        assert made_.status_code == 200 and escaped(words.case_made(1)) in made_.text
        assert recorded(s, tenant)[-1] == words.record_case_made(1, "Same case")
        assert made_on_the_page(c, " spaced").status_code == 400
        timeline = c.get("/timeline?name=same-endpoint.example").text
        forms = re.findall(r'<form method="post" action="/case/add" class="adding">(.*?)</form>', timeline, re.S)
        assert len(forms) == 3   # the kept lines, the findings, the runs: each its own body
        fields = [dict(re.findall(r'name="([a-z]+)" value="([^"]*)"', f), **dict(re.findall(
            r'<textarea name="([a-z]+)"[^>]*>([^<]*)</textarea>', f))) for f in forms]
        assert fields[0]["lines"] == "2 1" and fields[1]["findings"] == "1" and fields[2]["runs"] == "same-sending"
        for f in fields:
            got = c.post("/case/add", data=dict(f, case="1"))
            assert got.status_code == 200, got.text
        assert s.case(tenant, 1)["lines"] == 2 and s.case(tenant, 1)["findings"] == 1 and s.case(tenant, 1)["runs"] == 1
        again = c.post("/case/add", data=dict(fields[0], case="1"))
        assert escaped(words.case_added({"lines": 0, "findings": 0, "runs": 0, "again": 2})) in again.text
        for wrong, status, said in ((dict(fields[0], case="1", lines="99"), 404, words.CASE_NOT_HELD),
                                    (dict(fields[0], case="1", lines="2; 4"), 400, words.CASE_ADD_WRONG),
                                    (dict(fields[0], case="1", lines=""), 400, words.CASE_ADD_NOTHING),
                                    (dict(fields[0], case="7"), 404, words.CASE_NOT_HELD)):
            got = c.post("/case/add", data=wrong)
            assert got.status_code == status and escaped(said) in got.text and "2; 4" not in got.text, wrong
        found = searched(c, rule="SAME-RULE")
        block = re.findall(r'<form method="post" action="/case/add" class="adding">(.*?)</form>', found.text, re.S)
        assert len(block) == 1 and '<textarea name="lines"' in block[0] and ">1</textarea>" in block[0]
        page = c.get("/case?n=1")
        assert page.status_code == 200 and recorded(s, tenant)[-1] == words.record_case_opened(1, "Same case", 4)
        for said in (words.CASE_CHOSEN, words.ARCHIVE_NOT_SIGNED, words.CASE_EXPORT_OPEN, words.CASE_MANIFEST_SAID) + (
                words.ARCHIVE_HOLDS_NOT + words.ARCHIVE_CAN + words.ARCHIVE_CANNOT):
            assert escaped(said) in page.text, said
        assert "Same Words in a summary" in page.text and "same gap detail" in page.text and "same-sending" in page.text
        form = form_of(page)
        noted = c.post("/case", data={"form": form, "case": "1", "act": "note", "note": "<b>a note</b>\nline two"})
        assert noted.status_code == 200 and "&lt;b&gt;a note&lt;/b&gt;" in noted.text and "<b>a note" not in noted.text
        assert "a note" not in recorded(s, tenant)[-2] and recorded(s, tenant)[-2].startswith("noted in the case 1")
        asked = c.post("/case", data={"form": form, "case": "1", "act": "close"})
        assert asked.status_code == 409 and escaped(words.CASE_CLOSE_ASK) in asked.text
        assert s.case(tenant, 1)["state"] == store.CASE_OPEN
        confirm = re.search(r'name="confirm" value="([^"]+)"', asked.text).group(1)
        closed = c.post("/case", data={"form": form, "case": "1", "act": "close", "confirm": confirm})
        assert closed.status_code == 200 and s.case(tenant, 1)["state"] == store.CASE_CLOSED
        assert c.post("/case", data={"form": form, "case": "1", "act": "close", "confirm": confirm}).status_code == 400
        late = c.post("/case/add", data=dict(fields[0], case="1"))
        assert late.status_code == 400 and escaped(words.CASE_CLOSED_TAKES_NOTHING) in late.text
        anew = c.post("/case", data={"form": form, "case": "1", "act": "anew", "name": "Same case again"})
        assert anew.status_code == 200 and s.case(tenant, 2)["source"] == 1 and s.case(tenant, 2)["lines"] == 2
        assert escaped(words.CASE_EXPORT_FINAL) in c.get("/case?n=1").text
        assert c.get("/case?n=99").status_code == 404 and c.get("/case?n=x").status_code == 404
    finally:
        s.close()


def test_an_auditor_reads_a_case_and_does_none_of_its_acts(url, tmp_path, clock):
    s, tenant, application, c = console(url, clock)
    try:
        made_on_the_page(c)
        add_account(s, tenant, "alpha-auditor", "auditor", "alpha-admin")
        add_account(s, tenant, "alpha-analyst", "analyst", "alpha-admin")
        auditor, analyst = client(application), client(application)
        assert sign_in(auditor, "Alpha organisation", "alpha-auditor").status_code == 303
        assert sign_in(analyst, "Alpha organisation", "alpha-analyst").status_code == 303
        page = auditor.get("/case?n=1")
        assert page.status_code == 200 and 'action="/case/export"' not in page.text and 'name="note"' not in page.text
        form = form_of(page)
        for path, data in (("/cases", {"name": "x"}), ("/case", {"case": "1", "act": "note", "note": "x"}),
                           ("/case/add", {"case": "1", "lines": "1"}), ("/case/export", {"case": "1"})):
            assert auditor.post(path, data=dict(data, form=form)).status_code == 403, path
        assert made_on_the_page(analyst, "An analyst's case").status_code == 200
        assert 'action="/case/export"' in analyst.get("/case?n=2").text
    finally:
        s.close()


def test_opening_a_case_is_a_reading_under_the_hour_s_bound(url, tmp_path, clock, monkeypatch):
    s, tenant, application, c = console(url, clock)
    try:
        made_on_the_page(c, "Secret case name words")
        monkeypatch.setattr(web, "READINGS_AN_HOUR", 2)
        assert c.get("/case?n=1").status_code == 200 and c.get("/timeline?name=x").status_code == 404
        assert c.get("/case?n=1").status_code == 200
        refused = c.get("/case?n=1")
        assert refused.status_code == 429 and escaped(words.reading_refused(2, when(120))) in refused.text
        assert recorded(s, tenant)[-1] == words.record_reading_refused(2, when(120))
        assert sum(w.startswith(words.READING_CASE) for w in recorded(s, tenant)) == 2
    finally:
        s.close()


def exported(c, number=1, password=PASSWORD, **more):
    page = c.get("/case?n=%d" % number)
    return c.post("/case/export", data=dict({"form": form_of(page), "case": str(number), "mine": password}, **more))


def test_an_export_is_a_guarded_act_given_once_its_digest_on_the_page_in_the_record_and_in_a_finding(url, tmp_path,
                                                                                                    clock):
    s, tenant, application, c = console(url, clock)
    try:
        sent(s, tmp_path, tenant, "alpha")
        made_on_the_page(c)
        s.case_add(tenant, 1, when(31), "alpha-admin", lambda g: "added", lines=[1, 2])
        held = len(recorded(s, tenant))
        wrong = exported(c, password="not the password of the tests")
        assert wrong.status_code == 403 and wrong.headers["content-type"].startswith("text/html")
        assert s.case(tenant, 1)["exports"] == 0 and not any("exported" in w for w in recorded(s, tenant))
        got = exported(c)
        assert got.status_code == 200 and got.headers["content-type"] == "application/zip"
        assert got.headers["content-disposition"] == 'attachment; filename="raqib2-case-1-export-1.zip"'
        assert got.headers["cache-control"] == "no-store"
        digest = got.headers["x-raqib2-manifest-sha256"]
        files = files_of(got.content)[0]
        assert hashlib.sha256(files[case.MANIFEST]).hexdigest() == digest
        line = [r for r in s.record(tenant) if r["what"].startswith("exported the case 1")]
        assert len(line) == 1 and digest in line[0]["what"] and "Same Words" not in line[0]["what"]
        assert line[0]["what"] == words.record_case_exported(1, "Same case", 1, "open", {
            "lines": 2, "findings": 0, "runs": 0, "size": sum(len(files[n]) for n in files if n.startswith("lines/"))},
            len(got.content), digest)
        finding = s.findings(tenant, newest=True, limit=1)[0]
        assert finding["kind"] == store.CASE_EXPORTED and digest in finding["detail"] and finding["alarm"] == 0
        assert finding["kind"] not in store.OUTPUT_KINDS   # it leaves by the output where the output is on
        assert digest in c.get("/case?n=1").text
        assert len(recorded(s, tenant)) > held
        path = tmp_path / "given.zip"
        path.write_bytes(got.content)
        assert verify.verify(str(path), expected=digest, say=lambda x: None) == verify.AGREES
    finally:
        s.close()


def test_an_export_past_its_bounds_gives_nothing_and_its_refusal_is_a_line_of_the_record(url, tmp_path, clock,
                                                                                         monkeypatch):
    s, tenant, application, c = console(url, clock)
    try:
        sent(s, tmp_path, tenant, "alpha")
        made_on_the_page(c)
        s.case_add(tenant, 1, when(31), "alpha-admin", lambda g: "added", lines=[1, 2])
        console_ = application.console
        assert console_.exporting.acquire(blocking=False) and console_.exporting.acquire(blocking=False)
        try:
            busy = exported(c)
        finally:
            console_.exporting.release()
            console_.exporting.release()
        assert busy.status_code == 503 and escaped(words.CASE_EXPORT_BUSY) in busy.text
        assert words.record_case_refused(1, "Same case", "busy", 2) in recorded(s, tenant)
        monkeypatch.setattr(case, "ARCHIVE_MOST", 2000)
        big = exported(c)
        assert big.status_code == 413 and escaped(words.case_export_past("size", 2000)) in big.text
        assert words.record_case_refused(1, "Same case", "size", 2000) in recorded(s, tenant)
        assert big.headers["content-type"].startswith("text/html") and s.case(tenant, 1)["exports"] == 0
        assert [a["kind"] for a in s.case_part(tenant, 1, "acts")][-2:] == ["refused", "refused"]
    finally:
        s.close()


def test_an_operator_entered_as_administrator_exports_and_each_act_is_in_that_customer_s_record(url, tmp_path,
                                                                                              clock, capsys):
    clock.t = web.seconds(when(60))
    p = provider_installation(url, clock, capsys)
    s, op = p["store"], p["op"]
    try:
        alpha = s.tenant_named("Alpha organisation")
        sent(s, tmp_path, alpha, "alpha")
        assert op.get("/cases").headers["location"] == "/provider"   # not entered: no case
        form = form_of(op.get("/provider"))
        entered = op.post("/provider", data={"form": form, "act": "enter", "role": "administrator", "tenant": alpha,
                                             "mine": PASSWORD, "code": code_now(p["key"]), "reason": "a reason"})
        assert entered.headers["location"] == "/fleet"
        clock.t += web.STEP
        assert made_on_the_page(op).status_code == 200
        s.case_add(alpha, 1, when(61), "op-one@provider", lambda g: "added", lines=[2])
        got = exported(op, code=code_now(p["key"]))
        assert got.status_code == 200 and got.headers["content-type"] == "application/zip"
        whos = [r["who"] for r in s.record(alpha) if r["what"].startswith(("made the case", "exported the case"))]
        assert whos == ["op-one@provider", "op-one@provider"]
    finally:
        s.close()
