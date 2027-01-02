"""ADR-0030 decisions 2 to 6 and Amendment A (P17.1b): a key for many machines, made on the Add machines page, and
the texts that carry it. Here: the store's bound on a token's fetches (A-1), on SQLite and on each database that
RAQIB2_TEST_DATABASES names; the key's fields and their refusals; each machine's whole road - its script, its
bundle, its enrolment - past five of them; where the key stands and where it does not; the scripts for one machine,
byte for byte as they were; the script made for many on Windows, read and not run. What a shell runs - the script
made for many on Linux, and the loop - is run in tests/test_install_linux.py. No text here was run over SSH, by
Ansible or on Windows: the page says so, each in its own line."""

import hashlib
import html
import os
import re

import pytest
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2 import agent, winsvc
from raqib2.server import machine, store, web, words
from test_first_run_and_add_machines import by_hand, many_parts, parts, stages
from test_identity import (CONSOLE, LEAF, OFFERED, SELF, console_of, made_certificate,  # noqa: F401
                           reachable)
from test_server_web import (PASSWORD, ROOT, START, add_account, clock, fast_digests, form_of,  # noqa: F401
                             sign_in)
from test_windows_console import (FIXED_DIGEST, TOKEN, VERSION, download, facts_of, fixed,  # noqa: F401
                                  refused, windows)

KEY = re.compile(r"[0-9a-f]{32}\.[A-Za-z0-9_-]{43}")


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def ask(c, system="linux", **data):
    return c.post("/enrolment", data=dict({
        "form": form_of(c.get("/enrolment")), "act": "machines", "system": system, "address": "console.example",
        "machines": "12", "days": "7", "mine": PASSWORD}, **data))


def boxes(text):
    """The texts the page gives to run, each whole as a person copies it."""
    return [html.unescape(box) for box in re.findall(r'<pre class="mono script(?: windows)?">(.*?)</pre>', text, re.S)]


def linux(c, **data):
    """A key for many Linux machines: {text: the page, key, loop, play, command}."""
    got = ask(c, **data)
    assert got.status_code == 200, got.text
    (key,) = re.findall(r'<p class="notice calm" role="status"><code class="mono">([^<]+)</code></p>', got.text)
    assert KEY.fullmatch(key)
    loop, play, command = boxes(got.text)
    return {"text": got.text, "key": key, "loop": loop, "play": play, "command": command}


def on_windows(c, **data):
    got = ask(c, system="windows", **data)
    assert got.status_code == 200, got.text
    script, tool = boxes(got.text)
    (key,) = re.findall(r'name="token" value="([0-9a-f]{32}\.[^"]+)"', got.text)
    return {"got": got, "text": got.text, "key": key, "script": script, "tool": tool}


def held(s, tenant):
    return [(t["uses"], t["used"], t["ends"], t["withdrawn"]) for t in s.tokens(tenant)]


# --- A-1: five fetches for each enrolment a token is good for ---

@pytest.mark.parametrize("uses", [1, 2, 3])
def test_a_token_is_fetched_by_five_times_for_each_enrolment_it_is_good_for_and_not_once_more(url, uses):
    with store.open(url) as s:
        tenant, other = store.new_tenant_id(), store.new_tenant_id()
        for one in (tenant, other):
            s.tenant_add(one, "organisation " + one[:4], fx.at(0))
            s.token_add(one, "ab" * 32, fx.at(0, 59), uses if one == tenant else 9, fx.at(0), ("an-admin", "a token"))
        for n in range(1, 5 * uses + 1):
            assert s.token_fetched(tenant, "ab" * 32, fx.at(0, 1), ("enrolment", "fetched")) == n
            assert s.record(tenant, newest=True, limit=1)[0]["what"] == "fetched (%d of %d)" % (n, 5 * uses)
        before = s.record(tenant)
        for _ in range(2):
            with pytest.raises(store.Refused):
                s.token_fetched(tenant, "ab" * 32, fx.at(0, 1), ("enrolment", "fetched"))
        assert s.record(tenant) == before and s.tokens(tenant)[0]["used"] == 0   # a fetch is no enrolment
        assert s.token_fetched(other, "ab" * 32, fx.at(0, 1), ("enrolment", "fetched")) == 1   # each its own
        assert store.FETCHES_MOST == 5


def test_an_enrolment_leaves_the_bound_as_it_is_and_a_key_not_good_is_fetched_by_no_more(url):
    with store.open(url) as s:
        tenant = store.new_tenant_id()
        s.tenant_add(tenant, "Alpha organisation", fx.at(0))
        for digest in ("ab" * 32, "cd" * 32, "ef" * 32):
            s.token_add(tenant, digest, fx.at(0, 30), 2, fx.at(0), ("an-admin", "a token"))

        def fetch(digest, minute=1):
            return s.token_fetched(tenant, digest, fx.at(0, minute), ("enrolment", "fetched"))

        def enrolled(digest, n):
            s.enrol(tenant, digest, "m-%d.example" % n, "linux", "0.19.0", "%032x" % n, "55" * 32, fx.at(0, 1),
                    ("enrolment", "enrolled"))
        enrolled("ab" * 32, 1)
        assert [fetch("ab" * 32) for _ in range(10)] == list(range(1, 11))   # five for each it was made for
        with pytest.raises(store.Refused):
            fetch("ab" * 32)
        enrolled("cd" * 32, 2), enrolled("cd" * 32, 3)   # spent
        s.token_withdraw(tenant, "ef" * 32, fx.at(0, 1), ("an-admin", "withdrawn"))
        for digest, minute in (("cd" * 32, 1), ("ef" * 32, 1), ("ab" * 32, 30)):   # and ended
            with pytest.raises(store.Refused):
                fetch(digest, minute)


# --- decision 2: the key, its fields, their bounds ---

@pytest.mark.parametrize("machines, days", [("1", "1"), ("1000", "30"), ("200", "7"), (" 12 ", "1")])
def test_a_key_is_made_for_as_many_machines_and_days_as_are_named_and_the_act_is_in_the_record(
        reachable, machines, days):
    s, tenant, c = reachable["store"], reachable["tenant"], reachable["client"]
    got = linux(c, machines=machines, days=days)
    uses, good = int(machines), int(days)
    assert held(s, tenant) == [(uses, 0, web.written(web.seconds(START) + good * 86400), None)]
    assert words.many_made(uses, good) in html.unescape(got["text"])
    (line,) = s.record(tenant, newest=True, limit=1)
    assert line["who"] == "alpha-admin" and line["what"] == words.record_many_token(
        s.tokens(tenant)[0]["digest"][:web.MARK], "linux", "console.example", uses, good)
    assert line["what"].endswith("made to add many machines (linux) by console.example: %s, %s" % (
        "1 machine" if uses == 1 else "%d machines" % uses, "1 day" if good == 1 else "%d days" % good))
    assert got["key"] not in line["what"] and got["key"].split(".")[1] not in str(s.record(tenant))


@pytest.mark.parametrize("field, value", [
    (field, value) for field, most in (("machines", 1000), ("days", 30))
    for value in ("0", str(most + 1), "", "-1", "1.5", "twelve", "1e1", "99999999999", "1\n2")])
@pytest.mark.parametrize("system", ["linux", "windows"])
def test_a_count_or_days_outside_their_bounds_are_refused_in_words_and_nothing_is_made(windows, system, field, value):
    s, tenant, c = windows["store"], windows["tenant"], windows["client"]
    before = s.record(tenant)
    got = ask(c, system, **{field: value})
    assert got.status_code == 400 and words.MANY_BOUNDS in got.text and boxes(got.text) == []
    assert s.tokens(tenant) == [] and s.record(tenant) == before


def test_the_bounds_are_the_store_s_own_and_the_words_say_the_scripts_own_numbers():
    assert machine.MACHINES_MOST == store.TOKEN_USES_MOST == 1000
    assert machine.DAYS_MOST * 24 == store.TOKEN_HOURS_MOST == 720
    assert "1 to %d machines and for 1 to %d days" % (machine.MACHINES_MOST, machine.DAYS_MOST) in words.MANY_BOUNDS
    assert "at most %d" % machine.MACHINES_MOST in words.MANY_MACHINES
    assert "at most %d" % machine.DAYS_MOST in words.MANY_DAYS
    assert "%d times in all at most" % machine.ASKS in words.MANY_DOWNLOAD_SAYS
    assert "%d times at most" % (machine.ASKS - 1) in words.MANY_WINDOWS_SAYS
    assert "from %d to %d;" % (machine.WAIT_LEAST, machine.WAIT_LEAST + machine.SPREAD - 1) in words.MANY_WINDOWS_SAYS
    for given in ((0, 1), (1, 0), (1001, 1), (1, 31), (True, 1), ("1", 1), (1.0, 1), (None, 1)):
        assert not machine.key_bounds(*given), given
    assert machine.key_bounds(1, 1) and machine.key_bounds(1000, 30)


def test_a_refused_key_leaves_its_own_part_open_beneath_its_system_s_and_a_page_opened_leaves_it_closed(windows):
    c = windows["client"]
    text = c.get("/enrolment").text
    for (_opened, rest), system in zip(many_parts(text), ("linux", "windows")):
        assert '<input type="hidden" name="act" value="machines">' in rest
        assert '<input type="hidden" name="system" value="%s">' % system in rest
        assert words.MANY_SAYS in rest and words.MANY_MAKE in rest and 'href="#tokens"' in rest
        assert re.search(r'<input name="machines" type="number" min="1" max="1000" required>', rest)
        assert re.search(r'<input name="days" type="number" min="1" max="30" value="1" required>', rest)
    assert [opened for opened, _rest in many_parts(text)] == [False, False] and text.count('id="tokens"') == 1
    got = ask(c, "windows", days="31")
    assert [name for name, (opened, _rest) in parts(got.text).items() if opened] == ["Windows"]
    assert [opened for opened, _rest in many_parts(got.text)] == [False, True]


def test_the_key_asks_the_password_again_an_administrator_and_a_fresh_sign_in_of_its_own(reachable):
    s, tenant, c = reachable["store"], reachable["tenant"], reachable["client"]
    assert ask(c, mine="not the password").status_code == 403
    add_account(s, tenant, "alpha-analyst", "analyst")
    other = TestClient(reachable["app"], base_url=CONSOLE, follow_redirects=False)
    assert sign_in(other, "Alpha organisation", "alpha-analyst").status_code == 303
    assert ask(other).status_code == 403
    assert other.get("/enrolment/add-machine.sh",
                     params={"address": "console.example", "many": "1"}).status_code == 403
    assert s.tokens(tenant) == [] and web.FRESH_ACTS["enrolment.machines"] == "/enrolment"


def test_every_text_is_made_for_an_address_offered_alone_and_nothing_else_sent_is_in_any_answer(windows):
    c, app = windows["client"], windows["app"]
    other = TestClient(app, base_url="https://elsewhere.example:9999", follow_redirects=False)
    assert sign_in(other, "Alpha organisation", "alpha-admin").status_code == 303
    for text in (linux(other)["text"], on_windows(other)["text"]):   # the address asked for is in none of them
        assert "elsewhere" not in text and "console.example" in text
    made = len(windows["store"].tokens(windows["tenant"]))
    for system in ("linux", "windows"):
        for hostile in ("localhost", "127.0.0.1", "elsewhere.example", "console.example;elsewhere", "192.0.2.99",
                        "console.example'elsewhere", "console.example\nelsewhere"):
            got = ask(c, system, address=hostile)
            assert got.status_code == 400 and words.ADDRESS_NOT_OFFERED in html.unescape(got.text)
            assert "elsewhere" not in got.text and "192.0.2.99" not in got.text and boxes(got.text) == []
    assert ask(c, "elsewhere").status_code == 400
    for address in ("localhost", "elsewhere.example", ""):
        assert c.get("/enrolment/add-machine.sh", params={"address": address, "many": "1"}).status_code == 404
    assert len(windows["store"].tokens(windows["tenant"])) == made


def test_an_address_by_number_is_taken_for_linux_and_refused_in_its_words_for_windows(tmp_path, clock):
    from test_windows_console import signed_in_console
    s, c = signed_in_console(tmp_path, made_certificate(OFFERED[:1], OFFERED[1:]))   # G-5
    try:
        assert "'192.0.2.10',8443" in linux(c, address="192.0.2.10")["command"]
        got = ask(c, "windows", address="192.0.2.10")
        assert got.status_code == 400 and words.WINDOWS_BY_NUMBER in html.unescape(got.text)
        assert len(s.tokens(s.tenant_named("Alpha organisation"))) == 1
    finally:
        s.close()


# --- the whole road, past five machines, and no more than the key's count ---

@pytest.mark.parametrize("system", ["linux", "windows"])
def test_a_key_for_seven_enrols_seven_each_by_its_own_fetches_and_the_eighth_is_refused(windows, system):
    s, tenant, c = windows["store"], windows["tenant"], windows["client"]
    api = TestClient(windows["app"], base_url=CONSOLE)
    made = linux(c, machines="7") if system == "linux" else on_windows(c, machines="7")
    bearer = {"authorization": "Bearer " + made["key"]}

    def road(n):
        """One machine's: (the script fetched, where it is; the bundle; the enrolment)."""
        answers = []
        if system == "linux":   # by the one command, its address the key's own
            (path,) = re.findall(r"'(/api/v1/script/[^']+)'", made["command"])
            answers.append(api.get(path).status_code)
        answers.append(api.get("/api/v1/bundle", params={"system": system}, headers=bearer).status_code)
        answers.append(api.post("/api/v1/enrol", json={
            "token": made["key"], "name": "m-%d.example" % n, "system": system, "engine": "0.19.0"}).status_code)
        return set(answers)
    assert [road(n) for n in range(7)] == [{200}] * 7
    assert held(s, tenant)[0][:2] == (7, 7)
    assert 200 not in road(7) and held(s, tenant)[0][:2] == (7, 7)
    (name,) = {line["what"].rpartition(" ")[2] for line in s.record(tenant) if "endpoint enrolled" in line["what"]}
    assert name.startswith(s.tokens(tenant)[0]["digest"][:web.MARK])   # each enrolment's line names the key
    fetches = [line["what"] for line in s.record(tenant) if "fetched" in line["what"]]
    assert len(fetches) == (14 if system == "linux" else 7) and fetches[-1].endswith(
        "(%d of 35)" % len(fetches))
    assert words.token_left(0, 7) in by_hand(c.get("/enrolment").text)[1]


def test_a_key_of_one_organisation_fetches_and_enrols_in_no_other_and_is_on_no_other_s_page(windows):
    s, tenant, c, app = windows["store"], windows["tenant"], windows["client"], windows["app"]
    two = store.new_tenant_id()
    s.tenant_add(two, "Beta organisation", web.now())
    add_account(s, two, "beta-admin", "administrator")
    beta = TestClient(app, base_url=CONSOLE, follow_redirects=False)
    assert sign_in(beta, "Beta organisation", "beta-admin").status_code == 303
    made, shown = linux(c), on_windows(c)
    secrets_ = [made["key"].split(".")[1], shown["key"].split(".")[1]]
    marks = [t["digest"][:web.MARK] for t in s.tokens(tenant)]
    page = beta.get("/enrolment").text
    assert not [one for one in secrets_ + marks + [tenant] if one in page]
    api, form = TestClient(app, base_url=CONSOLE), form_of(beta.get("/enrolment"))
    for secret in secrets_:
        stolen = "%s.%s" % (two, secret)
        assert api.get("/api/v1/bundle", headers={"authorization": "Bearer " + stolen}).status_code != 200
        assert api.post("/api/v1/enrol", json={"token": stolen, "name": "m.example", "system": "linux",
                                               "engine": "0.19.0"}).status_code != 200
        for token in (stolen, "%s.%s" % (tenant, secret)):   # nor is the script given to its administrator
            assert beta.post("/enrolment/add-machine.cmd", data={
                "form": form, "token": token, "address": "console.example"}).status_code == 404
    assert s.tokens(two) == [] and s.endpoints(two) == [] and not [
        line for line in s.record(two) if "token" in line["what"]]


# --- the texts: where the key stands, and where it does not ---

def test_for_linux_the_key_is_on_the_page_once_and_in_no_text_and_each_text_is_as_it_was_ruled(reachable):
    c = reachable["client"]
    made = linux(c)
    assert made["text"].count(made["key"]) == 1 and made["text"].count(made["key"].split(".")[1]) == 1
    _one, two, _three = stages(made["text"], run=words.MANY_RUN)
    given = c.get("/enrolment/add-machine.sh", params={"address": "console.example", "many": "1"})
    script = given.text
    digest = hashlib.sha256(given.content).hexdigest()
    assert 'href="/enrolment/add-machine.sh?address=console.example&many=1" download' in two
    assert made["loop"] == machine.LOOP.replace("@@DIGEST@@", digest) and made["play"] == machine.PLAY
    assert words.many_digest(digest) in two and "@@" not in script + made["text"]
    facts = machine.certificate_facts(reachable["cert"])
    bundle_ = machine.endpoint_bundle(str(reachable["bundles"]))
    assert script == machine.make("console.example", 8443, facts, bundle_, many=True)
    # the command is one machine's own: what its address gives is the script for one, by the digest in it
    (path,) = re.findall(r"'(/api/v1/script/[^']+)'", made["command"])
    one = TestClient(reachable["app"], base_url=CONSOLE).get(path).text
    assert one == machine.make("console.example", 8443, facts, bundle_) != script
    assert hashlib.sha256(one.encode("ascii")).hexdigest() in made["command"]
    for text in (script, made["loop"], made["play"], made["command"], one):
        assert made["key"].split(".")[1] not in text
    for text in (made["loop"], made["play"]):   # the key by its file alone, never as an argument of its own
        assert "--token-file" in text and not re.search(r"--token[ =\"]", text)


def test_the_loop_and_the_play_hold_no_value_but_the_digest_and_name_what_the_install_writes():
    digests = [hashlib.sha256(text.encode("ascii")).hexdigest() for text in ("one", "another")]
    one, another = machine.loop("one"), machine.loop("another")
    assert one.replace(digests[0], "") == another.replace(digests[1], "") and digests[0] in one
    with open(os.path.join(ROOT, "packaging", "linux", "install-agent.sh"), encoding="utf-8") as handle:
        install = handle.read()
    state = "/var/lib/raqib2-agent/" + agent.STATE
    assert 'home="$r/var/lib/raqib2-agent"' in install and "$home/%s" % agent.STATE in install
    assert "creates: %s\n" % state in machine.PLAY and '[ -e "$r%s" ]' % state in machine.SCRIPT_MANY
    assert "sudo -n " in machine.LOOP and "throttle: 1" in machine.PLAY and "no_log: true" in machine.PLAY


def test_each_way_says_in_its_own_line_what_was_not_measured_and_both_warnings_and_what_bounds_a_key_stand(windows):
    c = windows["client"]
    for text, warns, ways, other in (
            (linux(c)["text"], words.MANY_FILE_WARNS, [words.MANY_LOOP_MEASURED, words.MANY_PLAY_MEASURED],
             words.MANY_SCRIPT_WARNS),
            (on_windows(c)["text"], words.MANY_SCRIPT_WARNS,
             [words.MANY_WINDOWS_MEASURED, words.MANY_POLICY_MEASURED, words.MANY_TOOL_MEASURED],
             words.MANY_FILE_WARNS)):
        two = stages(text, run=words.MANY_RUN)[1]
        assert re.findall(r'<p class="unmeasured">(.*?)</p>', two) == ways
        assert all(line.startswith("Not measured: ") for line in ways)
        assert '<p class="notice" role="note">%s</p>' % warns in two and other not in two
        assert words.MANY_BOUNDED_SAYS in two and words.MANY_RENEWED in two and 'href="#tokens"' in two
        assert "<script" not in text and " style=" not in text
        opened, rest = by_hand(text)   # what is left of the key, and its withdrawal, in sight
        assert opened and words.token_left(12, 12) in rest and words.WITHDRAW in rest
    assert words.MANY_LOOP_SUDO in stages(linux(c)["text"], run=words.MANY_RUN)[1]


# --- how long the fetch address is good, and what becomes of the texts ---

def test_the_command_s_address_is_good_to_the_key_s_last_second_and_not_once_it_ended_or_is_withdrawn(reachable):
    s, tenant, c, clock_ = (reachable[k] for k in ("store", "tenant", "client", "clock"))
    api = TestClient(reachable["app"], base_url=CONSOLE)
    (path,) = re.findall(r"'(/api/v1/script/[^']+)'", linux(c, days="2")["command"])
    clock_.t += 2 * 86400 - 1
    assert api.get(path).status_code == 200
    clock_.t += 1
    assert api.get(path).status_code == 401
    clock_.t += web.SOURCE_WAIT_MOST
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    (path,) = re.findall(r"'(/api/v1/script/[^']+)'", linux(c)["command"])
    s.token_withdraw(tenant, s.tokens(tenant)[0]["digest"], web.now(), ("alpha-admin", "withdrawn"))
    assert api.get(path).status_code == 401


def test_a_console_given_another_bundle_or_certificate_gives_no_script_the_texts_before_take(reachable):
    """A-4 (Q-5), which the page says in one line: they are refused by what they check."""
    s, tmp, c = reachable["store"], reachable["tmp"], reachable["client"]
    made = linux(c)
    (path,) = re.findall(r"'(/api/v1/script/[^']+)'", made["command"])
    name = machine.bundle_name() + ".tar"
    (reachable["bundles"] / name).write_bytes(b"another bundle of this number")
    (reachable["bundles"] / (name + ".sha256")).write_text("%s  %s\n" % (
        hashlib.sha256(b"another bundle of this number").hexdigest(), name))
    for pem in (None, made_certificate(["console.example"], [])):
        after = TestClient(console_of(s, tmp, pem=pem), base_url=CONSOLE, follow_redirects=False)
        got = after.get(path)
        assert got.status_code == 200
        assert hashlib.sha256(got.content).hexdigest() not in made["command"]
        assert sign_in(after, "Alpha organisation", "alpha-admin").status_code == 303
        many = after.get("/enrolment/add-machine.sh", params={"address": "console.example", "many": "1"}).content
        assert hashlib.sha256(many).hexdigest() not in made["loop"]


def test_reading_the_page_and_the_script_made_for_many_writes_nothing(windows):
    s, tenant, c = windows["store"], windows["tenant"], windows["client"]
    linux(c), on_windows(c)
    before = (s.tokens(tenant), s.record(tenant))
    for path in ("/enrolment", "/enrolment?part=rest", "/enrolment?act=machines&machines=9&days=9&system=linux",
                 "/enrolment/add-machine.sh?address=console.example&many=1",
                 "/enrolment/add-machine.sh?address=console.example"):
        assert c.get(path).status_code == 200, path
    assert (s.tokens(tenant), s.record(tenant)) == before


# --- the scripts for one machine, byte for byte (A-2, A-3) ---

@pytest.mark.parametrize("pem, linux_digest, windows_digest", [
    (SELF, "ad58cf7716eb694a5c82a17cb04176d674e7ba0a0ff8afc3a1e2296a145e56c0", FIXED_DIGEST),
    (LEAF, "2a2e76226cb507c327b2932302225a65fbd7ab992e6ad94caf4f85cd0be11f3a",
     "81bcac7c21a0d419ce7d9166668b26ec7c3bdd4dbc2151f0b2a255e4343dabba")], ids=["self", "store"])
def test_the_scripts_for_one_machine_are_byte_for_byte_what_0_36_0_makes(tmp_path, pem, linux_digest, windows_digest):
    """The digests were taken from the code of 0.36.0, before any of this was written."""
    facts = dict(facts_of(tmp_path, pem), names=["console.example"])
    bundle_ = {"name": machine.bundle_name(VERSION), "digest": "ab" * 32, "data": b"x" * 10}
    one = machine.make("console.example", 8443, facts, bundle_, version=VERSION)
    many = machine.make("console.example", 8443, facts, bundle_, version=VERSION, many=True)
    assert hashlib.sha256(one.encode("ascii")).hexdigest() == linux_digest
    assert many != one and "@@" not in many and len(many) < machine.SCRIPT_MOST
    assert hashlib.sha256(fixed(tmp_path, facts=facts).encode("ascii")).hexdigest() == windows_digest
    fetch = many.split("FETCH='")[1].split("'\n")[0]
    compile(fetch, "<the fetch made for many>", "exec")   # a single quote in it would end it early
    assert "sys.exit(7)" in fetch and "sys.exit(7)" not in one


# --- the script made for many on Windows: read, not run ---

def test_the_windows_script_made_for_many_asks_first_whether_the_agent_s_service_is_there(tmp_path):
    lines = fixed(tmp_path, many=(200, 7)).split("\r\n")
    at = lines.index('"%SystemRoot%\\System32\\sc.exe" query Raqib2Agent >nul 2>nul')
    assert machine.WINDOWS_SERVICE == winsvc.NAME == "Raqib2Agent"
    assert lines[at + 1] == 'if "%ERRORLEVEL%"=="0" goto :there'
    there = lines.index(":there")
    assert "nothing was fetched and nothing was changed" in lines[there + 1] and lines[there + 2] == "exit /b 0"
    assert lines[there - 1] == "goto :end"   # no other road leads into it
    tools = [n for n, line in enumerate(lines) if line.startswith('"%SystemRoot%') or line.startswith("mkdir ")]
    assert tools[0] == at   # before anything else is run or made


def test_the_windows_script_made_for_many_asks_again_a_bounded_number_of_times_after_seconds_of_its_own(tmp_path):
    lines = fixed(tmp_path, many=(200, 7)).split("\r\n")
    (curl,) = [line for line in lines if "curl.exe" in line]
    assert curl.split(" ")[1:7] == ["--disable", "--fail", "--retry", "9", "--retry-delay", "%WAIT%"]
    assert "--silent" not in curl   # curl says each wait, which --silent would leave unsaid
    (before,) = [line for line in fixed(tmp_path).split("\r\n") if "curl.exe" in line]
    assert curl.split(" --proto ")[1] == before.split(" --proto ")[1]   # all else as for one machine
    at = lines.index('set "WAIT=30"')
    assert lines[at + 1:at + 3] == ['set /a "WAIT=%RANDOM%+1%TIME:~-2%"', 'set /a "WAIT=WAIT %% 60 + 5"']
    assert at + 3 < lines.index(curl) and "9 times at most - %WAIT% seconds apart" in lines[at + 3]
    clears = lines.index("setlocal EnableExtensions DisableDelayedExpansion")
    assert {'set "TIME="', 'set "WAIT="', 'set "RANDOM="'} <= set(lines[clears + 1:clears + 7])


def test_the_windows_script_made_for_many_says_its_own_count_and_days_and_never_one_use_and_one_hour(tmp_path):
    for given, wanted in (((200, 7), "200 machines and 7 days"), ((1, 1), "1 machine and 1 day")):
        script = fixed(tmp_path, many=given)
        assert script.count("good for %s" % wanted) == 2
        assert "one use" not in script and "one hour" not in script and "@@" not in script
    for given in ((0, 7), (1001, 7), (200, 0), (200, 31), ("200", 7)):
        assert refused(tmp_path, many=given) == "MANY_BOUNDS"


def test_no_line_of_the_windows_script_made_for_many_holds_what_the_shell_reads_for_itself(tmp_path):
    for pem in (SELF, LEAF):
        script = fixed(tmp_path, facts=facts_of(tmp_path, pem), many=(1000, 30))
        assert script.isascii() and b"\n" not in script.encode("ascii").replace(b"\r\n", b"")
        for line in script.split("\r\n"):
            assert set(line) <= machine.WINDOWS_LINE | {"~"} and not set(line) & set("&|<^!;,"), line
            assert "~" not in line or line == 'set /a "WAIT=%RANDOM%+1%TIME:~-2%"', line
            bare = line.split('"')
            assert len(bare) % 2 == 1 and not set("".join(bare[0::2])) & set("()*"), line
            left = re.sub(r"%(SystemRoot|ProgramFiles|RANDOM|W|WAIT|CODE|ERRORLEVEL|TIME:~-2)%", "", line)
            assert "%" not in left.replace("WAIT %% 60", ""), line
        labels = [line for line in script.split("\r\n") if line.startswith(":")]
        assert len(labels) == len(set(labels)) and {label[1:] for label in labels} == set(
            re.findall(r"goto :(\w+)", script))
    for bad in "%&|\"'<>^!":
        assert refused(tmp_path, token=TOKEN[:40] + bad + TOKEN[41:], many=(2, 2)) == "WINDOWS_NOT_PLAIN"


def test_the_windows_script_made_for_many_is_given_as_a_file_of_the_same_bytes_while_its_key_is_good(
        windows, clock, monkeypatch):
    s, tenant, c = windows["store"], windows["tenant"], windows["client"]
    made = on_windows(c, machines="2", days="3")
    facts = machine.certificate_facts(windows["cert"])
    script = machine.windows_script("console.example", 8443, facts, machine.windows_bundle(str(windows["bundles"])),
                                    made["key"], many=(2, 3))
    assert made["script"].replace("\r\n", "\n") == script.replace("\r\n", "\n")
    assert made["text"].count(made["key"].split(".")[1]) == 3   # in the script's two lines and the button's form
    assert made["tool"] == "%SystemRoot%\\System32\\cmd.exe /d /c raqib2-add-machine.cmd\n" == machine.TOOL
    assert words.windows_digest(hashlib.sha256(script.encode("ascii")).hexdigest()) in html.unescape(made["text"])
    digest = s.tokens(tenant)[0]["digest"]
    clock.t += 1
    on_windows(c), linux(c)   # others made after it, which the store gives before it, read one at a time
    monkeypatch.setattr(store, "BATCH", 1)
    given = download(c, made["got"])
    assert given.status_code == 200 and given.content == script.encode("ascii")
    assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_windows_script_given(
        digest[:web.MARK], "console.example")
    api = TestClient(windows["app"], base_url=CONSOLE)
    for n in range(2):
        assert download(c, made["got"]).content == script.encode("ascii")   # its count is the one it was made with
        assert api.post("/api/v1/enrol", json={"token": made["key"], "name": "m-%d.example" % n,
                                               "system": "windows", "engine": "0.19.0"}).status_code == 200
    assert download(c, made["got"]).status_code == 404   # spent: no good key is carried away any more


def test_one_machine_s_windows_script_is_still_given_as_one_machine_s(windows):
    from test_windows_console import ask as one
    got = one(windows["client"])
    given = download(windows["client"], got)
    assert given.status_code == 200 and b"good for one use and one hour" in given.content
    assert b"sc.exe" not in given.content and b"--retry" not in given.content
