"""ADR-0030 decisions 2 to 6 and Amendment A (P17.1b): a key for many machines, made on the Add machines page, and
the texts that carry it. Here: the store's bound on a token's fetches (A-1), on SQLite and on each database that
RAQIB2_TEST_DATABASES names; the key's fields and their refusals; each machine's whole road - its script, its
bundle, its enrolment - past five of them; where the key stands and where it does not; the scripts for one machine,
byte for byte as they were; the script made for many on Windows, read and not run. What a shell runs - the script
made for many on Linux, and the loop - is run in tests/test_install_linux.py. No text here was run over SSH, by
Ansible or on Windows: the page says so, each in its own line.

Amendment B (P17.1c): what "the agent is there" means to the play, by its text and its conditions judged here; what
becomes of the texts where the certificate is renewed; no address of the script answers to a key for many; the act's
own fresh sign-in, by what the console answers."""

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
    """A key for many Linux machines: {text: the page, key, loop, play} - and no other text to run (B-3)."""
    got = ask(c, **data)
    assert got.status_code == 200, got.text
    (key,) = re.findall(r'<p class="notice calm" role="status"><code class="mono">([^<]+)</code></p>', got.text)
    assert KEY.fullmatch(key)
    loop, play = boxes(got.text)
    return {"text": got.text, "key": key, "loop": loop, "play": play}


def given_many(c, address="console.example"):
    """The script made for many, as the page's link gives it."""
    got = c.get("/enrolment/add-machine.sh", params={"address": address, "many": "1"})
    assert got.status_code == 200
    return got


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
    assert web.LATELY == 3600 and "it shows those enrolled in the last hour, and of them the latest %d." % (   # D-1
        store.ENROLLED_MOST) in words.MANY_LOOP_ENROLLED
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
        text = linux(c, address="192.0.2.10")["text"]
        assert 'href="/enrolment/add-machine.sh?address=192.0.2.10&amp;many=1"' in text
        assert "SERVER='https://192.0.2.10:8443'" in given_many(c, "192.0.2.10").text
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
        """One machine's, by what its script asks: (the bundle; the enrolment)."""
        answers = [api.get("/api/v1/bundle", params={"system": system}, headers=bearer).status_code]
        answers.append(api.post("/api/v1/enrol", json={
            "token": made["key"], "name": "m-%d.example" % n, "system": system, "engine": "0.19.0"}).status_code)
        return set(answers)
    assert [road(n) for n in range(7)] == [{200}] * 7
    assert held(s, tenant)[0][:2] == (7, 7)
    assert 200 not in road(7) and held(s, tenant)[0][:2] == (7, 7)
    (name,) = {line["what"].rpartition(" ")[2] for line in s.record(tenant) if "endpoint enrolled" in line["what"]}
    assert name.startswith(s.tokens(tenant)[0]["digest"][:web.MARK])   # each enrolment's line names the key
    fetches = [line["what"] for line in s.record(tenant) if "fetched" in line["what"]]
    assert len(fetches) == 7 and fetches[-1].endswith("(7 of 35)")
    assert words.token_left(0, 7) in by_hand(c.get("/enrolment").text)[1]


def test_a_machine_enrolled_by_the_key_is_read_in_the_list_of_endpoints_where_step_three_shows_it_no_more(
        reachable, clock):
    """D-1, what the page says under the loop: step three shows the latest twenty, of the last hour; the list of all
    the organisation's endpoints finds each by its name, and its page says when it was enrolled."""
    c, most = reachable["client"], store.ENROLLED_MOST
    made, api = linux(c, machines="100"), TestClient(reachable["app"], base_url=CONSOLE)

    def shown():
        return re.findall(r'href="/endpoint\?name=(m-\d\d\.example)"', stages(c.get("/enrolment").text)[2])

    def read_in_the_list(name):
        found = c.get("/fleet", params={"q": name}).text
        page = html.unescape(c.get("/endpoint", params={"name": name}).text)
        return 'href="/endpoint?name=%s"' % name in found and words.ENROLLED_AT in page and words.NEVER_ENROLLED not in page
    for n in range(most + 1):
        assert api.post("/api/v1/enrol", json={"token": made["key"], "name": "m-%02d.example" % n, "system": "linux",
                                               "engine": "0.19.0"}).status_code == 200
        clock.t += 1
    assert shown() == ["m-%02d.example" % n for n in range(most, 0, -1)]   # the first of them is not there
    assert read_in_the_list("m-00.example") and not read_in_the_list("m-99.example")
    clock.t += web.LATELY
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    assert shown() == [] and read_in_the_list("m-%02d.example" % most)   # an hour on, none is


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
    given = given_many(c)
    script = given.text
    assert given.headers["content-disposition"] == "attachment; filename=%s" % machine.MANY_NAME   # B-6
    assert c.get("/enrolment/add-machine.sh", params={"address": "console.example"}).headers[
        "content-disposition"] == "attachment; filename=%s" % machine.SCRIPT_NAME
    digest = hashlib.sha256(given.content).hexdigest()
    assert 'href="/enrolment/add-machine.sh?address=console.example&many=1" download' in two
    assert made["loop"] == machine.LOOP.replace("@@DIGEST@@", digest) and made["play"] == machine.PLAY
    assert words.many_digest(digest) in two and "@@" not in script + made["text"]
    facts = machine.certificate_facts(reachable["cert"])
    bundle_ = machine.endpoint_bundle(str(reachable["bundles"]))
    assert script == machine.make("console.example", 8443, facts, bundle_, many=True)
    for text in (script, made["loop"], made["play"]):
        assert made["key"].split(".")[1] not in text
        assert machine.SCRIPT_NAME not in text   # B-6: each names the script made for many by its own name
    assert made["loop"].count(machine.MANY_NAME) == 2 and "src: %s\n" % machine.MANY_NAME in made["play"]
    assert "as %s." % machine.MANY_NAME in two and machine.SCRIPT_NAME not in two
    for text in (made["loop"], made["play"]):   # the key by its file alone, never as an argument of its own
        assert "--token-file" in text and not re.search(r"--token[ =\"]", text)


def test_the_loop_holds_no_value_but_the_digest_and_the_script_and_the_play_ask_for_what_the_install_writes():
    digests = [hashlib.sha256(text.encode("ascii")).hexdigest() for text in ("one", "another")]
    one, another = machine.loop("one"), machine.loop("another")
    assert one.replace(digests[0], "") == another.replace(digests[1], "") and digests[0] in one
    with open(os.path.join(ROOT, "packaging", "linux", "install-agent.sh"), encoding="utf-8") as handle:
        install = handle.read()
    assert machine.STATE_FILE == "/var/lib/raqib2-agent/" + agent.STATE and "$home/%s" % agent.STATE in install
    assert 'home="$r/var/lib/raqib2-agent"' in install and 'unit="$r%s"' % machine.UNIT_FILE in install
    for name, path in (("state", machine.STATE_FILE), ("unit", machine.UNIT_FILE)):
        assert '    %s="$r%s"\n' % (name, path) in machine.SCRIPT_MANY and "path: %s\n" % path in machine.PLAY
    assert "sudo -n " in machine.LOOP and "throttle: 1" in machine.PLAY and "no_log: true" in machine.PLAY


def tasks(play):
    """The play's tasks, each by its name: {name: (how deep it stands, its own lines)}, in their order. Its text is
    read by its indents alone: no reader of YAML is the tests' to rest on (A-5)."""
    found, name = {}, None
    for line in play.split("  tasks:\n")[1].splitlines():
        at = re.match(r"( *)- name: (.*)", line)
        if at:
            name = at.group(2)
            assert name not in found, name
            found[name] = (len(at.group(1)), [])
        elif name is not None:
            found[name][1].append(line)
    return found


def done_by(play, state, unit):
    """What the play does on a machine whose agent's state and service's unit stand or not: the tasks that are run -
    each one's `when` judged, and a block's for what stands in it - to the first that fails."""
    done, blocks = [], []
    for name, (deep, lines) in tasks(play).items():
        while blocks and blocks[-1][0] >= deep:
            blocks.pop()
        own = [line.strip()[6:] for line in lines if line.startswith(" " * (deep + 2) + "when: ")]
        assert len(own) < 2
        stand = {"raqib2_state.stat.exists": state, "raqib2_unit.stat.exists": unit, "place.path is defined": True}
        runs = all(stand[term[4:]] is False if term.startswith("not ") else stand[term] is True
                   for one in own for term in one.split(" and ")) and all(good for _deep, good in blocks)
        if " " * (deep + 2) + "block:" in lines:
            blocks.append((deep, runs))
            continue
        if runs:
            done.append(name)
            if any("ansible.builtin.fail:" in line for line in lines):
                break
    return done


def test_the_play_passes_over_a_machine_that_has_the_agent_fails_where_half_of_it_stands_and_puts_no_key_on_either():
    """B-1, the play's text: its own two questions first, and each of the states by its conditions. C-2: a machine it
    passes over has a line of the play's own."""
    play = machine.PLAY
    names = list(tasks(play))
    asked, there, rest = names[:2], names[2], names[6:]
    assert [deep for deep, _lines in tasks(play).values()] == [4] * 6 + [8] * 5
    for name, register, path in zip(asked, ("raqib2_state", "raqib2_unit"), (machine.STATE_FILE, machine.UNIT_FILE)):
        assert tasks(play)[name][1] == ["      ansible.builtin.stat:", "        path: " + path,
                                        "      register: " + register]
    assert done_by(play, True, True) == asked + [there]   # there: passed over, said, and nothing was put on it
    assert tasks(play)[there][1][:2] == [
        "      ansible.builtin.debug:", '        msg: "the agent is on this machine already, its state and its service: no key '
        'was put on it, %s"' % machine.THERE] and there.endswith("passed over")
    for state, unit, words_, alone in (
            (True, False, names[3], machine.STATE_ALONE.replace("@@TAR@@", "raqib2-VERSION-linux-agent.tar").replace(
                "@@SUM@@", machine.SUM_READ)),
            (False, True, names[4], machine.UNIT_ALONE + " - and --ca /etc/raqib2/agent-ca.pem where that file is "
                                                         "there")):
        assert done_by(play, state, unit) == asked + [words_]   # failed there, and not passed over
        (said,) = [line for line in tasks(play)[words_][1] if "msg: " in line]
        assert words_.endswith("NOT added") and said.strip().startswith('msg: "NOT added - ')
        assert said.endswith("%s. %s\"" % (alone.replace("@@URL@@", "URL"), machine.URL_SAID))   # C-2: where it is read
        assert said.count('"') == 2 and "{{" not in said and "--server URL" in said
    assert done_by(play, False, False) == asked + rest   # neither: added
    block = tasks(play)[names[5]][1]   # by its own condition too, whatever became of the two before it
    assert block[:2] == ["      when: not raqib2_state.stat.exists and not raqib2_unit.stat.exists", "      block:"]
    key = play.index("raqib2-token")
    assert play.count("raqib2-token") == 1 and key > max(play.index(name) for name in names[:6])
    assert "creates:" not in play and "@@" not in play and "ignore_errors" not in play and "failed_when" not in play


def test_the_console_s_address_is_in_the_script_beside_the_play_where_the_play_s_words_say_it_is_read(reachable):
    """C-2: the play holds no value of this console; its words name the script, and the line that holds the address -
    and, D-2, the line that holds the SHA-256 of the endpoint's bundle, as the file beside the bundle has it."""
    c = reachable["client"]
    play, script = linux(c)["play"], given_many(c).text
    assert play.count(machine.URL_SAID) == 2 and "console.example" not in play
    assert machine.MANY_NAME in machine.URL_SAID and machine.URL_SAID.endswith("its line that begins with SERVER")
    assert re.findall(r"^SERVER.*$", script, re.M) == ["SERVER='https://console.example:8443'"]
    assert play.count(machine.SUM_READ) == 1 and machine.MANY_NAME in machine.SUM_READ
    digest = (reachable["bundles"] / (machine.bundle_name() + ".tar.sha256")).read_text().split()[0]
    assert machine.SUM_READ.endswith("its line that begins with DIGEST") and digest not in play
    assert re.findall(r"^DIGEST.*$", script, re.M) == ["DIGEST='%s'" % digest]


def test_what_to_run_where_a_state_stands_alone_is_the_way_true_of_any_credential_first_and_then_its_condition():
    """C-3: the script made for many and the play say the same words, with where the endpoint's bundle stands as the
    server's own install puts it there. D-2: the bundle is held against its SHA-256 before it is unpacked; and the
    credential held is to be this machine's own, for the endpoint's page says it of a name."""
    said = machine.STATE_ALONE
    parts_ = ["What to run is in the endpoint's bundle: @@TAR@@, in /opt/raqib2/bundles on the console's machine",
              "Copy it to this machine, into a folder that root alone can write",
              "Its SHA-256 (sha256sum) is to be @@SUM@@; where it is another, do not unpack it", "Then unpack it there",
              "Whatever became of the machine's credential: sh uninstall.sh agent --purge",
              "withdraw the credential on the console, on the endpoint's page, where it still stands",
              "add the machine again", "Or, only where that page says a credential is held under this machine's name, and "
              "it is the one this machine was given - no other machine was enrolled under that name since: "
              "sh install-agent.sh --later --server @@URL@@, with --ca FILE", "keeps the enrolment"]
    places = [said.find(part) for part in parts_]
    assert -1 not in places and places == sorted(places) and said.count("--later") == said.count("--purge") == 1
    assert words.CREDENTIAL_GOOD.startswith("held: ")   # the word the endpoint's page says of a good one
    for text, tar, sum_, url_ in (
            (machine.SCRIPT_MANY, "$BUNDLE.tar", "$DIGEST", "$SERVER"),
            (machine.PLAY, "raqib2-VERSION-linux-agent.tar", machine.SUM_READ, "URL")):
        assert text.count(said.replace("@@TAR@@", tar).replace("@@SUM@@", sum_).replace("@@URL@@", url_)) == 1
    with open(os.path.join(ROOT, "packaging", "linux", "install-server.sh"), encoding="utf-8") as handle:
        install = handle.read()
    assert 'bundles="$r/opt/raqib2/bundles"' in install and 'mv -- "$new" "$bundles"' in install
    assert '[ "$tar_name" = "raqib2-$version-linux-agent.tar" ]' in install
    assert machine.BUNDLE_NAME % "VERSION" + ".tar" == "raqib2-VERSION-linux-agent.tar"


def test_what_to_run_where_half_of_the_agent_stands_is_in_the_bundle_and_is_what_the_install_itself_says():
    with open(os.path.join(ROOT, "packaging", "linux", "install-agent.sh"), encoding="utf-8") as handle:
        install = handle.read()
    from raqib2 import bundle
    for script in ("install-agent.sh", "uninstall.sh"):
        assert script in machine.STATE_ALONE and script in bundle.AGENT_SCRIPTS
    assert "install with --later to keep its enrolment, or remove it first (uninstall.sh agent --purge)" in install
    command = machine.UNIT_ALONE.split("the key in FILE: ")[1].replace("@@URL@@", "$server")
    assert "  %s$ca_args" % command in install   # the command the install prints for an agent installed to wait
    for text in (machine.STATE_ALONE, machine.UNIT_ALONE):   # held between double quotes in the script and the play
        assert not set(text) & set("\"'$`\\{}") - {"'"} and "--token " not in text


def test_each_way_says_in_its_own_line_what_was_not_measured_and_both_warnings_and_what_bounds_a_key_stand(windows):
    c = windows["client"]
    for text, warns, ways, other in (
            (linux(c)["text"], words.MANY_FILE_WARNS, [words.MANY_LOOP_MEASURED, words.MANY_PLAY_MEASURED],
             words.MANY_SCRIPT_WARNS),   # MANY_LOOP_MEASURED: with its connection cut in the middle too (B-4)
            (on_windows(c)["text"], words.MANY_SCRIPT_WARNS,
             [words.MANY_WINDOWS_MEASURED, words.MANY_POLICY_MEASURED, words.MANY_TOOL_MEASURED],
             words.MANY_FILE_WARNS)):
        two = stages(text, run=words.MANY_RUN)[1]
        assert re.findall(r'<p class="unmeasured">(.*?)</p>', two) == ways
        assert all(line.startswith("Not measured: ") for line in ways)
        assert '<p class="notice" role="note">%s</p>' % warns in two and other not in two
        assert words.MANY_BOUNDED_SAYS in two and 'href="#tokens"' in two
        assert "<script" not in text and " style=" not in text
        opened, rest = by_hand(text)   # what is left of the key, and its withdrawal, in sight
        assert opened and words.token_left(12, 12) in rest and words.WITHDRAW in rest


def test_the_five_things_are_said_plainly_on_the_page_and_in_the_scripts_own_words(windows):
    """B-4, and B-6's line of the waits' length."""
    c = windows["client"]
    text = stages(linux(c)["text"], run=words.MANY_RUN)[1]
    for said, held_ in ((words.MANY_THERE, ("its state and its service, both", "without the other", "NOT added",
                                            "ends well; whether it runs is not said")),   # D-3
                        (words.MANY_LOOP_SUDO, ("root's too: each machine needs the program sudo",)),
                        (words.MANY_LOOP_BROKEN, ("connection cut", "may leave the key", "/root/raqib2-add.",
                                                  "/var/tmp/raqib2-add-machine. and six characters")),
                        (words.MANY_LOOP_ENDS, (   # C-2: each state's own, as the loop prints it
                            "ends with the lines of the agent's own install", "the agent is on this machine already",
                            "is not added, and is not said as NOT added", "Every other", "half of the agent there",
                            "already, and whether it runs is not said", "its connection cut", "is said as NOT added. ",
                            "What ssh, sudo or the script said of it stands above that line; where they said nothing, as "
                            "where the file raqib2-token is empty, its name alone stands there")),
                        (words.MANY_LOOP_ENROLLED, (   # D-1: what NOT added does not say, and where it is read
                            "one whose install failed after it enrolled, or whose connection was cut after it enrolled, "
                            "is enrolled all the same", "in the list %s, where" % words.TITLES["fleet"],
                            "by the machine's own name", "its page there says when", "Step 3 alone does not tell it")),
                        (words.MANY_LOOP_MEASURED, ("nor with its connection cut in the middle",)),
                        (words.MANY_PLAY_SAYS, ("no key is put on it;", "fails", "no key is put on it either",
                                                "a line of its own that says so", "whether it runs is not said")),
                        (words.MANY_PLAY_CARRIES, ("the key may pass through a folder of the login's",)),
                        (words.MANY_PLAY_BROKEN, (   # C-2: as the loop's, with Ansible's own folder
                            "connection cut", "the machine turned off", "may leave the key", "raqib2-add. and characters",
                            "temporary files - that place is from memory, and was not looked at;",   # D-3
                            "/var/tmp/raqib2-add-machine. and six characters", "Ansible's own and was not looked at",
                            "remove them")),
                        (words.MANY_PLAY_MEASURED, ("how Ansible carries the key's file was not looked at",
                                                    "nor broken off in the middle"))):
        assert text.count(said) == 1 and not [one for one in held_ if one not in said], said
    assert "A machine it did not add" not in text and "is said as NOT added, the reason" not in text
    assert "step 3 shows it" not in text and "six letters" not in text + machine.SCRIPT_MANY
    assert "mktemp -d /root/raqib2-add.XXXXXX)" in machine.LOOP   # the folders the page names are the texts' own
    assert "            prefix: raqib2-add.\n" in machine.PLAY
    assert '"$r/var/tmp/raqib2-add-machine.XXXXXX"' in machine.SCRIPT_MANY
    header = machine.SCRIPT_MANY.split("set -eu")[0]
    assert "broken off" in header and "six characters, root's alone, with the key in it: root removes it" in header
    made = on_windows(c)
    text = stages(made["text"], run=words.MANY_RUN)[1]
    for said, held_ in ((words.MANY_WINDOWS_LATER, ("installed to be enrolled later", "does not enrol it")),
                        (words.MANY_WINDOWS_BROKEN, ("may leave the key", "Raqib2-add-machine- and a number")),
                        (words.MANY_TOOL_NOUGHT, ("0 says one of two things", "enrolled or not")),
                        (words.MANY_WINDOWS_MEASURED, ("ten minutes", "from memory, neither read nor measured")),
                        (words.MANY_WINDOWS_ONE + " " + words.MACHINE_WINDOWS_MEASURED, (
                            "on loopback", "Windows 10 and 11", "a console over a network"))):   # said whole
        assert text.count(said) == 1 and not [one for one in held_ if one not in said], said
    script = " ".join(line[4:] if line.startswith("rem ") else line for line in made["script"].splitlines())
    for said in ("An agent installed to be enrolled later has that service: it is not enrolled by this script",
                 "the number 0 says that the agent was installed and enrolled now - or that its service was there "
                 "already - enrolled or not",
                 "whether it is enrolled or runs is not said here: an agent installed to be enrolled later is not "
                 "enrolled by this script", "leaves that folder there with the key in it: an administrator removes it"):
        assert said in script, said


# --- B-3: no address of the script, and what becomes of the texts ---

def test_no_address_of_the_script_is_shown_for_a_key_for_many_and_none_answers_while_one_machine_s_does(
        windows, clock, monkeypatch):
    s, tenant, c = windows["store"], windows["tenant"], windows["client"]
    kept = []
    real = store.Store.token_add
    monkeypatch.setattr(store.Store, "token_add", lambda self, *given, **named: kept.append(named) or real(
        self, *given, **named))
    for make, address in ((linux, None), (on_windows, "console.example")):
        made = make(c)
        assert "/api/v1/script" not in html.unescape(made["text"]) and "sudo python3" not in made["text"]
        assert kept[-1] == {"address": address, "fetch": None}   # nothing is kept that could answer for the script
        api = TestClient(windows["app"], base_url=CONSOLE)
        digest = s.tokens(tenant)[0]["digest"]
        for key in (made["key"], "%s.%s" % (tenant, digest), "%s.%s" % (tenant, "A" * 43)):
            got = api.get("/api/v1/script/" + key)   # three from one source, which is not asked to wait yet
            assert got.status_code == 401 and "FINGERPRINT" not in got.text
        assert s.machine_token(tenant, digest, web.now()) is None
        clock.t += web.SOURCE_WAIT_MOST + 1   # and forgotten before the next three
    linux_key = linux(c)   # no key for Linux is taken for a Windows one: its script is given to nobody
    form = form_of(c.get("/enrolment"))
    assert c.post("/enrolment/add-machine.cmd", data={"form": form, "token": linux_key["key"],
                                                      "address": "console.example"}).status_code == 404
    from test_windows_console import ask as one
    (path,) = re.findall(r"'(/api/v1/script/[^']+)'", html.unescape(one(c, system="linux").text))
    got = TestClient(windows["app"], base_url=CONSOLE).get(path)   # one machine's own way, as it was
    assert got.status_code == 200 and "FINGERPRINT='" in got.text
    assert machine.MANY_NAME not in got.text and kept[-1]["address"] == "console.example" and kept[-1]["fetch"]


def test_a_console_given_another_bundle_or_certificate_gives_no_script_the_linux_texts_before_take(reachable):
    """B-2, for Linux: they are refused by what they check, whatever the trust - each script holds the digest of the
    bundle and the fingerprint of the certificate, and the loop the digest of the script."""
    s, tmp, c = reachable["store"], reachable["tmp"], reachable["client"]
    made = linux(c)
    before = given_many(c).text
    for way in ("self", "store", "authority"):
        assert words.many_renewed("linux", way) == words.many_renewed("linux", "self")
    assert words.many_renewed("linux", "self") in stages(made["text"], run=words.MANY_RUN)[1]
    assert 'if said != pin:\n' in machine.FETCH_MANY and 'if hashed.hexdigest() != digest:\n' in machine.FETCH_MANY
    name = machine.bundle_name() + ".tar"
    (reachable["bundles"] / name).write_bytes(b"another bundle of this number")
    (reachable["bundles"] / (name + ".sha256")).write_text("%s  %s\n" % (
        hashlib.sha256(b"another bundle of this number").hexdigest(), name))
    for pem in (None, made_certificate(["console.example"], [])):
        after = TestClient(console_of(s, tmp, pem=pem), base_url=CONSOLE, follow_redirects=False)
        assert sign_in(after, "Alpha organisation", "alpha-admin").status_code == 303
        many = given_many(after)
        assert hashlib.sha256(many.content).hexdigest() not in made["loop"]
        for name_, same in (("DIGEST", False), ("FINGERPRINT", pem is None)):
            (one,), (other,) = [re.findall(r"^%s='([0-9a-f]{64})'$" % name_, text, re.M) for text in (before, many.text)]
            assert (one == other) is same, name_


@pytest.mark.parametrize("way, goes_on", [("self", False), ("authority", True), ("store", True)])
def test_what_the_page_says_of_a_renewed_certificate_is_so_of_the_windows_script_by_each_trust(
        windows, way, goes_on):
    """B-2: the script under the certificate as it was, and under another of the same names - its own, or one its
    authority renewed. What a line of it does, a `rem` left out, is the same where the page says it goes on working."""
    s, tmp = windows["store"], windows["tmp"]
    signed = {} if way == "self" else {"issuer": "authority.example"}
    authority = made_certificate(["authority.example"], [])
    bundle_, scripts, prints = machine.windows_bundle(str(windows["bundles"]))["digest"], [], set()
    for number, names in (("first", ["console.example"]), ("renewed", ["console.example", "renewed.example"])):
        folder = tmp / number
        folder.mkdir()
        application = console_of(s, folder, pem=made_certificate(names, [], **signed),
                                 bundles=str(windows["bundles"]))
        if way == "authority":
            application.console.facts.update(way="authority", authority=authority)
        c = TestClient(application, base_url=CONSOLE, follow_redirects=False)
        assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
        made = on_windows(c)
        two = stages(made["text"], run=words.MANY_RUN)[1]
        said = words.many_renewed("windows", way)
        assert two.count(said) == 1 and ("goes on working" in said) is goes_on
        assert "another number's bundle" in said and "refused by what it checks" in said
        scripts.append([line.replace(made["key"], "KEY") for line in made["script"].splitlines()
                        if not line.startswith("rem ")])
        prints.add(application.console.facts["fingerprint"])
        assert not [one for one in prints if one in "\n".join(scripts[-1])]   # of no line that does anything
        assert [line for line in scripts[-1] if 'findstr.exe" /i /x /c:"%s"' % bundle_ in line]   # the bundle's is
    assert len(prints) == 2 and (scripts[0] == scripts[1]) is goes_on   # two certificates, truly
    assert len({words.many_renewed("windows", one) for one in ("self", "authority", "store")}) == 3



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
     "81bcac7c21a0d419ce7d9166668b26ec7c3bdd4dbc2151f0b2a255e4343dabba"),
    (None, "c0b9491003967e515a7bbf8d3de7979ee1988ca16e26c597bd36e6f0e34f0b65",
     "a1c54d0921ed7ccdd4e145995f44fca7075e3bd98264f95886c1879787e5fb10")], ids=["self", "store", "authority"])
def test_the_scripts_for_one_machine_are_byte_for_byte_what_0_36_0_makes(tmp_path, pem, linux_digest, windows_digest):
    """The digests were taken from the code of 0.36.0, before any of this was written; the third, of the trust in an
    organisation's own authority (B-5)."""
    facts = dict(facts_of(tmp_path, pem or LEAF), names=["console.example"])
    if pem is None:
        facts.update(way="authority", authority=SELF)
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
        assert machine.WINDOWS_SCRIPT_NAME not in script and "rem raqib2-add-many.cmd - made by" in script   # B-6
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
    assert made["tool"] == "%SystemRoot%\\System32\\cmd.exe /d /c raqib2-add-many.cmd\n" == machine.TOOL
    assert words.many_windows_digest(hashlib.sha256(script.encode("ascii")).hexdigest()) in html.unescape(made["text"])
    digest = s.tokens(tenant)[0]["digest"]
    clock.t += 1
    on_windows(c), linux(c)   # others made after it, which the store gives before it, read one at a time
    monkeypatch.setattr(store, "BATCH", 1)
    given = download(c, made["got"])
    assert given.status_code == 200 and given.content == script.encode("ascii")
    assert given.headers["content-disposition"] == 'attachment; filename="raqib2-add-many.cmd"'   # B-6
    assert machine.WINDOWS_SCRIPT_NAME not in html.unescape(made["text"]).split(words.MANY_WINDOWS_ONE)[0]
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
    assert given.headers["content-disposition"] == 'attachment; filename="raqib2-add-machine.cmd"'
