"""ADR-0010 decision 6, Amendment F: Windows from the console - the script of the command shell (F-2), the page that
gives it (F-2), the Windows endpoint's bundle carried, placed and served (F-3), and the rig's third part's seams
(F-4). Every part here runs on every system, in process; the script itself is run on GitHub's Windows machine by
the rig (tests/windows_rig.py), not here."""
import hashlib
import html
import io
import json
import os
import pathlib
import re
import threading
import urllib.error
import urllib.request
import zipfile

import pytest
from starlette.testclient import TestClient

import server_fixtures as fx
from raqib2 import bundle
from raqib2.server import machine, store, web, words
from test_identity import CONSOLE, LEAF, SELF, SELF_FINGERPRINT, console_of, made_certificate
from test_server_web import PASSWORD, START, add_account, clock, first_run, form_of, made, sign_in  # noqa: F401

ROOT = bundle.TREE
VERSION = "1.2.3"
TOKEN = "0123456789abcdef0123456789abcdef.Abc-_defghijklmnopqrstuvwxyz0123456789ABCDEFGH"
DIGEST = "ab" * 32
FIXED_DIGEST = "cea2b98daeff3fa763bf5c9c117f1a39b840c3d687b2b1efc362d17cbdd5443e"   # ADR-0011 C-3: made again
WINDOWS_ZIP = None   # made once by windows_zip()


def facts_of(tmp_path, pem=SELF):
    path = tmp_path / "console.crt"
    path.write_text(pem)
    return machine.certificate_facts(str(path))


def fixed_bundle(version=VERSION):
    return {"name": machine.windows_name(version), "digest": DIGEST, "data": b"x" * 10}


def fixed(tmp_path, **more):
    given = dict({"address": "console.example", "port": 8443, "facts": facts_of(tmp_path), "bundle": fixed_bundle(),
                  "token": TOKEN, "version": VERSION}, **more)
    return machine.windows_script(given.pop("address"), given.pop("port"), given.pop("facts"), given.pop("bundle"),
                                  given.pop("token"), **given)


def refused(tmp_path, **more):
    with pytest.raises(machine.Refused) as caught:
        fixed(tmp_path, **more)
    assert isinstance(getattr(words, caught.value.args[0]), str) and caught.value.args[1]   # said in words
    return caught.value.args[0]


# --- E1, F-2: the script of the command shell, pure ----------------------------------------------------------------

def test_the_script_for_a_fixed_input_is_held_byte_for_byte(tmp_path):
    script = fixed(tmp_path)
    data = script.encode("ascii")
    assert hashlib.sha256(data).hexdigest() == FIXED_DIGEST
    assert script == fixed(tmp_path)   # pure: the same facts, the same bytes
    assert data.endswith(b"exit /b %CODE%\r\n") and b"\n" not in data.replace(b"\r\n", b"")
    lines = script.split("\r\n")
    at = lines.index("setlocal EnableExtensions DisableDelayedExpansion")   # ADR-0010 I-3: its own names cleared
    assert lines[at + 1:at + 5] == ['set "ERRORLEVEL="', 'set "RANDOM="', 'set "W="', 'set "CODE="']
    assert lines[:2] == ["@echo off", "setlocal EnableExtensions DisableDelayedExpansion"] and "" not in lines[:-1]
    for line in (
            '"%SystemRoot%\\System32\\net.exe" session >nul 2>nul',
            'if not defined ProgramFiles goto :no_folder',
            'set "W=%ProgramFiles%\\Raqib2-add-machine-%RANDOM%%RANDOM%"',
            'mkdir "%W%" 2>nul',
            '"%SystemRoot%\\System32\\icacls.exe" "%W%" /inheritance:r /grant:r "*S-1-5-18:(OI)(CI)F" '
            '"*S-1-5-32-544:(OI)(CI)F" >nul',
            '"%SystemRoot%\\System32\\icacls.exe" "%W%" /setowner "*S-1-5-32-544" >nul',
            # read on GitHub's Windows: `dir` of a folder that holds nothing ends with nought, so its exit says
            # nothing; the folder's own listing is written and read - a line of it that is not the listing's own
            # name is a thing in the folder
            'dir /b /a "%W%" >"%W%\\listing.txt" 2>nul',
            'if not exist "%W%\\listing.txt" goto :not_empty',   # I-1: the listing's writing judged
            # ADR-0011 C-3: the listing names its own file, and the listing command's failure ends the script
            '"%SystemRoot%\\System32\\findstr.exe" /x /c:"listing.txt" "%W%\\listing.txt" >nul',
            '"%SystemRoot%\\System32\\findstr.exe" /v /x /c:"listing.txt" "%W%\\listing.txt" >nul',
            'del /q "%W%\\listing.txt" >nul 2>nul',
            '>>"%W%\\console.crt" echo -----BEGIN CERTIFICATE-----',
            '>>"%W%\\console.crt" echo MIIBqDCCAU2gAwIBAgIUPOFT3XXUVKd4biGMxH3InyPLrhIwCgYIKoZIzj0EAwIw',
            '>>"%W%\\console.crt" echo -----END CERTIFICATE-----',
            '>>"%W%\\token.txt" echo ' + TOKEN,
            '>>"%W%\\header.txt" echo Authorization: Bearer ' + TOKEN,
            '"%SystemRoot%\\System32\\findstr.exe" /x /c:"-----END CERTIFICATE-----" "%W%\\console.crt" >nul',
            '"%SystemRoot%\\System32\\findstr.exe" /r "." "%W%\\token.txt" >nul',
            '"%SystemRoot%\\System32\\findstr.exe" /r "." "%W%\\header.txt" >nul',
            '"%SystemRoot%\\System32\\curl.exe" --disable --silent --show-error --fail --proto =https --max-redirs 0 '
            '--tlsv1.2 --cacert "%W%\\console.crt" --header "@%W%\\header.txt" --output "%W%\\bundle.zip" '
            '"https://console.example:8443/api/v1/bundle?system=windows"',
            '"%SystemRoot%\\System32\\certutil.exe" -hashfile "%W%\\bundle.zip" SHA256 >"%W%\\digest.txt"',
            '"%SystemRoot%\\System32\\findstr.exe" /i /x /c:"' + DIGEST + '" "%W%\\digest.txt" >nul',
            '"%SystemRoot%\\System32\\tar.exe" -xf "%W%\\bundle.zip" -C "%W%\\b"',
            '"%W%\\b\\raqib2-1.2.3-windows-agent-x64\\python\\python.exe" "%W%\\b\\raqib2-1.2.3-windows-agent-x64\\app" '
            'agent install --server "https://console.example:8443" --token-file "%W%\\token.txt" --ca '
            '"%W%\\console.crt"',
            'set "CODE=%ERRORLEVEL%"',
            'rmdir /s /q "%W%"',
            'if "%CODE%"=="0" set "CODE=7"'):
        assert line in lines, line
    # G-2: curl's first argument is --disable, the one place curl takes it
    (curl,) = [line for line in lines if "curl.exe" in line]
    assert curl.split(" ")[1] == "--disable"
    # F-2, G-1's order: elevated; the folder made, closed and seen empty before anything is written; each file read
    # back; the fetch; the digest before the unpacking; the bundle's own interpreter; the folder removed
    order = [lines.index(line) for line in lines if line.startswith((
        '"%SystemRoot%\\System32\\net.exe"', 'mkdir "%W%" ', '"%SystemRoot%\\System32\\icacls.exe" "%W%" /inh',
        '"%SystemRoot%\\System32\\icacls.exe" "%W%" /setowner', 'dir /b /a', '>>"%W%\\console.crt" echo -----BEGIN',
        '>>"%W%\\token.txt"', '"%SystemRoot%\\System32\\findstr.exe" /x /c:"-----END',
        '"%SystemRoot%\\System32\\curl.exe"', '"%SystemRoot%\\System32\\certutil.exe"',
        '"%SystemRoot%\\System32\\findstr.exe" /i', '"%SystemRoot%\\System32\\tar.exe"', '"%W%\\b\\', 'rmdir '))]
    assert order == sorted(order) and len(order) == 14
    said = [line for line in lines if line.startswith("echo raqib2 add-machine: ") and line[25:26].isdigit()]
    assert [line[25:27] for line in said] == ["1.", "2.", "3.", "4.", "5.", "6.", "7.", "8."]
    # G-3: every exit judged by whether it is nought - never `if errorlevel` - and the install's number carried out
    assert "if errorlevel" not in script.lower() and "call " not in script.lower()
    for at, line in enumerate(lines):
        if line.startswith(('"%SystemRoot%', 'mkdir ')) and "findstr.exe\" /r" not in line or line.startswith('"%W%'):
            if '/v /x /c:"listing.txt"' in line:   # I-1: one answer alone means empty - 1, no other line found;
                assert lines[at + 1] == 'if not "%ERRORLEVEL%"=="1" goto :not_empty', line   # nought or a fault refuses
                continue
            assert lines[at + 1] in ('if not "%ERRORLEVEL%"=="0" goto :' + lines[at + 1].split(":")[-1],
                                     'set "CODE=%ERRORLEVEL%"'), line
    assert lines[lines.index('set "CODE=%ERRORLEVEL%"') + 1] == 'if not "%CODE%"=="0" goto :not_installed'
    # C-3: a listing that listed nothing refuses - the command's exit read first, then its own name required in it
    at = lines.index('dir /b /a "%W%" >"%W%\\listing.txt" 2>nul')
    assert lines[at + 1:at + 5] == ['if not "%ERRORLEVEL%"=="0" goto :not_empty',
                                    'if not exist "%W%\\listing.txt" goto :not_empty',
                                    '"%SystemRoot%\\System32\\findstr.exe" /x /c:"listing.txt" "%W%\\listing.txt" >nul',
                                    'if not "%ERRORLEVEL%"=="0" goto :not_empty']
    # each failure a stop in words, with a number that is not 0; the folder removed on every way out after it is made
    for label in ("not_administrator", "no_folder", "not_closed", "not_empty", "not_written", "not_fetched",
                  "not_hashed", "not_the_bundle", "not_unpacked", "not_installed", "not_removed"):
        at = lines.index(":" + label)
        assert lines[at + 1].startswith("echo raqib2 add-machine: ")
        assert "goto :%s" % label in script
    assert script.count("exit /b") == 4 and lines[-2] == "exit /b %CODE%"
    assert "rem A run broken off" not in script and "leaves that folder there" in script   # G-3: said
    assert "Whatever already runs as that administrator" in script                       # G-4: said


def test_the_script_for_an_authority_s_certificate_names_none_and_tells_the_install_the_system_s_store(tmp_path):
    # G-6: no certificate written or named; nothing turned off
    for facts in (dict(facts_of(tmp_path), self_issued=False), facts_of(tmp_path, LEAF)):
        script = fixed(tmp_path, facts=facts)
        assert "console.crt" not in script and "--cacert" not in script and "BEGIN CERTIFICATE" not in script
        assert script.split("\r\n").count(
            '"%W%\\b\\raqib2-1.2.3-windows-agent-x64\\python\\python.exe" "%W%\\b\\raqib2-1.2.3-windows-agent-x64\\app" '
            'agent install --server "https://console.example:8443" --token-file "%W%\\token.txt" --system-store') == 1
        assert "this machine's own store" in script and "--disable --silent" in script


def test_no_line_holds_a_character_outside_the_allowed_sets_and_every_path_is_quoted(tmp_path):
    for script in (fixed(tmp_path), fixed(tmp_path, later=True), fixed(tmp_path, facts=facts_of(tmp_path, LEAF))):
        assert script.isascii()
        for line in script.split("\r\n"):
            assert set(line) <= machine.WINDOWS_LINE, line
            parts = line.split('"')
            assert len(parts) % 2 == 1, line
            bare = "".join(parts[0::2])
            # the shell's own: no & | < ^ ! ( ) ; , * outside quotes, and no percent sign but in a reference of its own
            assert not set(bare) & set("&|<^!();,*"), line
            assert not set(line) & set("&|<^!;,"), line
            assert "%" not in re.sub(r"%(SystemRoot|ProgramFiles|RANDOM|W|CODE|ERRORLEVEL)%", "", line), line
            # every %W% (a path) and every system tool lies inside double quotes
            assert not [p for p in parts[0::2] if "%W%" in p or "System32" in p], line
        lowered = script.lower()
        assert not [line for line in lowered.split("\r\n") if "powershell" in line and not line.startswith("rem ")]
        assert "--insecure" not in lowered and "--ssl-no-revoke" not in lowered and "temp" not in lowered
        assert " -k " not in lowered and "--globoff" not in lowered
    later = fixed(tmp_path, later=True).split("\r\n")
    assert ('"%W%\\b\\raqib2-1.2.3-windows-agent-x64\\python\\python.exe" "%W%\\b\\raqib2-1.2.3-windows-agent-x64\\app" '
            'agent install --later') in later


@pytest.mark.parametrize("bad", list("%^&|<>\"!();,= ") + ["\t", "a\nb", "a\rb", "\u00e9.example"])
def test_an_address_or_a_token_holding_a_character_the_shell_reads_is_refused(tmp_path, bad):
    assert refused(tmp_path, address="console%sexample" % bad) == "WINDOWS_NOT_PLAIN"
    assert refused(tmp_path, token=TOKEN[:40] + bad + TOKEN[41:]) == "WINDOWS_NOT_PLAIN"


@pytest.mark.parametrize("address", ["", "-console.example", "console..example", "a" * 254,
                                     "[2001:db8::10]", "https://console.example", "console.example:1", "10.1",
                                     "192.0.2"])
def test_an_address_not_of_its_form_is_refused(tmp_path, address):
    assert refused(tmp_path, address=address) == "WINDOWS_NOT_PLAIN"


@pytest.mark.parametrize("address", ["192.0.2.10", "2001:db8::10", "0.0.0.0", "::", "2001:db8::1%eth0"])
def test_an_address_by_number_is_refused_for_windows(tmp_path, address):
    # G-5: not measured, not offered
    assert refused(tmp_path, address=address) == "WINDOWS_BY_NUMBER"


@pytest.mark.parametrize("port", [0, 65536, True, "8443", None, -1])
def test_a_port_not_a_number_of_its_range_is_refused(tmp_path, port):
    assert refused(tmp_path, port=port) == "WINDOWS_NOT_PLAIN"


@pytest.mark.parametrize("token", ["", "x", TOKEN.upper(), TOKEN.replace(".", "-"), TOKEN[:33], TOKEN + "A" * 100,
                                   "0123456789abcdef0123456789abcdef." + "A" * 31, None])
def test_a_token_not_of_its_form_is_refused(tmp_path, token):
    assert refused(tmp_path, token=token) == "WINDOWS_NOT_PLAIN"


def test_a_certificate_that_is_not_plain_base64_lines_of_the_fingerprint_is_refused(tmp_path):
    facts = facts_of(tmp_path)
    assert facts["pem"] == SELF and machine.colons(facts["fingerprint"]) == SELF_FINGERPRINT
    lines = SELF.strip("\n").split("\n")
    for pem in ("\n".join(lines[:2] + ["%TEMP%"] + lines[2:]) + "\n",               # a line the shell reads
                "\n".join(lines[:2] + [lines[2][:10] + "&" + lines[2][11:]] + lines[3:]) + "\n",
                "\n".join(lines[:1] + ["Proc-Type: 4,ENCRYPTED"] + lines[1:]) + "\n",   # a header line
                "\n".join(lines[:-1]) + "\n",                                       # no end marker
                "\n".join(lines[:2] + lines[3:]) + "\n",                            # another certificate (no line)
                SELF.replace("MIIB", "MIIC", 1),                                    # another fingerprint
                "\n".join(lines[:1] + ["=AAA"] + lines[1:]) + "\n",
                SELF.replace("\n", "\r\n"), "", None, 7):
        assert refused(tmp_path, facts=dict(facts, pem=pem)) == "WINDOWS_NOT_PLAIN", pem
    assert refused(tmp_path, facts=dict(facts, fingerprint="AB" * 32)) == "WINDOWS_NOT_PLAIN"
    assert refused(tmp_path, facts=dict(facts, self_issued=None)) == "WINDOWS_NOT_PLAIN"
    assert refused(tmp_path, facts=None) == "WINDOWS_NOT_PLAIN"


def test_a_bundle_not_of_this_number_or_its_digest_is_refused(tmp_path):
    for given in (dict(fixed_bundle(), name=machine.windows_name("9.9.9")), dict(fixed_bundle(), digest="AB" * 32),
                  dict(fixed_bundle(), data=b""), {}, None):
        assert refused(tmp_path, bundle=given) == "WINDOWS_BUNDLE_DIFFERS"
    assert refused(tmp_path, bundle=fixed_bundle("1.2.3"), version="1.2.3 && x") == "NO_WINDOWS_BUNDLE"


def test_the_digest_step_holds_certutil_s_three_lines_as_measured():
    # docs/measurements/2026-12-01-windows-runner.md, the second reading: three lines, the second the digest in
    # lower-case hexadecimal with no space; findstr /i /x /c:"DIGEST" takes a whole line, whatever its case
    digest = hashlib.sha256(b"a bundle").hexdigest()
    said = ("SHA256 hash of C:\\a-folder\\bundle.zip:\r\n%s\r\nCertUtil: -hashfile command completed successfully.\r\n"
            % digest)
    assert machine.certutil_holds(said, digest) and machine.certutil_holds(said, digest.upper())
    assert not machine.certutil_holds(said, hashlib.sha256(b"another").hexdigest())
    spaced = " ".join(digest[i:i + 2] for i in range(0, 64, 2))   # an older certutil's shape: refused, not read
    assert not machine.certutil_holds(said.replace(digest, spaced), digest)
    assert not machine.certutil_holds(said.replace(digest, digest + " "), digest)
    assert not machine.certutil_holds(said.replace(digest, "x" + digest), digest)
    assert not machine.certutil_holds("", digest) and not machine.certutil_holds(said, "%s" % digest[:63])
    assert not machine.certutil_holds(said, None) and not machine.certutil_holds(None, digest)


# --- E3, F-3: the Windows endpoint's bundle read, carried, placed and served ---------------------------------------

def windows_zip(version=None):
    """A Windows endpoint's bundle's shape: its one folder, its install.cmd."""
    top = machine.windows_name(version or machine.__version__)
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, text in (("install.cmd", "@echo a made-up install\r\n"), ("README", "a made-up bundle\n")):
            archive.writestr(zipfile.ZipInfo(top + "/" + name, date_time=(2026, 1, 1, 0, 0, 0)), text)
    return data.getvalue()


def test_the_console_reads_the_windows_bundle_once_of_its_one_name_or_says_why_not(tmp_path):
    with pytest.raises(machine.Refused, match="NO_WINDOWS_BUNDLE"):
        machine.windows_bundle(None)
    with pytest.raises(machine.Refused, match="NO_WINDOWS_BUNDLE"):
        machine.windows_bundle(str(tmp_path))
    name = machine.windows_name() + ".zip"
    data = windows_zip()
    (tmp_path / name).write_bytes(data)
    (tmp_path / (name + ".sha256")).write_text("%s  %s\n" % ("00" * 32, name))
    with pytest.raises(machine.Refused, match="WINDOWS_BUNDLE_DIFFERS"):
        machine.windows_bundle(str(tmp_path))
    (tmp_path / (name + ".sha256")).write_text("%s  %s\n" % (hashlib.sha256(data).hexdigest(), name))
    got = machine.windows_bundle(str(tmp_path))
    assert got == {"name": machine.windows_name(), "file": name, "digest": hashlib.sha256(data).hexdigest(),
                   "data": data}
    assert machine.windows_name() == bundle.windows_name(machine.__version__)


def test_the_server_s_build_carries_the_windows_bundle_whole_with_its_digest_or_says_it_carries_none(tmp_path):
    work = tmp_path / "server"
    (work / bundle.ENDPOINT).mkdir(parents=True)
    path = tmp_path / (bundle.windows_name("0.3.0") + ".zip")
    path.write_bytes(windows_zip("0.3.0"))
    digest = bundle.carry_windows(str(path), "0.3.0", str(work))
    carried = work / bundle.ENDPOINT / path.name
    assert carried.read_bytes() == path.read_bytes() and digest == hashlib.sha256(path.read_bytes()).hexdigest()
    assert (work / bundle.ENDPOINT / (path.name + ".sha256")).read_text() == "%s  %s\n" % (digest, path.name)
    bundle.write_sums(str(work))
    sums = (work / "SHA256SUMS").read_text()
    assert "%s  endpoint/%s\n" % (digest, path.name) in sums
    for name, data, said in ((bundle.windows_name("0.2.0") + ".zip", windows_zip("0.2.0"), "not the Windows"),
                             (path.name, b"not a zip", "not a zip"),
                             (path.name, windows_zip("0.2.0"), "do not all lie under")):
        other = tmp_path / "other" / name
        other.parent.mkdir(exist_ok=True)
        other.write_bytes(data)
        with pytest.raises(bundle.Refused, match=said):
            bundle.carry_windows(str(other), "0.3.0", str(tmp_path / "unused"))


def test_a_carried_bundle_s_member_names_are_checked_whole_and_two_roads_at_once_refused(tmp_path):
    # G-7
    top = bundle.windows_name("0.3.0")
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr(top + "/install.cmd", "x")
        archive.writestr(top + "/../outside", "x")
    path = tmp_path / (top + ".zip")
    path.write_bytes(data.getvalue())
    (tmp_path / "server" / bundle.ENDPOINT).mkdir(parents=True)
    with pytest.raises(bundle.Refused, match="not of plain names"):
        bundle.carry_windows(str(path), "0.3.0", str(tmp_path / "server"))
    assert bundle.main(["--tree", ROOT, "--windows", "--windows-bundle", str(path)]) == 2


def test_the_build_is_given_the_windows_bundle_by_its_own_word(monkeypatch, tmp_path):
    seen = {}
    monkeypatch.setattr(bundle, "build", lambda *args, **kwargs: seen.update(kwargs))
    assert bundle.main(["--tree", ROOT, "--out", str(tmp_path), "--windows-bundle", "a.zip"]) == 0
    assert seen["windows"] == "a.zip"
    assert bundle.main(["--tree", ROOT, "--out", str(tmp_path)]) == 0 and seen["windows"] is None


# --- E2, E5, F-2, F-3: "Add a machine" for Windows on the page; the bundle served; each tenant its own --------------

def console_with_windows(s, tmp_path, pem=SELF, **kwargs):
    folder = tmp_path / "bundles"
    folder.mkdir()
    for name, data in ((machine.bundle_name() + ".tar", b"a made-up endpoint's bundle"),
                       (machine.windows_name() + ".zip", windows_zip())):
        (folder / name).write_bytes(data)
        (folder / (name + ".sha256")).write_text("%s  %s\n" % (hashlib.sha256(data).hexdigest(), name))
    return console_of(s, tmp_path, pem=pem, **kwargs)


@pytest.fixture
def windows(tmp_path, clock):
    s, code, _ = made(fx.sqlite_url(tmp_path))
    application = console_with_windows(s, tmp_path, pem=SELF)
    c = TestClient(application, base_url=CONSOLE, follow_redirects=False)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    yield {"store": s, "client": c, "app": application, "tenant": s.tenant_named("Alpha organisation"),
           "tmp": tmp_path, "cert": str(tmp_path / "console.crt"), "bundles": tmp_path / "bundles"}
    s.close()


def ask(c, system="windows", **data):
    page = c.get("/enrolment")
    return c.post("/enrolment", data=dict({"form": form_of(page), "act": "machine", "system": system,
                                           "address": "console.example", "mine": PASSWORD}, **data))


def made_on_page(got):
    page = html.unescape(got.text)
    (script,) = re.findall(r'<pre class="mono script windows">(.*?)</pre>', page, re.S)
    (token,) = re.findall(r'name="token" value="([0-9a-f]{32}\.[^"]+)"', got.text)
    return page, script, token


def download(c, page_response, **data):
    page = html.unescape(page_response.text)
    (form,) = re.findall(r'<form method="post" action="/enrolment/add-machine.cmd">\s*<input type="hidden" '
                         r'name="form" value="([^"]+)">', page)
    (token,) = re.findall(r'name="token" value="([0-9a-f]{32}\.[^"]+)"', page)
    return c.post("/enrolment/add-machine.cmd", data=dict({"form": form, "token": token,
                                                           "address": "console.example"}, **data))


def test_windows_is_offered_its_script_shown_with_its_digest_and_given_as_the_same_bytes(windows):
    s, tenant, c = windows["store"], windows["tenant"], windows["client"]
    page = c.get("/enrolment").text
    assert re.search(r'<input type="hidden" name="system" value="windows">', page)   # ADR-0029 I-2
    got = ask(c)
    assert got.status_code == 200
    page, shown, token = made_on_page(got)
    facts = machine.certificate_facts(windows["cert"])
    script = machine.windows_script("console.example", 8443, facts, machine.windows_bundle(str(windows["bundles"])),
                                    token)
    assert shown.replace("\r\n", "\n") == script.replace("\r\n", "\n") and token.startswith(tenant + ".")
    digest = hashlib.sha256(script.encode("ascii")).hexdigest()
    assert words.windows_digest(digest) in page and words.MACHINE_WINDOWS_MEASURED in page
    assert words.MACHINE_WINDOWS_SAYS in page and "sudo python3" not in page   # no one-line command for Windows
    (held,) = s.tokens(tenant)
    assert (held["uses"], held["used"], held["ends"]) == (1, 0, web.written(web.seconds(START) + 3600))
    assert s.windows_token(tenant, held["digest"], web.now()) == {"digest": held["digest"],
                                                                  "address": "console.example"}
    assert s.machine_token(tenant, held["digest"], web.now()) is None   # no address of a script for Linux
    assert "made to add one machine (windows) by console.example" in s.record(tenant, newest=True, limit=1)[0]["what"]
    given = download(c, got)
    assert given.status_code == 200 and given.content == script.encode("ascii")
    assert s.record(tenant, newest=True, limit=1)[0]["what"] == words.record_windows_script_given(held["digest"][:12],
                                                                                                "console.example")
    assert given.headers["content-disposition"] == 'attachment; filename="raqib2-add-machine.cmd"'
    assert given.headers["cache-control"] == "no-store"
    assert c.get("/enrolment/add-machine.cmd").status_code == 405


def test_the_download_keeps_the_console_s_rules_and_its_tenant(windows):
    s, tenant, c, app = windows["store"], windows["tenant"], windows["client"], windows["app"]
    got = ask(c)
    _page, _script, token = made_on_page(got)
    assert download(c, got, form="not the page's value").status_code == 403
    assert c.post("/enrolment/add-machine.cmd", data={"token": token, "address": "console.example"},
                  headers={"origin": "https://elsewhere.example"}).status_code == 403
    assert download(c, got, address="192.0.2.10").status_code == 404       # not the address it was made for
    assert download(c, got, token=token[:-1] + ("A" if token[-1] != "A" else "B")).status_code == 404
    assert download(c, got, token="%s.%s" % ("f" * 32, token.split(".")[1])).status_code == 404
    signed_out = TestClient(app, base_url=CONSOLE, follow_redirects=False)
    assert signed_out.post("/enrolment/add-machine.cmd", data={"token": token}).status_code == 303
    # an analyst of the same tenant: not an administrator
    add_account(s, tenant, "alpha-analyst", "analyst")
    analyst = TestClient(app, base_url=CONSOLE, follow_redirects=False)
    assert sign_in(analyst, "Alpha organisation", "alpha-analyst").status_code == 303
    page = analyst.get("/enrolment")
    assert analyst.post("/enrolment/add-machine.cmd", data={"form": form_of(page), "token": token,
                                                            "address": "console.example"}).status_code == 403
    # another tenant's administrator can neither see nor fetch it
    other = store.new_tenant_id()
    s.tenant_add(other, "Beta organisation", web.now())
    add_account(s, other, "beta-admin", "administrator")
    beta = TestClient(app, base_url=CONSOLE, follow_redirects=False)
    assert sign_in(beta, "Beta organisation", "beta-admin").status_code == 303
    page = beta.get("/enrolment")
    assert token not in page.text and token.split(".")[1] not in page.text
    for given in (token, "%s.%s" % (other, token.split(".")[1])):
        assert beta.post("/enrolment/add-machine.cmd", data={"form": form_of(page), "token": given,
                                                             "address": "console.example"}).status_code == 404
    assert s.tokens(other) == [] and len(s.tokens(tenant)) == 1
    # a token used, withdrawn or ended gives no script; nor does a Linux machine's token
    (held,) = s.tokens(tenant)
    s.token_withdraw(tenant, held["digest"], web.now(), ("alpha-admin", "withdrawn"))
    assert download(c, got).status_code == 404
    linux = ask(c, system="linux")
    (linux_token,) = re.findall(r'<code class="mono">([0-9a-f]{32}\.[A-Za-z0-9_-]{32,})</code>', linux.text)
    page = c.get("/enrolment")
    assert c.post("/enrolment/add-machine.cmd", data={"form": form_of(page), "token": linux_token,
                                                      "address": "console.example"}).status_code == 404


def test_the_bundle_route_serves_the_windows_bundle_by_its_word_to_a_good_token_alone(windows):
    s, tenant, c, app = windows["store"], windows["tenant"], windows["client"], windows["app"]
    _page, _script, token = made_on_page(ask(c))
    api = TestClient(app, base_url=CONSOLE)
    bearer = {"authorization": "Bearer " + token}
    got = api.get("/api/v1/bundle", params={"system": "windows"}, headers=bearer)
    assert got.status_code == 200 and got.content == windows_zip()
    assert got.headers["content-type"] == "application/zip"
    assert got.headers["content-disposition"] == "attachment; filename=%s.zip" % machine.windows_name()
    assert "the Windows endpoint's bundle fetched with the token" in s.record(tenant, newest=True, limit=1)[0]["what"]
    assert api.get("/api/v1/bundle", headers=bearer).content == b"a made-up endpoint's bundle"   # Linux's, as before
    for word in ("../../etc/passwd", "macos", "WINDOWS", "windows/../linux", ""):
        assert api.get("/api/v1/bundle", params={"system": word}, headers=bearer).status_code == 404
    unknown = api.get("/api/v1/bundle", params={"system": "windows"}, headers={"authorization": "Bearer x"})
    assert unknown.status_code != 200 and unknown.content != windows_zip()
    other = store.new_tenant_id()
    s.tenant_add(other, "Beta organisation", web.now())
    stolen = {"authorization": "Bearer %s.%s" % (other, token.split(".")[1])}   # its secret under another tenant
    assert api.get("/api/v1/bundle", params={"system": "windows"}, headers=stolen).status_code != 200


def signed_in_console(tmp_path, pem):
    s, code, _ = made(fx.sqlite_url(tmp_path))
    c = TestClient(console_with_windows(s, tmp_path, pem=pem), base_url=CONSOLE, follow_redirects=False)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    return s, c


def test_an_authority_s_certificate_gives_the_script_that_names_none_and_the_page_says_it_was_not_measured(
        tmp_path, clock):
    # G-6
    authority = made_certificate(["console.example"], ["192.0.2.10"], issuer="authority.example")
    s, c = signed_in_console(tmp_path, authority)
    page = html.unescape(c.get("/enrolment").text)
    assert '<input type="hidden" name="system" value="windows">' in page and words.MACHINE_WINDOWS_STORE in page
    got = ask(c)
    assert got.status_code == 200
    _page, script, _token = made_on_page(got)
    assert "--system-store" in script and "--cacert" not in script and "console.crt" not in script
    assert "names no certificate" in html.unescape(got.text)
    s.close()


def test_for_windows_the_page_offers_names_alone_and_refuses_an_address_by_number(tmp_path, clock):
    # G-5: an address by number is refused in words, nothing made; a certificate of addresses alone: not offered
    s, c = signed_in_console(tmp_path, made_certificate(["console.example"], ["192.0.2.10"]))
    got = ask(c, address="192.0.2.10")
    assert got.status_code == 400 and words.WINDOWS_BY_NUMBER in html.unescape(got.text)
    assert s.tokens(s.tenant_named("Alpha organisation")) == []
    assert ask(c, system="linux", address="192.0.2.10").status_code == 200   # Linux's as before
    s.close()
    other = tmp_path / "other"
    other.mkdir()
    s, c = signed_in_console(other, made_certificate([], ["192.0.2.10"]))
    page = html.unescape(c.get("/enrolment").text)
    assert 'name="system" value="windows"' not in page and words.WINDOWS_NO_NAME in page   # ADR-0029 I-2: no
    assert '<input type="hidden" name="system" value="linux">' in page   # form for it, and Linux's as before
    s.close()


def test_a_console_whose_windows_bundle_differs_from_its_digest_says_so(tmp_path, clock):
    s, code, _ = made(fx.sqlite_url(tmp_path))
    folder = tmp_path / "bundles"
    application = console_with_windows(s, tmp_path, pem=SELF)
    (folder / (machine.windows_name() + ".zip")).write_bytes(b"changed after the start")   # read once: not seen
    c = TestClient(application, base_url=CONSOLE, follow_redirects=False)
    assert first_run(c, code).status_code == 200
    assert sign_in(c, "Alpha organisation", "alpha-admin").status_code == 303
    assert ask(c).status_code == 200
    again = console_of(s, tmp_path)   # a console started after: the bundle does not match its digest
    c2 = TestClient(again, base_url=CONSOLE, follow_redirects=False)
    assert sign_in(c2, "Alpha organisation", "alpha-admin").status_code == 303
    assert words.WINDOWS_BUNDLE_DIFFERS in html.unescape(c2.get("/enrolment").text)


# --- E4, F-4: the rig's third part, by its seams --------------------------------------------------------------------

def test_the_rig_s_third_part_holds_the_measured_arguments_and_reads_its_answers():
    import windows_rig
    assert windows_rig.certificate_args("openssl", "c.cnf", "k.pem", "c.pem") == [
        "openssl", "req", "-x509", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
        "-sha256", "-days", "2", "-config", "c.cnf", "-extensions", "ext", "-keyout", "k.pem", "-out", "c.pem"]
    # G-5: the shape install-server.sh --self-signed writes, for localhost alone
    server = open(os.path.join(ROOT, "packaging", "linux", "install-server.sh"), encoding="ascii").read()
    for line in ("basicConstraints = critical,CA:FALSE", "keyUsage = critical,digitalSignature",
                 "extendedKeyUsage = serverAuth", "subjectKeyIdentifier = hash", "authorityKeyIdentifier = keyid:always"):
        assert line + "\n" in windows_rig.CERTIFICATE_CONFIG and '"%s"' % line in server
    assert "subjectAltName = DNS:localhost\n" in windows_rig.CERTIFICATE_CONFIG
    assert "-newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -sha256" in server
    assert windows_rig.name_not_held_args("c.pem", "o", 8443)[:1] == ["--disable"]
    assert windows_rig.name_not_held_args("c.pem", "o", 8443)[-1] == "https://127.0.0.1:8443/"
    assert windows_rig.folders_left("x", lambda _p: ["Raqib2-add-machine-123", "Raqib2", "other"]) == [
        "Raqib2-add-machine-123"]
    assert windows_rig.folders_left("x", lambda _p: []) == []
    assert windows_rig.folders_left("x", lambda _p: (_ for _ in ()).throw(OSError("no"))) is None
    assert windows_rig.MSYS == {"MSYS_NO_PATHCONV": "1", "MSYS2_ARG_CONV_EXCL": "*"}   # as the second probe
    assert windows_rig.code_of("raqib2 server init: ... digest:\n%s.Abcdefghijklmnopqrstuvwxyz012345\n" % ("0" * 32)) == \
        "0" * 32 + ".Abcdefghijklmnopqrstuvwxyz012345"   # ADR-0023 decision 2: TENANT.CODE
    assert windows_rig.code_of("raqib2 server init: refused\n") is None and windows_rig.code_of("") is None
    assert windows_rig.sqlite_url("C:\\a\\store.db") == "sqlite:///C:/a/store.db"
    own, installed, removed = windows_rig.script_lines(
        "raqib2 add-machine: 1. an administrator\r\nother words\r\nraqib2 add-machine: installed\r\n"
        "raqib2 add-machine: 8. its folder removed with the token\r\n")
    assert own[0] == "1. an administrator" and installed and removed
    assert windows_rig.script_lines("raqib2 add-machine: 8. its folder removed\r\nraqib2 add-machine: its folder "
                                    "could NOT be removed: remove it by hand\r\n")[1:] == (False, False)
    row = {"heard": "2026-12-01T00:00:00.000Z", "beat": 60, "os": "windows"}
    assert all(good for _w, _a, good in windows_rig.endpoint_read([row], 12))
    assert len(windows_rig.endpoint_read([row], 12)) == 4
    assert [good for _w, _a, good in windows_rig.endpoint_read([dict(row, os="linux")], 0)] == [True, True, False,
                                                                                                False]
    assert windows_rig.endpoint_read(None, 1) == [("the endpoint enrolled", "NOT read endpoint(s)", False)]
    assert windows_rig.endpoint_read([row, row], 1)[0][2] is False
    assert windows_rig.endpoint_read([row], windows_rig.LINES_MOST + 1)[3][2] is False
    assert windows_rig.endpoint_read([row], 1, since="2026-12-01T00:00:00.000Z")[1][2] is False   # not heard again
    assert windows_rig.endpoint_read([row], 1, since="2026-11-30T23:59:00.000Z")[1][2] is True
    assert windows_rig.CONSOLE_BOUND + windows_rig.SCRIPT_BOUND + windows_rig.HEARD_BOUND <= 600


def test_the_rig_s_fourth_part_reads_what_the_endpoint_said_of_its_policy_and_its_own_record(tmp_path):
    """ADR-0012 decisions 7, 8 (P3.3): the readings of the rig's fourth part, by their seams; its documents of the
    console's form - a catalog rule switched off, a rule of a made-up program, and one its engine refuses."""
    import windows_rig
    from raqib2 import policy as endpoint_policy
    from raqib2.server import policy as console_policy
    word, other = "p1-0123456789ab", "p2-0123456789ab"
    said = {"takes": True, "word": word, "off": [{"rule": "NET-TOOL", "why": "off by the policy " + word,
                                                  "cut": False}], "refused_word": None, "refused": None}
    assert all(good for _w, _a, good in windows_rig.policy_read(said, word))
    assert [good for _w, _a, good in windows_rig.policy_read(dict(said, off=None), word)] == [True, True, False]
    assert [good for _w, _a, good in windows_rig.policy_read(dict(said, word="none"), word)][1] is False
    assert windows_rig.policy_read(None, word) == [("the endpoint said it takes policies",
                                                    "it said nothing of policies", False)]
    refused = dict(said, refused_word=other, refused="its engine says: NO-SUCH-RULE: no such rule")
    assert all(good for _w, _a, good in windows_rig.policy_read(refused, word, other))
    assert windows_rig.policy_read(said, word, other)[-1][2] is False
    record = tmp_path / "policy-record.jsonl"
    record.write_text('{"word": "%s", "taken": true}\n{"word": "%s", "taken": false}\n' % (word, other))
    assert windows_rig.record_read(str(record), word, True) == ("%s taken; %s refused" % (word, other), True)
    assert windows_rig.record_read(str(record), other, True)[1] is False
    assert windows_rig.record_read(str(tmp_path / "none"), word, True) is None
    doc = console_policy.beat(console_policy.added(console_policy.switched(console_policy.empty(), "NET-TOOL", "off"),
                                                   windows_rig.MADE_UP), 10)
    assert console_policy.form(doc) == endpoint_policy.form(doc)
    assert windows_rig.NOT_A_RULE == endpoint_policy.canonical(endpoint_policy.form(json.loads(windows_rig.NOT_A_RULE)))
    from raqib2 import agent as endpoint_agent
    assert (windows_rig.RECORD, windows_rig.REFUSED_RECORD) == (endpoint_agent.POLICY_RECORD,
                                                                endpoint_agent.POLICY_REFUSED)
    assert windows_rig.POLICY_BOUND * 2 <= 600


def test_the_rig_bounds_the_script_and_ends_its_console_in_words(tmp_path):
    import subprocess
    import sys
    import windows_rig
    assert windows_rig.run_bounded([sys.executable, "-c", "print('said')"], str(tmp_path), 60, "unused") == (
        0, "said\n", "", None)
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    assert windows_rig.console_ended(child).startswith("ended by its stop: ")
    assert windows_rig.console_ended(child).startswith("had ended before its stop: ")


def test_the_rig_s_stand_serves_the_bundle_alone_to_the_token_alone():
    import http.server
    import windows_rig
    windows_rig.Stand.data, windows_rig.Stand.token = b"the bundle", "t.k"
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), windows_rig.Stand)   # its TLS is the rig's, on Windows
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % server.server_address[1]
    try:
        def get(path, token):
            request = urllib.request.Request(base + path, headers={"Authorization": "Bearer " + token})
            try:
                with urllib.request.urlopen(request, timeout=fx.HUNG) as answer:
                    return answer.status, answer.read()
            except urllib.error.HTTPError as exc:
                return exc.code, exc.read()
        assert get("/api/v1/bundle?system=windows", "t.k") == (200, b"the bundle")
        assert get("/api/v1/bundle?system=windows", "another")[0] == 404
        assert get("/api/v1/bundle", "t.k")[0] == 404 and get("/etc/passwd", "t.k")[0] == 404
        assert json.loads(get("/x", "t.k")[1]) == {"error": "no bundle"}
    finally:
        server.shutdown()
        server.server_close()
