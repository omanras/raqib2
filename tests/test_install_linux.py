"""ADR-0005 decisions 4 to 7 and Amendment A: the install scripts and the uninstall script, run whole against a
folder of the test's own (--root DIR) with the word that stops them before systemd (--no-systemd), and read for
what they wrote: the unit files, the modes, the environment file, the marks, the one-time code printed once,
the refusals, the uninstall's leaving and purging.

The scripts set their own PATH: under a root of a test the system's /usr/bin/python3 and /usr/bin/id are the
root's own, and here they are stand-ins of the tests' own. The venv's python is a stand-in too: it writes what
it was asked, and the arguments of its own process and of its parent, as /proc says them; its `raqib2 server
init` is raqib2's own, run on this tree, so that a SQLite store is truly made in the folder. Every command that
touches the system (systemctl, useradd, userdel, chown, runuser) is called by the scripts through one function
that refuses it under a root of a test, and every test reads that it never did. One test runs the endpoint's
install whole with this Python, its venv and its pip, on a bundle built here with no network."""

import hashlib
import io
import json
import os
import re
import shutil
import ssl
import stat
import subprocess
import sys

import pytest

import server_fixtures as sfx
from raqib2 import agent, bundle, cli
from raqib2.server import store

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGING = os.path.join(ROOT, "packaging", "linux")
STARTS_IT = "this starts it, as root: systemctl start raqib2-server.service"   # ADR-0028 decision 6
TOUCHING = ("systemctl", "useradd", "userdel", "chown", "runuser")
FAULT = "was called under a root of a test's own"
AGENT_WHEELS = ("raqib2-0.3.0-py3-none-any.whl", "raqib-0.17.0-py3-none-any.whl")
SERVER_WHEELS = AGENT_WHEELS + ("starlette-1.10.0-py3-none-any.whl",)
SECRET_URL = "postgresql+psycopg:///raqib2?host=db.example&user=raqib2&password=a-made-up-secret"

PYTHON3 = """#!/bin/sh
printf 'python3 %%s\\n' "$*" >> '%(log)s'
if [ "$1" = -I ] && [ "$2" = -c ]; then case "$3" in *libc_ver*) cat '%(libc)s' ;; *) cat '%(said)s' ;; esac; exit 0; fi
if [ "$1" = -I ] && [ "$2" = -m ] && [ "$3" = venv ]; then
    mkdir -p "$4/bin" && cp '%(venv_python)s' "$4/bin/python" && chmod 755 "$4/bin/python"; exit $?
fi
exit 9
"""
VENV_PYTHON = """#!/bin/sh
printf 'venv-python %%s\\n' "$*" >> '%(log)s'
tr '\\000' ' ' < /proc/$$/cmdline >> '%(cmdlines)s'; echo >> '%(cmdlines)s'
tr '\\000' ' ' < /proc/$PPID/cmdline >> '%(cmdlines)s'; echo >> '%(cmdlines)s'
if [ "$3" = pip ]; then [ ! -e '%(pip_fails)s' ] || exit 1; exit 0; fi
if [ "$3" = raqib2.cli ] && [ "$4" = --version ]; then echo "raqib2 0.3.0"; exit 0; fi
if [ "$3" = raqib2.cli ] && [ "$4" = server ] && [ "$5" = factor-key ]; then
    shift 3
    '%(real)s' -I -c 'import os, sys; t = sys.argv.pop(1); sys.path[:0] = [t, os.path.join(t, "engine")]; from raqib2.cli import main; sys.exit(main(sys.argv[1:]))' '%(tree)s' "$@" < /dev/null
    exit $?
fi
if [ "$3" = raqib2.cli ] && [ "$4" = server ]; then
    url=$(cat)
    printf '%%s\\n' "$url" > '%(given)s'
    case "$url" in sqlite:*) ;; *) [ -e '%(real_db)s' ] || { echo "raqib2 server init: made (a stand-in, for a database of its own)"; exit 0; } ;; esac
    shift 3
    printf '%%s\\n' "$url" | '%(real)s' -I -c 'import os, sys; t = sys.argv.pop(1); sys.path[:0] = [t, os.path.join(t, "engine")]; from raqib2.cli import main; sys.exit(main(sys.argv[1:]))' '%(tree)s' "$@"
    exit $?
fi
if [ "$3" = raqib2.cli ] && [ "$4" = agent ] && [ "$5" = enrol ]; then echo "raqib2 agent enrol: enrolled (a stand-in)"; exit 0; fi
if [ "$3" = raqib2.cli ] && [ "$4" = agent ] && [ "$5" = server ]; then echo "raqib2 agent server: moved (a stand-in)"; exit 0; fi
exit 9
"""
ID = """#!/bin/sh
cat '%(uid)s'
"""


class Fx:
    def __init__(self, tmp_path):
        self.tmp = tmp_path
        self.log, self.cmdlines, self.given = tmp_path / "calls.log", tmp_path / "cmdlines", tmp_path / "given"
        self.pip_fails = tmp_path / "pip-fails"
        self.real_db = tmp_path / "real-db"   # ADR-0017 A-1: where it is, a database of its own is the real cli's too
        for path in (self.log, self.cmdlines):
            path.write_text("")
        self.said = tmp_path / "python-says"
        self.said.write_text("3 12 x86_64\n")
        self.libc = tmp_path / "libc-says"
        self.libc.write_text("glibc 2.36\n")
        self.uid = tmp_path / "uid"
        self.uid.write_text("0\n")
        self.root = tmp_path / "root"
        (self.root / "usr" / "bin").mkdir(parents=True)
        words = {"log": self.log, "said": self.said, "libc": self.libc, "uid": self.uid, "venv_python": tmp_path / "venv-python",
                 "real": sys.executable, "tree": ROOT, "cmdlines": self.cmdlines, "given": self.given,
                 "pip_fails": self.pip_fails, "real_db": self.real_db}
        self.write(tmp_path / "venv-python", VENV_PYTHON % words)
        self.write(self.root / "usr" / "bin" / "python3", PYTHON3 % words)
        self.write(self.root / "usr" / "bin" / "id", ID % words)
        self.bundles = {}
        for role, wheels, scripts in (("server", SERVER_WHEELS, bundle.SERVER_SCRIPTS),
                                      ("agent", AGENT_WHEELS, bundle.AGENT_SCRIPTS)):
            folder = tmp_path / "bundles" / ("raqib2-0.3.0-linux-%s" % role)
            (folder / "wheels").mkdir(parents=True)
            for name in wheels:
                (folder / "wheels" / name).write_bytes(b"a made-up wheel: " + name.encode("ascii"))
            bundle.fill(ROOT, str(folder), list(wheels), scripts, "%s any" % role)
            self.bundles[role] = folder
        self.outputs = []

    @staticmethod
    def write(path, text):
        path.write_text(text)
        os.chmod(str(path), 0o755)

    def sums(self, role):
        bundle.write_sums(str(self.bundles[role]))

    def run(self, script, *args, root=True, env=None):
        role = "server" if script == "install-server.sh" else "agent" if script == "install-agent.sh" else (
            "server")
        argv = ["sh", str(self.bundles[role] / script)] + list(args)
        if root:
            argv += ["--root", str(self.root), "--no-systemd"]
        given = {"PATH": "/usr/bin:/bin", "LANG": "C", "HOME": str(self.tmp)}
        given.update(env or {})
        done = subprocess.run(argv, capture_output=True, text=True, env=given, timeout=300, cwd=str(self.tmp))
        self.outputs.append(done.stdout + done.stderr)
        return done

    def calls(self):
        return self.log.read_text().splitlines()

    def at(self, *parts):
        return self.root.joinpath(*parts)

    def files(self):
        return sorted(os.path.relpath(os.path.join(base, n), str(self.root)) for base, _d, names in
                      os.walk(str(self.root)) for n in names if not os.path.join(base, n).startswith(
                          str(self.root / "usr")))


@pytest.fixture
def fx(tmp_path):
    made = Fx(tmp_path)
    yield made
    assert not [out for out in made.outputs if FAULT in out], "a command that touches the system was called"


def mode(path):
    return stat.S_IMODE(os.lstat(str(path)).st_mode)


def server(fx, *more, env=None):
    return fx.run("install-server.sh", "--organisation", "Alpha organisation", *more, env=env)


def codes(text):
    return [line for line in text.splitlines() if re.fullmatch(r"(?:[0-9a-f]{32}\.)?[A-Za-z0-9_-]{32}", line)]


def secret_file(fx, url=SECRET_URL, name="db.txt", file_mode=0o600):
    path = fx.tmp / name
    path.write_text(url + "\n")
    os.chmod(str(path), file_mode)
    return path


def test_a_server_install_writes_its_unit_its_environment_file_its_state_and_its_mark_and_prints_the_code_once(fx):
    done = server(fx)
    assert done.returncode == 0, done.stderr
    unit = fx.at("etc", "systemd", "system", "raqib2-server.service")
    lines = unit.read_text().splitlines()
    assert mode(unit) == 0o644 and lines[0].startswith("# raqib2-install/1 server")
    for line in ("User=raqib2", "Group=raqib2", "EnvironmentFile=/etc/raqib2/server.env",
                 "ExecStart=/opt/raqib2/server/bin/python -I -m raqib2.cli server run --listen 127.0.0.1:8443 --factor-key /etc/raqib2/factor.key --keys /etc/raqib2/keys --state /var/lib/raqib2 --unit-restarts",
                 "Restart=on-failure", "SuccessExitStatus=75", "RestartForceExitStatus=75",   # ADR-0013 decision 7
                 "NoNewPrivileges=yes", "ProtectSystem=strict", "ReadWritePaths=/var/lib/raqib2 /etc/raqib2/keys", "PrivateTmp=yes",
                 "ProtectHome=yes", "WantedBy=multi-user.target"):
        assert line in lines, line
    env = fx.at("etc", "raqib2", "server.env")
    assert mode(env) == 0o600 and "RAQIB2_DB=sqlite:////var/lib/raqib2/raqib2.db" in env.read_text().splitlines()
    state = fx.at("var", "lib", "raqib2")
    assert mode(state) == 0o700 and (state / "raqib2.db").is_file()
    mark = fx.at("etc", "raqib2", "install-server").read_text().splitlines()
    for line in ("wrote /opt/raqib2/server", "wrote /var/lib/raqib2", "wrote /etc/raqib2/server.env",
                 "wrote /etc/systemd/system/raqib2-server.service", "config listen 127.0.0.1:8443"):
        assert line in mark, line
    assert len(codes(done.stdout)) == 1
    assert "stopped before systemd (--no-systemd)" in done.stdout
    assert "the console: http://127.0.0.1:8443/ on this machine alone" in done.stdout
    assert "the user raqib2: not made" in done.stdout
    pip = [line for line in fx.calls() if line.startswith("venv-python -I -m pip install --no-index --no-deps ")]
    assert len(pip) == 1 and "--only-binary=:all:" in pip[0] and all(name in pip[0] for name in SERVER_WHEELS)
    assert str(fx.bundles["server"]) not in pip[0]   # installed from the copy, not from the bundle's own folder
    assert [line for line in fx.calls() if " -m venv " in line][0].startswith("python3 -I -m venv ")
    assert not os.listdir(str(fx.at("var", "tmp")))   # the copy is gone
    again = server(fx)
    assert again.returncode == 0, again.stderr
    assert "the store is made already" in again.stdout and not codes(again.stdout)
    assert "what was configured is kept as it was" in again.stdout


def test_a_run_again_says_the_console_s_own_settings_rule_names_the_way_back_and_uninstall_leaves_them(fx):
    """ADR-0013 decisions 4, 8: settings made on the console rule over what the install gives the unit."""
    assert server(fx).returncode == 0
    console = fx.at("var", "lib", "raqib2", "console")
    console.mkdir(mode=0o700)
    (console / "settings.json").write_text("{}")
    again = server(fx)
    assert again.returncode == 0, again.stderr
    assert "the console's own settings, made on its page, are kept in" in again.stdout
    assert "raqib2.cli server forget --state /var/lib/raqib2, then start raqib2-server.service again" in (
        again.stdout)
    # ADR-0013 A-8: the closing lines point to the console's page, not to the unit's address and certificate
    assert "the console: its address and its certificate are the ones set on its own page" in again.stdout
    assert "the console: http://127.0.0.1:8443/" not in again.stdout
    done = fx.run("uninstall.sh", "server")
    assert done.returncode == 0, done.stderr
    assert "left with it: the installation's settings made on the console, %s" % console in done.stdout


def test_a_server_with_a_certificate_keeps_it_on_a_run_again_and_says_each_change(fx, tmp_path):
    cert, key = tmp_path / "cert.txt", tmp_path / "secret.txt"
    cert.write_text("a made-up certificate\n")
    key.write_text("a made-up private part\n")
    done = server(fx, "--listen", "192.0.2.10:443", "--cert", str(cert), "--key", str(key))
    assert done.returncode == 0, done.stderr
    unit = fx.at("etc", "systemd", "system", "raqib2-server.service")
    want = ("ExecStart=/opt/raqib2/server/bin/python -I -m raqib2.cli server run --listen 192.0.2.10:443 --cert "
            "/etc/raqib2/server.crt --key /etc/raqib2/server.key --factor-key /etc/raqib2/factor.key --keys /etc/raqib2/keys --state "
            "/var/lib/raqib2 --unit-restarts")
    assert want in unit.read_text().splitlines()
    assert mode(fx.at("etc", "raqib2", "server.key")) == 0o640 and mode(fx.at("etc", "raqib2", "server.crt")) == 0o644
    assert "the console: https://192.0.2.10:443/" in done.stdout
    again = server(fx)   # run again with neither: the address and the certificate are kept
    assert again.returncode == 0, again.stderr
    assert want in unit.read_text().splitlines() and "kept as they were" in again.stdout
    moved = server(fx, "--listen", "192.0.2.10:8443")
    assert moved.returncode == 0, moved.stderr
    assert "changed: the address: 192.0.2.10:443, now 192.0.2.10:8443" in moved.stdout


def test_a_server_behind_the_organisation_s_proxy_says_its_origin_and_refuses_one_with_a_path(fx):
    done = server(fx, "--origin", "https://console.example")
    assert done.returncode == 0, done.stderr
    lines = fx.at("etc", "systemd", "system", "raqib2-server.service").read_text().splitlines()
    assert ("ExecStart=/opt/raqib2/server/bin/python -I -m raqib2.cli server run --listen 127.0.0.1:8443 --origin "
            "https://console.example --factor-key /etc/raqib2/factor.key --keys /etc/raqib2/keys --state /var/lib/raqib2 --unit-restarts") in lines
    assert "the console: https://console.example (the organisation's proxy" in done.stdout
    refused = server(fx, "--origin", "https://console.example/a/path")
    assert refused.returncode == 2 and "scheme and host alone" in refused.stderr
    wide = server(fx, "--listen", "192.0.2.10:8443")
    assert wide.returncode == 2 and "loopback address alone" in wide.stderr


def test_the_database_s_url_stands_on_no_command_line_of_the_real_processes(fx):
    done = server(fx, "--db-file", str(secret_file(fx)))
    assert done.returncode == 0, done.stderr
    assert fx.given.read_text().strip() == SECRET_URL   # it reached init by its input alone
    said = fx.cmdlines.read_text()
    assert "raqib2.cli server init" in said and "a-made-up-secret" not in said
    assert "a-made-up-secret" not in done.stdout + done.stderr
    env = fx.at("etc", "raqib2", "server.env")
    assert mode(env) == 0o600 and "RAQIB2_DB=%s" % SECRET_URL in env.read_text().splitlines()
    fx.cmdlines.write_text("")
    again = server(fx, env={"RAQIB2_DB": SECRET_URL.replace("a-made-up-secret", "another-made-up-one")})
    assert again.returncode == 0, again.stderr
    assert "changed: the database: given anew (its URL is not said" in again.stdout
    assert "another-made-up-one" not in fx.cmdlines.read_text() + again.stdout


def test_a_run_again_keeps_the_database_unless_it_is_given_anew(fx):
    assert server(fx, "--db-file", str(secret_file(fx))).returncode == 0
    again = server(fx)
    assert again.returncode == 0, again.stderr
    assert "RAQIB2_DB=%s" % SECRET_URL in fx.at("etc", "raqib2", "server.env").read_text().splitlines()
    assert "changed:" not in again.stdout


@pytest.mark.parametrize("how,words", [
    (["--db", SECRET_URL], "--db URL is not taken"),
    ("open", "can be read by others"),
    (["--db-file", "!sqlite:////var/tmp/elsewhere.db"], "a SQLite URL outside the state"),
    (["--db-file", "!sqlite:////var/lib/raqib2/../raqib2.db"], "a SQLite URL outside the state")])
def test_the_database_is_refused_on_a_command_line_open_to_others_or_sqlite_outside_the_state(fx, how, words):
    if how == "open":
        how = ["--db-file", str(secret_file(fx, file_mode=0o644))]
    elif how[1].startswith("!"):
        how = ["--db-file", str(secret_file(fx, url=how[1][1:]))]
    done = server(fx, *how)
    assert done.returncode == 2 and words in done.stderr, done.stderr
    assert fx.files() == []


def test_an_endpoint_install_enrols_by_its_token_file_and_writes_its_unit_its_home_and_its_mark(fx, tmp_path):
    token = tmp_path / "token.txt"
    token.write_text("a-made-up-token\n")
    done = fx.run("install-agent.sh", "--server", "https://console.example", "--token-file", str(token), "--name",
                  "alpha-laptop.example")
    assert done.returncode == 0, done.stderr
    home = fx.at("var", "lib", "raqib2-agent")
    assert mode(home) == 0o700 and mode(home / "engine") == 0o700
    enrol = [line for line in fx.calls() if " agent enrol " in line]
    assert enrol == ["venv-python -I -m raqib2.cli agent enrol --home %s --server https://console.example "
                     "--token-file %s --events %s --name=alpha-laptop.example" % (
                         home, token, os.path.join(str(home), "engine", ".raqib", "host", "events.jsonl"))]
    assert "a-made-up-token" not in fx.log.read_text() + fx.cmdlines.read_text()   # on no command line
    pip = [line for line in fx.calls() if " pip install " in line]
    assert len(pip) == 1 and all(name in pip[0] for name in AGENT_WHEELS) and "starlette" not in pip[0]
    unit = fx.at("etc", "systemd", "system", "raqib2-agent.service")
    lines = unit.read_text().splitlines()
    assert mode(unit) == 0o644 and lines[0].startswith("# raqib2-install/1 agent")
    for line in ("ExecStart=/opt/raqib2/agent/bin/python -I -m raqib2.cli agent service --home /var/lib/raqib2-agent",
                 "KillMode=mixed", "NoNewPrivileges=yes", "ProtectSystem=strict", "ReadWritePaths=/var/lib/raqib2-agent",
                 "RuntimeDirectory=raqib2", "RuntimeDirectoryMode=0755",
                 "ReadOnlyPaths=/proc", "PrivateTmp=yes", "ProtectHome=read-only",
                 "CapabilityBoundingSet=CAP_SYS_PTRACE CAP_DAC_READ_SEARCH"):
        assert line in lines, line
    text = unit.read_text()
    assert not [line for line in lines if line.startswith("User=")]   # as root: decision 2
    assert "read every file" in text and "reach other processes" in text and "CAP_NET_ADMIN" in text   # A-6
    mark = fx.at("etc", "raqib2", "install-agent").read_text().splitlines()
    assert "wrote /var/lib/raqib2-agent" in mark and "wrote /opt/raqib2/agent" in mark


def test_an_endpoint_installed_to_enrol_later_waits_unenrolled_and_a_run_again_keeps_it(fx):
    done = fx.run("install-agent.sh", "--server", "https://console.example", "--later")
    assert done.returncode == 0, done.stderr
    assert not [line for line in fx.calls() if " agent enrol " in line]
    assert "not enrolled: the service is installed to run the engine's watch and wait" in done.stdout
    code, lines = agent.Agent(str(fx.at("var", "lib", "raqib2-agent"))).status()
    assert code == 2 and "not enrolled" in lines[0]
    neither = fx.run("install-agent.sh", "--server", "https://console.example")
    assert neither.returncode == 2 and "--later" in neither.stderr
    agent.write_private(str(fx.at("var", "lib", "raqib2-agent", "state.json")), b"{}")
    again = fx.run("install-agent.sh", "--later")
    assert again.returncode == 0, again.stderr
    assert "the enrolment in %s is kept as it was" % fx.at("var", "lib", "raqib2-agent") in again.stdout


def bad_sum(fx, role):
    with open(str(fx.bundles[role] / "wheels" / AGENT_WHEELS[0]), "ab") as handle:
        handle.write(b"changed")


def unlisted(fx, role):
    (fx.bundles[role] / "wheels" / "another-1.0-py3-none-any.whl").write_bytes(b"not in the sums")


def hidden(fx, role):
    (fx.bundles[role] / "wheels" / "deeper").mkdir()
    (fx.bundles[role] / "wheels" / "deeper" / ".hidden").write_bytes(b"not in the sums")


def linked(fx, role):
    os.symlink("/etc/hostname", str(fx.bundles[role] / "wheels" / "a-link"))


def old_python(fx, role):
    fx.said.write_text("3 10 x86_64\n")


def not_root(fx, role):
    fx.uid.write_text("1000\n")


def other_python(fx, role):
    (fx.bundles[role] / "TARGET").write_text("%s 3.99 x86_64\n" % role)
    fx.sums(role)


def open_python(fx, role):
    os.chmod(str(fx.at("usr", "bin", "python3")), 0o777)


def open_folder(fx, role):
    os.chmod(str(fx.at("usr", "bin")), 0o777)


def other_bundle(fx, role):
    (fx.bundles[role] / "TARGET").write_text("%s any\n" % ("agent" if role == "server" else "server"))
    fx.sums(role)


REFUSALS = [(bad_sum, "does not match its SHA256SUMS"), (unlisted, "is in the bundle and not in its SHA256SUMS"),
            (hidden, "wheels/deeper/.hidden is in the bundle and not in its SHA256SUMS"),
            (linked, "neither a file nor a folder"), (old_python, "is 3.10; 3.11 or later is needed"),
            (not_root, "run it as root"), (other_python, "are for Python 3.99 on x86_64"),
            (open_python, "can be written by others than root"), (open_folder, "can be written by others than root"),
            (other_bundle, "is not")]


@pytest.mark.parametrize("script", ["install-server.sh", "install-agent.sh"])
@pytest.mark.parametrize("change,words", REFUSALS, ids=[change.__name__ for change, _ in REFUSALS])
def test_an_install_refuses_and_writes_nothing(fx, script, change, words):
    role = "server" if script == "install-server.sh" else "agent"
    change(fx, role)
    args = ["--organisation", "Alpha"] if role == "server" else ["--server", "https://console.example", "--later"]
    done = fx.run(script, *args)
    assert done.returncode == 2 and words in done.stderr, done.stderr
    assert fx.files() == []
    assert not [line for line in fx.calls() if line.startswith("venv-python") or " -m venv " in line]


def test_an_install_that_finds_another_python_says_which_server_s_bundle_it_wants(fx):
    fx.said.write_text("3 14 x86_64\n")
    (fx.bundles["server"] / "TARGET").write_text("server 3.13 x86_64\n")
    fx.sums("server")
    done = server(fx)
    assert done.returncode == 2
    assert "the bundle for it is raqib2-0.3.0-linux-server-cp314-x86_64 (tools/build.sh --python 3.14)" in done.stderr


@pytest.mark.parametrize("script,args", [("install-server.sh", ["--organisation", "Alpha"]),
                                         ("install-agent.sh", ["--server", "https://console.example", "--later"]),
                                         ("uninstall.sh", ["agent"])])
def test_the_word_that_stops_before_systemd_is_needed_under_a_root_and_refused_at_the_real_root(fx, script, args):
    done = fx.run(script, *args, "--root", str(fx.root), root=False)
    assert done.returncode == 2 and "give --no-systemd with it" in done.stderr, done.stderr
    real = fx.run(script, *args, "--no-systemd", root=False)
    assert real.returncode == 2 and "never the real root" in real.stderr, real.stderr


@pytest.mark.parametrize("line,words", [
    ("raqib2:x:1001:1001:a person:/srv/raqib2:/bin/bash", "is not a system account (uid 1001)"),
    ("raqib2:x:998:998:a system account:/var/lib/raqib2:/bin/bash", "can log in (its shell is /bin/bash)"),
    ("raqib2:x:998:998:a system account:/var/lib/raqib2:/usr/sbin/nologin", None)])
def test_an_account_named_raqib2_that_no_install_of_ours_made_is_judged(fx, line, words):
    (fx.root / "etc").mkdir()
    (fx.root / "etc" / "passwd").write_text("root:x:0:0:root:/root:/bin/sh\n" + line + "\n")
    done = server(fx)
    if words is None:
        assert done.returncode == 0, done.stderr
        assert "a system account that cannot log in: it would be used" in done.stdout
    else:
        assert done.returncode == 2 and words in done.stderr, done.stderr


def test_an_install_stopped_half_way_leaves_nothing_the_next_run_refuses(fx):
    fx.pip_fails.write_text("")
    failed = fx.run("install-agent.sh", "--server", "https://console.example", "--later")
    assert failed.returncode == 1 and "could not be installed" in failed.stderr
    assert sorted(os.listdir(str(fx.at("opt", "raqib2")))) == []   # made under a new name, removed at the end
    fx.pip_fails.unlink()
    done = fx.run("install-agent.sh", "--server", "https://console.example", "--later")
    assert done.returncode == 0, done.stderr


def test_uninstall_server_names_what_it_leaves_and_purge_removes_each_and_says_it(fx):
    assert server(fx).returncode == 0
    placed = fx.at("etc", "raqib2", "server.crt")
    placed.write_text("an administrator's own file, not written by an install of ours\n")
    done = fx.run("uninstall.sh", "server")
    assert done.returncode == 0, done.stderr
    for gone in (("etc", "systemd", "system", "raqib2-server.service"), ("etc", "raqib2", "server.env"),
                 ("opt", "raqib2", "server")):
        assert not fx.at(*gone).exists(), gone
    assert placed.exists()   # not named in the mark: not touched
    assert fx.at("var", "lib", "raqib2", "raqib2.db").is_file()
    assert "left: the state, %s, and the database in it" % fx.at("var", "lib", "raqib2") in done.stdout
    assert "names what is left" in done.stdout
    assert "left with it: the installation's settings made on the console" not in done.stdout
    assert "left: the installation's key folder, %s" % fx.at("etc", "raqib2", "keys") in done.stdout   # ADR-0023 A-9
    assert fx.at("etc", "raqib2", "keys").is_dir()
    purged = fx.run("uninstall.sh", "server", "--purge")
    assert purged.returncode == 0, purged.stderr
    assert not fx.at("var", "lib", "raqib2").exists() and not fx.at("etc", "raqib2", "install-server").exists()
    assert not fx.at("etc", "raqib2", "keys").exists() and "removed: the installation's key folder" in purged.stdout
    assert "removed: the state and the database in it" in purged.stdout
    assert "left: the user raqib2, which no install of ours made here" in purged.stdout
    assert placed.exists()


def test_uninstall_server_says_a_database_of_its_own_server_is_never_removed(fx):
    assert server(fx, "--db-file", str(secret_file(fx))).returncode == 0
    done = fx.run("uninstall.sh", "server", "--purge")
    assert done.returncode == 0, done.stderr
    assert "not removed: the database the environment file named, on a server of its own" in done.stdout
    assert "a-made-up-secret" not in done.stdout + done.stderr


def test_uninstall_agent_names_the_credential_it_leaves_and_purge_removes_it(fx, tmp_path):
    token = tmp_path / "token.txt"
    token.write_text("a-made-up-token\n")
    assert fx.run("install-agent.sh", "--server", "https://console.example", "--token-file", str(token)).returncode == 0
    home = fx.at("var", "lib", "raqib2-agent")
    agent.write_private(str(home / "credential"), b"a-credential\n")
    agent.write_private(str(home / "state.json"), b"{}")
    done = fx.run("uninstall.sh", "agent")
    assert done.returncode == 0, done.stderr
    assert not fx.at("etc", "systemd", "system", "raqib2-agent.service").exists()
    assert not fx.at("opt", "raqib2").exists()
    assert (home / "credential").is_file()
    assert "its credential (credential)" in done.stdout and "left: the agent's home" in done.stdout
    purged = fx.run("uninstall.sh", "agent", "--purge")
    assert purged.returncode == 0, purged.stderr
    assert not home.exists()
    for words in ("removed: the credential", "removed: the state", "removed: the engine's record"):
        assert words in purged.stdout, words


def test_uninstall_agent_of_an_endpoint_never_enrolled_names_no_credential(fx):
    assert fx.run("install-agent.sh", "--server", "https://console.example", "--later").returncode == 0
    done = fx.run("uninstall.sh", "agent")
    assert done.returncode == 0, done.stderr
    assert "its credential" not in done.stdout and "no credential is left: this endpoint was not enrolled" in done.stdout


def test_uninstall_touches_no_unit_that_is_not_ours(fx):
    assert fx.run("install-agent.sh", "--server", "https://console.example", "--later").returncode == 0
    unit = fx.at("etc", "systemd", "system", "raqib2-agent.service")
    unit.write_text("[Unit]\nDescription=someone else's\n")
    done = fx.run("uninstall.sh", "agent", "--purge")
    assert done.returncode == 2 and "is not ours" in done.stderr
    assert unit.read_text() == "[Unit]\nDescription=someone else's\n"


def test_the_systemd_branch_of_an_install_enables_then_restarts_its_unit_as_its_text_says():
    """A reading of the scripts' text alone: whether systemd does so is the field's (not measured)."""
    for name in ("install-server.sh", "install-agent.sh"):
        with open(os.path.join(PACKAGING, name), encoding="ascii") as handle:
            text = handle.read()
        role = name[len("install-"):-len(".sh")]
        assert "system systemctl enable raqib2-%s.service\n" % role in text
        assert "system systemctl restart raqib2-%s.service\n" % role in text and "--now" not in text


@pytest.mark.parametrize("path", [os.path.join(PACKAGING, name) for name in bundle.SCRIPTS] + [
    os.path.join(ROOT, "tools", "build.sh")])
def test_each_script_is_posix_sh_stops_at_its_first_fault_and_fetches_nothing(path):
    with open(path, "rb") as handle:
        data = handle.read()
    assert data.isascii()
    text = data.decode("ascii")
    assert text.startswith("#!/bin/sh\n") and "\nset -eu\n" in text
    for word in ("[[", "function ", "source ", "$'", "<<<", "${!", "pushd", "declare ", "local ", "curl", "wget",
                 "--index-url", "--extra-index-url", "--find-links"):
        # ADR-0010 A-1: build.sh --windows --fetch takes python.org's package by curl, once (its place: test_bundle.py)
        if word == "curl" and path.endswith("build.sh"):
            code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
            assert code.count("curl") == 1 and "--windows" in text
            continue
        assert word not in text, word
    done = subprocess.run(["sh", "-n", path], capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr
    if path.endswith("build.sh"):
        code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
        assert code.count("pip download") == 1 and 'if [ -n "$fetch" ]; then' in code   # --fetch alone
        return
    first = text.split("\nset -eu\n", 1)[1].splitlines()
    assert first[:3] == ["PATH=/usr/sbin:/usr/bin:/sbin:/bin", "export PATH", "umask 022"]   # A-1: its first acts
    assert first[4] == "cd /" and text.rstrip().endswith('main "$@"; exit "$?"')
    # ADR-0028 decision 6: install-server.sh says the one command that starts the service, in one sentence, word
    # for word, in three places, and (C-7) in a fourth, where it could not be stopped: words said to a person,
    # taken out here; every other systemctl is held as before
    told = 4 if path.endswith("install-server.sh") else 0
    assert text.count("systemctl start") == text.count(STARTS_IT + '"') == told
    for line in text.replace(STARTS_IT + '"', '"').replace("\\\n", " ").splitlines():
        code = line.split("#", 1)[0] if not line.lstrip().startswith("#") else ""
        for word in TOUCHING:
            for found in re.finditer(r"(?<![A-Za-z0-9_-])%s(?![A-Za-z0-9_-])" % word, code):
                assert code[:found.start()].rstrip().endswith("system"), line   # through system() alone
        if re.search(r'"\$(py|new/bin/python|venv/bin/python)" -', code):
            assert "clean " in code or "env -i" in code, line   # every interpreter isolated, its environment clean
            assert " -I " in code + " ", line


def test_the_readme_is_ascii_and_says_the_commands_no_signature_and_what_is_not_measured():
    with open(os.path.join(PACKAGING, "README"), "rb") as handle:
        data = handle.read()
    assert data.isascii()
    text = data.decode("ascii")
    assert "sudo sh install-server.sh --organisation" in text and "--db-file FILE" in text
    assert "sudo sh install-agent.sh --server https://console.example --token-file" in text
    assert "NO SIGNATURE" in text and "What is not measured" in text
    for words in ("CAP_NET_ADMIN", "ownership", "the real pip", "read every file", "reach other processes",
                  "--self-signed console.example,192.0.2.10", "--ca FILE", "The better way"):
        assert words in text, words
    # B-3: what the field read is a list of its own, each line naming the record it is read in
    read = text.split("What was read on a real machine\n", 1)[1].split("What is not measured\n", 1)
    entries = ("\n" + read[0]).split("\n- ")[1:]
    assert len(entries) >= 8
    for entry in entries:
        assert "(docs/measurements/2026-11-28-field-linux.md)" in entry, entry
        assert os.path.isfile(os.path.join(ROOT, "docs", "measurements", "2026-11-28-field-linux.md"))
    for gone in ("whether systemd takes the two units as written, on a real Ubuntu",
                 "that the engine's watch, run by the service with HOME inside the agent's home, writes"):
        assert gone not in read[1], gone


NAMES = "console.example,192.0.2.10"


def with_openssl(fx):
    """The system's own openssl, where the system has it, as the root's /usr/bin/openssl: a call of the real one."""
    real = shutil.which("openssl", path="/usr/bin:/bin")
    if real:
        fx.write(fx.at("usr", "bin", "openssl"), '#!/bin/sh\nexec %s "$@"\n' % real)
    return real


def no_openssl(done, fx):
    assert done.returncode == 2 and "refused: --self-signed makes the certificate with the system's own openssl" in (
        done.stderr) and "it is not there (on Debian and Ubuntu, the package openssl)" in done.stderr
    assert "--cert FILE --key FILE" in done.stderr and not fx.at("etc").exists() and not fx.at("var").exists()


def openssl(real, *args):
    return subprocess.run([real] + list(args), capture_output=True, text=True, timeout=60)


def test_a_console_other_machines_reach_by_a_certificate_the_system_s_openssl_makes_kept_on_a_run_again(fx):
    real = with_openssl(fx)
    done = server(fx, "--self-signed", NAMES)
    if not real:   # a system with no openssl: a refusal in words, and nothing written
        no_openssl(done, fx)
        return
    assert done.returncode == 0, done.stderr
    crt, key = fx.at("etc", "raqib2", "server.crt"), fx.at("etc", "raqib2", "server.key")
    assert mode(key) == 0o600 and mode(crt) == 0o644 and "PRIVATE KEY" in key.read_text()
    text = openssl(real, "x509", "-in", str(crt), "-noout", "-text").stdout
    assert "DNS:console.example" in text and "IP Address:192.0.2.10" in text and "CA:FALSE" in text
    assert openssl(real, "x509", "-in", str(crt), "-noout", "-checkend", str(3649 * 86400)).returncode == 0
    assert openssl(real, "x509", "-in", str(crt), "-noout", "-checkend", str(3651 * 86400)).returncode == 1
    unit = fx.at("etc", "systemd", "system", "raqib2-server.service")
    want = ("ExecStart=/opt/raqib2/server/bin/python -I -m raqib2.cli server run --listen 0.0.0.0:8443 --cert "
            "/etc/raqib2/server.crt --key /etc/raqib2/server.key --factor-key /etc/raqib2/factor.key --keys /etc/raqib2/keys --state "
            "/var/lib/raqib2 --unit-restarts")
    assert want in unit.read_text().splitlines()
    mark = fx.at("etc", "raqib2", "install-server").read_text().splitlines()
    for line in ("wrote /etc/raqib2/server.crt", "wrote /etc/raqib2/server.key", "config tls yes",
                 "config listen 0.0.0.0:8443", "config self-signed " + NAMES):
        assert line in mark, line
    print_ = openssl(real, "x509", "-in", str(crt), "-noout", "-fingerprint", "-sha256").stdout.split("=", 1)[1]
    assert ("the console: https://console.example:8443/ - it now answers on every IPv4 address of this machine, port "
            "8443, to whatever can reach it: a firewall is the organisation's") in done.stdout
    assert "they keep no one out" in done.stdout
    assert "its certificate: %s (made here, self-signed, for ten years; SHA-256 %s)" % (crt, print_.strip()) in (
        done.stdout)
    assert "--ca FILE" in done.stdout and "the better way (--cert FILE --key FILE)" in done.stdout
    assert "the key %s (0600; given to raqib2 by an install at the real root alone)" % key in done.stdout
    made = crt.read_bytes(), key.read_bytes()
    for again in (server(fx), server(fx, "--self-signed", NAMES), server(fx, "--self-signed", "192.0.2.10,CONSOLE.example")):
        # run again, with no word of it, or the same names as a set in another order or case: the certificate kept
        assert again.returncode == 0, again.stderr
        assert (crt.read_bytes(), key.read_bytes()) == made and want in unit.read_text().splitlines()
        assert "kept as" in again.stdout and "its certificate: %s" % crt in again.stdout
    other = server(fx, "--self-signed", "console.example")
    assert other.returncode == 0, other.stderr
    assert crt.read_bytes() != made[0] and mode(fx.at("etc", "raqib2", "server.key")) == 0o600
    assert "changed: the certificate: made anew for console.example (every endpoint must be given the new one" in (
        other.stdout)


def test_a_self_signed_certificate_is_refused_in_words_where_the_system_has_no_openssl(fx):
    no_openssl(server(fx, "--self-signed", NAMES), fx)


@pytest.mark.parametrize("more, words", [
    (("--self-signed", NAMES, "--origin", "https://console.example"), "--origin is for a proxy"),
    (("--self-signed", "console.example,", ), "comma-separated"),
    (("--self-signed", "console example"), "comma-separated"),
    (("--self-signed", "-console.example"), "is not a name of a machine"),
    (("--self-signed", "console.example,2001:db8::10"), "an IPv6 address is refused"),
    (("--self-signed", "console.example:8443"), "holds a colon"),
    (("--self-signed", "console.example,192.0.2.300"), "is not an IPv4 address"),
    (("--self-signed", "console.example,192.0.2"), "is not an IPv4 address"),
    (("--self-signed", "console.example,192.0.02.10"), "is not an IPv4 address"),
    (("--self-signed", "console..example"), "is not a name of a machine"),
], ids=["origin", "trailing-comma", "space", "leading-dash", "ipv6", "port", "octet", "three-parts", "leading-zero",
        "empty-label"])
def test_a_self_signed_certificate_of_wrong_words_is_refused_and_nothing_written(fx, more, words):
    with_openssl(fx)
    done = server(fx, *more)
    assert done.returncode == 2 and words in done.stderr and not fx.at("etc").exists()


def test_a_self_signed_certificate_and_a_given_one_are_one_or_the_other(fx, tmp_path):
    with_openssl(fx)
    cert, key = tmp_path / "cert.txt", tmp_path / "secret.txt"
    cert.write_text("a made-up certificate\n")
    key.write_text("a made-up private part\n")
    done = server(fx, "--self-signed", NAMES, "--cert", str(cert), "--key", str(key))
    assert done.returncode == 2 and "one or the other" in done.stderr and not fx.at("etc").exists()


def over_tls(cert, key, send, served):
    """socket.create_connection in process, no port: each connection a pair of sockets, the console's end served
    by a thread under the certificate and its key, its one request given to send (the console's app, in process)."""
    import socket
    import ssl
    import threading

    def serve(sock):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        sock.settimeout(10)
        try:
            with context.wrap_socket(sock, server_side=True) as tls:
                data = b""
                while b"\r\n\r\n" not in data:
                    chunk = tls.recv(65536)
                    if not chunk:
                        return
                    data += chunk
                head, _, body = data.partition(b"\r\n\r\n")
                lines = head.decode("latin-1").split("\r\n")
                method, path = lines[0].split(" ")[:2]
                headers = {k.strip().lower(): v.strip() for k, _, v in (line.partition(":") for line in lines[1:])}
                while len(body) < int(headers.get("content-length", "0")):
                    body += tls.recv(65536)
                status, answer = send(method, "https://console.example" + path, {
                    k: headers[k] for k in ("content-type", "authorization") if k in headers}, body)
                tls.sendall(b"HTTP/1.1 %d A\r\nContent-Type: application/json\r\nContent-Length: %d\r\n"
                            b"Connection: close\r\n\r\n" % (status, len(answer)) + answer)
        except (ssl.SSLError, OSError) as exc:
            served.append(exc)   # a handshake the agent refused ends here
        finally:
            sock.close()

    class Pair(socket.socket):
        def setsockopt(self, level, *args):
            if level != socket.IPPROTO_TCP:   # TCP's own options mean nothing to a pair of sockets
                socket.socket.setsockopt(self, level, *args)

    def create_connection(address, timeout=None, source_address=None, *more, **kw):
        mine, theirs = socket.socketpair()
        mine = Pair(socket.AF_UNIX, socket.SOCK_STREAM, fileno=mine.detach())
        mine.settimeout(10)
        thread = threading.Thread(target=serve, args=(theirs,), daemon=True)
        thread.start()
        served.append(thread)
        return mine
    return create_connection


def test_an_agent_given_that_certificate_by_ca_is_taken_and_one_without_it_or_for_another_name_refuses_it(
        fx, tmp_path, monkeypatch):
    import socket

    import server_fixtures
    import test_ingest
    real = with_openssl(fx)
    done = server(fx, "--self-signed", NAMES)
    if not real:   # no openssl, no certificate: the refusal in words is what this system shows
        no_openssl(done, fx)
        return
    assert done.returncode == 0, done.stderr
    crt, key = str(fx.at("etc", "raqib2", "server.crt")), str(fx.at("etc", "raqib2", "server.key"))
    s, _tenant, application, c = test_ingest.console_of(server_fixtures.sqlite_url(tmp_path))
    served = []
    try:
        _got, token = test_ingest.make_token(c, uses="2")
        for name in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY",
                     "no_proxy", "NO_PROXY"):
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setattr(socket, "create_connection", over_tls(crt, key, test_ingest.wire(application), served))
        with pytest.raises(agent.Fault) as no_ca:   # the system's store does not hold a certificate made here
            agent.Agent(str(tmp_path / "a1")).enrol("https://console.example:8443", token, name="alpha-one.example")
        assert "the console's certificate is refused by this agent" in str(no_ca.value), no_ca.value
        assert "self-signed" in str(no_ca.value)
        with pytest.raises(agent.Fault) as other:   # a name the certificate does not hold
            agent.Agent(str(tmp_path / "a2")).enrol("https://other.example:8443", token, name="alpha-two.example",
                                                    ca=crt)
        assert "the console's certificate is refused by this agent" in str(other.value)
        assert "other.example" in str(other.value)
        for n, url in enumerate(("https://console.example:8443", "https://192.0.2.10:8443"), 3):
            home = str(tmp_path / ("a%d" % n))
            assert agent.Agent(home).enrol(url, token, name="alpha-%d.example" % n, ca=crt) == "alpha-%d.example" % n
            assert agent.Agent(home).state["enrolled"] is True and agent.Agent(home).state["ca"] == crt
        assert sum(1 for item in served if isinstance(item, Exception)) == 2   # the two refused, at the handshake
    finally:
        for item in served:
            if not isinstance(item, Exception):
                item.join(10)
        s.close()


# ADR-0001 D-5: the system's own Python, the one the install takes at the real root.
SYSTEM_PYTHON = "/usr/bin/python3"


def protection_of(path):
    """What install-agent.sh's judged() says of a file outside a root of a test: None where the file, resolved, and
    every folder above it are root's or the runner's and can be written by no other; else its words."""
    p, runner = os.path.realpath(path), os.getuid()
    while True:
        st = os.stat(p)
        if st.st_uid not in (0, runner):
            return "%s is not root's" % p
        if st.st_mode & 0o022:
            return "%s can be written by others than root" % p
        if p == os.sep:
            return None
        p = os.path.dirname(p)


def system_python_unfit():
    """ADR-0001 E-1: why the system's own Python does not fit the whole install here - None where it fits: it is
    there, it and every folder above it are root's (or the runner's) and written by no other, as the install judges
    it, it is 3.11 or later, and it has its venv and the pip venv installs (ensurepip; on Debian and Ubuntu the
    package python3-venv). The endpoint's bundle is for any Python from 3.11."""
    if not os.path.isfile(SYSTEM_PYTHON):
        return "%s is not there" % SYSTEM_PYTHON
    fault = protection_of(SYSTEM_PYTHON)
    if fault is not None:
        return fault
    probe = subprocess.run([SYSTEM_PYTHON, "-I", "-c", "import ensurepip, sys, venv; ensurepip.version(); "
                            "sys.exit(0 if sys.version_info >= (3, 11) else 1)"], capture_output=True, timeout=60)
    if probe.returncode != 0:
        return "%s is older than 3.11, or has no venv and ensurepip (exit %d): %s" % (
            SYSTEM_PYTHON, probe.returncode, probe.stderr.decode("ascii", "replace").strip()[-300:])
    return None


def built_agent_bundle(tmp_path):
    from test_bundle import repack
    given, out = tmp_path / "wheels", tmp_path / "out"
    for folder in (given, out):
        folder.mkdir(parents=True)
    for _name, _version, _role, dist in bundle.needed(ROOT)[0]:
        repack(dist, str(given))
    return bundle.build(ROOT, str(out), [str(given)], None, say=lambda text: None,
                        lock_path=str(tmp_path / "wheels.lock"))[0]


def runs_in(tmp_path, folder, root, outputs):
    """The bundle's scripts, run as root says (a stand-in id), under the test's root, with no systemd."""
    uid = tmp_path / "uid"
    uid.write_text("0\n")
    Fx.write(root / "usr" / "bin" / "id", ID % {"uid": uid})
    env = {"PATH": "/usr/bin:/bin", "LANG": "C", "HOME": str(tmp_path)}

    def run(script, *args):
        done = subprocess.run(["sh", os.path.join(folder, script)] + list(args) + ["--root", str(root),
                              "--no-systemd"], capture_output=True, text=True, env=env, timeout=300)
        outputs.append(done.stdout + done.stderr)
        return done
    return run


def ours_left(root):
    return [os.path.relpath(os.path.join(base, n), str(root)) for base, dirs, names in os.walk(str(root))
            for n in dirs + names if "raqib2" in n]


def test_the_whole_install_with_a_python_of_the_system_s_own_that_is_root_s_its_venv_and_pip(tmp_path):
    """ADR-0001 E-1: the bundles made by the build from wheels of the tests' own (no network); install-agent.sh run
    whole on the endpoint's with the system's own Python, root's, as the root's /usr/bin/python3, its venv and its
    pip (--no-index); then the engine at its pin answers from the venv made, the status says the endpoint waits
    unenrolled, and uninstall --purge leaves nothing of ours. Where no Python of the system's own fits, this test
    fails and says so: a test that did not run is not a test that passed (the Linux job installs python3-venv
    before the gate)."""
    from raqib2 import engine
    unfit = system_python_unfit()
    if unfit is not None:
        pytest.fail("the whole install cannot be read on this machine: no Python of the system's own fits (%s)"
                    % unfit, pytrace=False)
    root = tmp_path / "root"
    (root / "usr" / "bin").mkdir(parents=True)
    folder = built_agent_bundle(tmp_path)
    os.symlink(SYSTEM_PYTHON, str(root / "usr" / "bin" / "python3"))
    outputs = []
    run = runs_in(tmp_path, folder, root, outputs)
    done = run("install-agent.sh", "--server", "https://console.example", "--later")
    assert done.returncode == 0, done.stderr
    python = str(root / "opt" / "raqib2" / "agent" / "bin" / "python")
    said = subprocess.run([python, "-I", "-m", "raqib", "--version"], capture_output=True, text=True, timeout=60)
    assert said.returncode == 0 and engine.VERSION in said.stdout + said.stderr
    home = str(root / "var" / "lib" / "raqib2-agent")
    status = subprocess.run([python, "-I", "-m", "raqib2.cli", "agent", "status", "--home", home],
                            capture_output=True, text=True, timeout=60)
    assert status.returncode == 2 and "not enrolled" in status.stdout
    # ADR-0015 C-3: the entry's command, as written, is the installed agent's own status command (asked for its help)
    exec_line = [line for line in (root / "etc" / "xdg" / "autostart" / "raqib2-status.desktop").read_text().splitlines()
                 if line.startswith("Exec=")]
    words = exec_line[0][len("Exec="):].split()
    assert words[0] == "/opt/raqib2/agent/bin/python" and words[1:] == ["-I", "-m", "raqib2.cli", "status", "--keep"]
    helped = subprocess.run([str(root) + words[0]] + words[1:] + ["--help"], capture_output=True, text=True,
                            timeout=60)
    assert helped.returncode == 0 and "--keep" in helped.stdout, helped.stderr
    purged = run("uninstall.sh", "agent", "--purge")
    assert purged.returncode == 0, purged.stderr
    assert "removed: the start at sign-in" in purged.stdout   # ADR-0015 C-3
    left = sorted(os.path.relpath(os.path.join(base, n), str(root)) for base, dirs, names in os.walk(str(root))
                  for n in dirs + names)
    assert not [path for path in left if "raqib2" in path], left
    assert not [text for text in outputs if FAULT in text]


def test_where_no_python_of_the_system_s_own_fits_the_reason_is_said(tmp_path, monkeypatch):
    # ADR-0001 E-1: the words the whole install's test fails with, where it cannot be read on a machine
    monkeypatch.setitem(globals(), "SYSTEM_PYTHON", str(tmp_path / "no-python"))
    assert system_python_unfit() == "%s is not there" % (tmp_path / "no-python")
    (tmp_path / "open").mkdir()
    planted = tmp_path / "open" / "python3"
    planted.write_text("#!/bin/sh\nexit 1\n")
    os.chmod(str(planted), 0o755)
    os.chmod(str(tmp_path / "open"), 0o777)
    monkeypatch.setitem(globals(), "SYSTEM_PYTHON", str(planted))
    assert system_python_unfit() == "%s can be written by others than root" % os.path.realpath(
        str(tmp_path / "open"))
    os.chmod(str(tmp_path / "open"), 0o755)
    assert protection_of(str(planted)) is None or not system_python_unfit().startswith(str(planted) + " is older")
    if protection_of(str(planted)) is None:   # a folder of the test's own whose path is judged clean
        assert system_python_unfit().startswith("%s is older than 3.11, or has no venv and ensurepip (exit 1)"
                                                % planted)


def test_the_refusal_of_a_python_that_others_can_write_in_the_install_s_own_words(tmp_path):
    """ADR-0001 D-5, as GitHub's runner showed it: the root's /usr/bin/python3 a link to a Python outside the root
    whose path can be written by others than root - here a file of the test's own in a folder open to all - is
    refused before it is run, in the install's own words, and nothing of ours is written."""
    root, elsewhere = tmp_path / "root", tmp_path / "tool-cache"
    for made in (root / "usr" / "bin", elsewhere):
        made.mkdir(parents=True)
    python3 = elsewhere / "python3"
    python3.write_text("#!/bin/sh\nexit 9\n")
    os.chmod(str(python3), 0o755)
    os.chmod(str(elsewhere), 0o777)
    os.symlink(str(python3), str(root / "usr" / "bin" / "python3"))
    refusal = protection_of(str(python3))
    assert refusal == "%s can be written by others than root" % os.path.realpath(str(elsewhere))
    outputs = []
    done = runs_in(tmp_path, built_agent_bundle(tmp_path), root, outputs)(
        "install-agent.sh", "--server", "https://console.example", "--later")
    assert done.returncode == 2 and done.stderr.splitlines()[-1] == (
        "raqib2 install-agent: refused: the system's Python, %s: %s" % (root / "usr" / "bin" / "python3", refusal))
    assert not ours_left(root) and not [text for text in outputs if FAULT in text]


def test_a_run_whose_openssl_fails_leaves_no_key_and_a_folder_of_the_configuration_open_to_others_is_refused(fx):
    fx.write(fx.at("usr", "bin", "openssl"), "#!/bin/sh\nwhile [ \"$#\" -gt 0 ]; do\n"
             "    if [ \"$1\" = -keyout ]; then echo 'a made-up private part' > \"$2\"; fi\n    shift\ndone\n"
             "echo 'a made-up failure of openssl' >&2\nexit 1\n")
    done = server(fx, "--self-signed", NAMES)
    assert done.returncode == 1 and "the system's openssl did not make the certificate" in done.stderr
    assert "a made-up failure of openssl" in done.stderr
    assert not [n for n in os.listdir(str(fx.at("etc", "raqib2"))) if n.startswith(("server.key", "server.crt"))], "a key was left"
    os.chmod(str(fx.at("etc", "raqib2")), 0o777)
    again = server(fx)
    assert again.returncode == 2 and "the folder of the configuration" in again.stderr
    assert "can be written by others than root" in again.stderr


def test_the_gate_says_in_its_own_line_where_the_system_has_no_openssl(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("gate_of_this_tree", os.path.join(ROOT, "tools", "gate.py"))
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    assert gate.openssl_line(str(tmp_path / "no-openssl")).startswith("not seen: a certificate made by install")
    real = tmp_path / "openssl"
    real.write_text("#!/bin/sh\n")
    os.chmod(str(real), 0o755)
    assert gate.openssl_line(str(real)) is None


def state_of_an_enrolment(fx, server_url):
    """The agent's state file as an enrolment writes it, in the root's agent home (the stand-in enrols nothing)."""
    home = fx.at("var", "lib", "raqib2-agent")
    home.mkdir(parents=True, exist_ok=True)
    os.chmod(str(home), 0o700)
    (home / "state.json").write_text('{"server": "%s", "name": "alpha-laptop.example", "enrolled": true}\n'
                                     % server_url)
    return home


def test_an_endpoint_install_run_again_with_later_and_another_server_moves_its_enrolment_and_says_so(fx, tmp_path):
    token = tmp_path / "token.txt"
    token.write_text("a-made-up-token\n")
    os.chmod(str(token), 0o600)
    first = fx.run("install-agent.sh", "--server", "http://127.0.0.1:8443", "--token-file", str(token))
    assert first.returncode == 0, first.stderr
    home = state_of_an_enrolment(fx, "http://127.0.0.1:8443")
    ca = tmp_path / "server.crt"
    ca.write_text("a made-up certificate\n")
    moved = fx.run("install-agent.sh", "--server", "https://console.example:8443", "--ca", str(ca), "--later")
    assert moved.returncode == 0, moved.stderr
    assert ("run again with --later and --server https://console.example:8443: the enrolment in %s is kept, its "
            "credential with it, and it is to send to https://console.example:8443" % home) in moved.stdout
    want = ("venv-python -I -m raqib2.cli agent server --home %s --server https://console.example:8443 --ca %s"
            % (home, fx.at("etc", "raqib2", "agent-ca.pem")))
    assert want in fx.calls() and "raqib2 agent server: moved (a stand-in)" in moved.stdout
    assert not [line for line in fx.calls() if " agent enrol " in line][1:]   # enrolled once, never again


def test_an_enrolled_agent_moved_to_a_console_behind_a_made_certificate_goes_on_sending(fx, tmp_path, monkeypatch):
    import socket

    import server_fixtures
    import test_ingest
    from raqib2 import cli
    real = with_openssl(fx)
    done = server(fx, "--self-signed", NAMES)
    if not real:
        no_openssl(done, fx)
        return
    crt, key = str(fx.at("etc", "raqib2", "server.crt")), str(fx.at("etc", "raqib2", "server.key"))
    s, tenant, application, c = test_ingest.console_of(server_fixtures.sqlite_url(tmp_path))
    served = []
    try:
        _got, token = test_ingest.make_token(c)
        home, events, name = str(tmp_path / "agent"), tmp_path / "events.jsonl", "alpha-laptop.example"
        one = agent.Agent(home, transport=test_ingest.wire(application))
        one.enrol("http://127.0.0.1:8443", token, name=name, events=str(events))
        clock = test_ingest.Clock()
        test_ingest.write(events, clock, "run-before", word="alpha")
        assert one.step()[0] == "sent"
        from raqib2 import service
        import io
        supervisor = service.Supervisor(home, out=io.StringIO())   # a transport of its own, made as it runs
        supervisor.transport = test_ingest.wire(application)      # as the one it made for the loopback console
        supervisor.send(force=True)
        assert supervisor.sender == "sending"
        for variable in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY",
                         "no_proxy", "NO_PROXY"):
            monkeypatch.delenv(variable, raising=False)
        monkeypatch.setattr(socket, "create_connection", over_tls(crt, key, test_ingest.wire(application), served))
        assert cli.main(["agent", "server", "--home", home, "--server", "http://console.example"]) == 2
        assert cli.main(["agent", "server", "--home", home, "--server", "https://console.example:8443",
                         "--ca", str(tmp_path / "no-such.crt")]) == 2
        assert cli.main(["agent", "server", "--home", home, "--server", "https://console.example:8443",
                         "--ca", crt]) == 0
        code, lines = agent.Agent(home).status()
        assert any(line.startswith("enrolled to https://console.example:8443 as %s (moved from "
                                   "http://127.0.0.1:8443 at " % name) for line in lines), lines
        with open(os.path.join(home, agent.CREDENTIAL)) as handle:
            assert handle.read().strip()   # the credential kept
        engine_events = service.engine_events(home)   # the service sends the engine's own file
        os.makedirs(os.path.dirname(engine_events), exist_ok=True)
        test_ingest.write(engine_events, clock, "run-after", word="beta")
        supervisor.send(force=True)   # the running service follows: its transport made anew, by the state's --ca
        assert supervisor.sender == "sending", supervisor.out.getvalue()
        assert "the sender: the console is now https://console.example:8443 (verified by %s)" % crt in (
            supervisor.out.getvalue())
        moved = agent.Agent(home)   # the agent alone: its own wire, the console's address and certificate from its state
        assert moved.step()[0] == "sent"
        page = c.get("/endpoint", params={"name": name}).text
        assert "alpha finding summary 0" in page and "beta finding summary 0" in page
        assert cli.main(["agent", "server", "--home", home, "--server", "https://console.example:8443",
                         "--ca", crt]) == 0   # the same again: nothing changed
    finally:
        for item in served:
            if not isinstance(item, Exception):
                item.join(10)
        s.close()


# --- ADR-0007 decisions 4 and 5, A-2, A-3, A-6: the server's bundle placing the endpoint's; the script run whole ---

def test_install_server_places_the_endpoint_s_bundle_where_root_alone_writes_and_runs_the_console_by_it(fx):
    agent_name = "raqib2-0.3.0-linux-agent"
    digest = bundle.carry_endpoint(str(fx.bundles["agent"]), agent_name, str(fx.bundles["server"]))
    fx.sums("server")
    state = fx.at("var", "lib", "raqib2")
    state.mkdir(parents=True)
    (state / "bundles").symlink_to(fx.tmp / "elsewhere")   # a name the service's user could have placed: not followed
    mark = fx.at("etc", "raqib2", "install-server")
    mark.parent.mkdir(parents=True)
    mark.write_text("# raqib2-install/1 server: what install-server.sh wrote, read by uninstall.sh server. Root's "
                    "alone.\nwrote /var/lib/raqib2\n")
    done = server(fx)
    assert done.returncode == 0, done.stderr
    placed = fx.at("opt", "raqib2", "bundles", agent_name + ".tar")
    assert placed.read_bytes() == (fx.bundles["server"] / "endpoint" / (agent_name + ".tar")).read_bytes()
    assert mode(placed) == 0o644 and mode(placed.parent) == 0o755 and mode(placed.parent.parent) == 0o755
    assert (placed.parent / (agent_name + ".tar.sha256")).read_text().split()[0] == digest
    assert "the runner's here, root's at the real root; SHA-256 %s" % digest in done.stdout
    assert os.path.islink(str(state / "bundles")) and not (fx.tmp / "elsewhere").exists()
    unit = fx.at("etc", "systemd", "system", "raqib2-server.service").read_text()
    assert ("ExecStart=/opt/raqib2/server/bin/python -I -m raqib2.cli server run --listen 127.0.0.1:8443 --bundles "
            "/opt/raqib2/bundles --factor-key /etc/raqib2/factor.key --keys /etc/raqib2/keys --state /var/lib/raqib2 --unit-restarts") in unit
    again = server(fx)
    assert again.returncode == 0 and placed.read_bytes() and "wrote /opt/raqib2/bundles" in mark.read_text()
    gone = fx.run("uninstall.sh", "server")
    assert gone.returncode == 0 and not placed.parent.exists()


def test_install_server_places_the_windows_bundle_beside_the_linux_one_or_says_it_carries_none(fx, tmp_path):
    # ADR-0010 F-3: placed where root alone writes, held to its digest and to the server's bundle's list
    from test_windows_console import windows_zip
    bundle.carry_endpoint(str(fx.bundles["agent"]), "raqib2-0.3.0-linux-agent", str(fx.bundles["server"]))
    fx.sums("server")
    done = server(fx)
    assert done.returncode == 0, done.stderr
    assert ("this server's bundle carries no Windows endpoint's bundle: Windows cannot be added from this console"
            in done.stdout)
    path = tmp_path / "win" / (bundle.windows_name("0.3.0") + ".zip")
    path.parent.mkdir()
    path.write_bytes(windows_zip("0.3.0"))
    digest = bundle.carry_windows(str(path), "0.3.0", str(fx.bundles["server"]))
    fx.sums("server")
    done = server(fx)
    assert done.returncode == 0, done.stderr
    placed = fx.at("opt", "raqib2", "bundles", path.name)
    assert placed.read_bytes() == path.read_bytes() and mode(placed) == 0o644 and mode(placed.parent) == 0o755
    assert (placed.parent / (path.name + ".sha256")).read_text().split()[0] == digest
    assert "the Windows endpoint's bundle of this number: placed beside it" in done.stdout and digest in done.stdout
    gone = fx.run("uninstall.sh", "server")
    assert gone.returncode == 0 and not placed.parent.exists()


def test_install_server_refuses_a_windows_bundle_of_another_number_or_not_its_digest(fx, tmp_path):
    from test_windows_console import windows_zip
    bundle.carry_endpoint(str(fx.bundles["agent"]), "raqib2-0.3.0-linux-agent", str(fx.bundles["server"]))
    endpoint = fx.bundles["server"] / "endpoint"
    data = windows_zip("0.3.0")
    name = bundle.windows_name("0.3.0") + ".zip"
    (endpoint / name).write_bytes(data)
    (endpoint / (name + ".sha256")).write_text("%s  %s\n" % ("00" * 32, name))
    fx.sums("server")
    done = server(fx)
    assert done.returncode == 2 and "the Windows endpoint's bundle does not match its digest" in done.stderr
    (endpoint / (name + ".sha256")).write_text("%s  %s\n" % (hashlib.sha256(data).hexdigest(), name))
    (endpoint / "raqib2-0.3.0-windows-agent-x64-another.zip").write_bytes(data)   # G-7: two are refused
    fx.sums("server")
    done = server(fx)
    assert done.returncode == 2 and "carries more than one Windows endpoint's bundle" in done.stderr
    (endpoint / "raqib2-0.3.0-windows-agent-x64-another.zip").unlink()
    (endpoint / name).rename(endpoint / "raqib2-0.2.0-windows-agent-x64.zip")
    fx.sums("server")
    done = server(fx)
    assert done.returncode == 2 and "raqib2-0.2.0-windows-agent-x64.zip, is not of its number 0.3.0" in done.stderr
    assert not fx.at("opt", "raqib2", "bundles").exists()


def test_install_server_refuses_a_bundle_folder_not_its_own_another_number_or_not_its_digest(fx):
    bundle.carry_endpoint(str(fx.bundles["agent"]), "raqib2-0.2.0-linux-agent", str(fx.bundles["server"]))
    fx.sums("server")
    done = server(fx)
    assert done.returncode == 2 and "is not of its number 0.3.0" in done.stderr
    shutil.rmtree(str(fx.bundles["server"] / "endpoint"))
    bundle.carry_endpoint(str(fx.bundles["agent"]), "raqib2-0.3.0-linux-agent", str(fx.bundles["server"]))
    (fx.bundles["server"] / "endpoint" / "raqib2-0.3.0-linux-agent.tar.sha256").write_text("00" * 32 + "\n")
    fx.sums("server")
    done = server(fx)
    assert done.returncode == 2 and "does not match its digest" in done.stderr
    fx.at("opt", "raqib2", "bundles").mkdir(parents=True)
    done = server(fx)
    assert done.returncode == 2 and "bundles is there and is not an install of ours" in done.stderr


def test_install_agent_with_the_system_store_removes_a_certificate_an_earlier_install_kept(fx, tmp_path):
    ca = tmp_path / "ca.pem"
    ca.write_text("a made-up certificate\n")
    token = tmp_path / "token.txt"
    token.write_text("a-made-up-token\n")
    os.chmod(str(token), 0o600)
    assert fx.run("install-agent.sh", "--server", "https://console.example", "--ca", str(ca), "--later").returncode == 0
    kept = fx.at("etc", "raqib2", "agent-ca.pem")
    assert kept.exists()
    done = fx.run("install-agent.sh", "--server", "https://console.example", "--system-store", "--later")
    assert done.returncode == 0 and not kept.exists()
    assert "is removed: the console is verified by this machine's own store alone" in done.stdout
    both = fx.run("install-agent.sh", "--server", "https://console.example", "--ca", str(ca), "--system-store",
                  "--later")
    assert both.returncode == 2 and "--ca FILE or --system-store, not both" in both.stderr


AGENT_STAND_IN = """#!/bin/sh
printf '%%s\\n' "$@" > '%(args)s'
while [ "$#" -gt 0 ]; do
    case "$1" in
        --token-file) cat "$2" > '%(token)s'; stat -c '%%a %%u' "$2" > '%(token_mode)s' ;;
        --ca) cat "$2" > '%(ca)s' ;;
    esac
    shift
done
echo "install-agent.sh: a stand-in of the test"
"""


class Machine:
    """A machine to be given its agent: a root of the test's own, whose python3 runs a fetch with the console in
    process (machine_console.py), and a console's store holding an organisation and a token for one machine."""

    def __init__(self, tmp_path):
        from raqib2.server import machine, store, web
        self.tmp, self.machine, self.store = tmp_path, machine, store
        self.root = tmp_path / "machine"
        (self.root / "usr" / "bin").mkdir(parents=True)
        self.log, self.uid, self.config = tmp_path / "python3.log", tmp_path / "uid", tmp_path / "config.json"
        self.uid.write_text("0\n")
        self.cert, self.key = tmp_path / "console.crt", tmp_path / "console.key"
        subprocess.run(["/usr/bin/openssl", "req", "-x509", "-new", "-newkey", "ec", "-pkeyopt",
                        "ec_paramgen_curve:prime256v1", "-nodes", "-sha256", "-days", "2", "-subj",
                        "/CN=console.example", "-addext", "subjectAltName=DNS:console.example", "-keyout",
                        str(self.key), "-out", str(self.cert)], check=True, capture_output=True, timeout=300)
        self.seen = {name: tmp_path / ("seen-" + name) for name in ("args", "token", "token_mode", "ca")}
        self.bundles = self.serve_bundle(install=True)
        self.url = "sqlite:///" + str(tmp_path / "console.db")
        s = store.make(self.url)
        self.tenant = store.new_tenant_id()
        s.tenant_add(self.tenant, "Alpha organisation", web.now())
        secret, self.fetch = "a-made-up-token-of-one-machine-for-the-tests", "a-made-up-address-of-the-script-of-this-hour"
        self.digest = store.digest_of(secret)
        s.token_add(self.tenant, self.digest, web.written(web.seconds(web.now()) + 3600), 1, web.now(),
                    ("alpha-admin", "a token of the tests"), address="console.example",
                    fetch=store.digest_of(self.fetch))
        s.close()
        self.token = "%s.%s" % (self.tenant, secret)
        self.facts = machine.certificate_facts(str(self.cert))
        self.configure()
        Fx.write(self.root / "usr" / "bin" / "python3", "#!/bin/sh\nexec '%s' -I '%s' '%s' '%s' \"$@\"\n" % (
            sys.executable, os.path.join(ROOT, "tests", "machine_console.py"), self.config, self.log))
        Fx.write(self.root / "usr" / "bin" / "id", "#!/bin/sh\ncat '%s'\n" % self.uid)

    def serve_bundle(self, install=True, outside=None):
        """The endpoint's bundle the console serves: a folder holding a stand-in of install-agent.sh (or none), and
        a member outside its folder where outside names one; made into a tar with its digest."""
        name = self.machine.bundle_name()
        made = self.tmp / ("made-%d" % len(list(self.tmp.glob("made-*"))))
        folder = made / name
        folder.mkdir(parents=True)
        (folder / "README").write_text("a stand-in bundle of the tests\n")
        if install:
            Fx.write(folder / "install-agent.sh", AGENT_STAND_IN % self.seen)
        bundle.write_sums(str(folder))
        bundle.carry_endpoint(str(folder), name, str(made))
        if outside:
            import tarfile
            path = made / bundle.ENDPOINT / (name + ".tar")
            with tarfile.open(str(path), "a") as tar:
                info = tarfile.TarInfo(outside)
                tar.addfile(info, io.BytesIO(b""))
            (made / bundle.ENDPOINT / (name + ".tar.sha256")).write_text("%s  %s.tar\n" % (
                hashlib.sha256(path.read_bytes()).hexdigest(), name))
        self.bundles = made / bundle.ENDPOINT
        self.bundle = self.machine.endpoint_bundle(str(self.bundles))
        return self.bundles

    def configure(self, refuse=False):
        self.config.write_text(json.dumps({"tree": ROOT, "url": self.url, "cert": str(self.cert), "key": str(self.key),
                                           "bundles": str(self.bundles), "refuse": refuse}))

    def script(self, fingerprint=None, digest=None, size=None):
        facts = dict(self.facts, fingerprint=fingerprint or self.facts["fingerprint"])
        made = dict(self.bundle, digest=digest or self.bundle["digest"])
        if size is not None:
            made["data"] = b"x" * size
        path = self.tmp / "raqib2-add-machine.sh"
        path.write_text(self.machine.make("console.example", 8443, facts, made))
        return path

    def run(self, *args, root=True, **more):
        argv = ["sh", str(self.script(**more))] + list(args) + (["--root", str(self.root), "--no-systemd"] if root else
                                                                [])
        return subprocess.run(argv, capture_output=True, text=True, timeout=120, cwd=str(self.tmp),
                              env={"PATH": "/usr/bin:/bin", "LANG": "C"}, start_new_session=True,
                              stdin=subprocess.DEVNULL)

    def lines(self, start):
        return [line for line in self.log.read_text().splitlines() if line.startswith(start)] if (
            self.log.exists()) else []

    def on_terminal(self, typed):
        """The script run on a terminal of its own (a pty), the token typed at its prompt: (code, what it wrote,
        whether the terminal echoes after)."""
        import pty
        import select
        import termios
        script = self.script()
        pid, fd = pty.fork()
        if pid == 0:
            os.execve("/bin/sh", ["sh", str(script), "--root", str(self.root), "--no-systemd"],
                      {"PATH": "/usr/bin:/bin", "LANG": "C"})
        said = b""
        while b"not shown as typed" not in said:
            ready, _w, _x = select.select([fd], [], [], 30)
            assert ready, said
            said += os.read(fd, 4096)
        os.write(fd, typed)
        while True:
            ready, _w, _x = select.select([fd], [], [], 60)
            if not ready:
                break
            try:
                part = os.read(fd, 4096)
            except OSError:
                break
            if not part:
                break
            said += part
        _pid, status = os.waitpid(pid, 0)
        echo = bool(termios.tcgetattr(fd)[3] & termios.ECHO)
        os.close(fd)
        return os.waitstatus_to_exitcode(status), said.decode("utf-8", "replace"), echo


@pytest.fixture
def lab(tmp_path):
    return Machine(tmp_path)


def assert_installed(lab, done_text):
    args = lab.seen["args"].read_text().splitlines()
    work = os.path.dirname(args[3])
    assert args == ["--server", "https://console.example:8443", "--token-file", work + "/token", "--ca",
                    work + "/console.crt", "--root", str(lab.root), "--no-systemd"]
    assert work.startswith(str(lab.root / "var" / "tmp" / "raqib2-add-machine.")) and not os.path.exists(work)
    assert lab.seen["token"].read_text() == lab.token + "\n"
    assert lab.seen["token_mode"].read_text().split()[0] == "600"
    with open(str(lab.cert)) as handle:
        assert ssl.PEM_cert_to_DER_cert(lab.seen["ca"].read_text()) == ssl.PEM_cert_to_DER_cert(handle.read())
    assert lab.token not in lab.log.read_text() and lab.token not in "\n".join(args)   # on no command line
    assert "the console and the bundle are the ones written here" in done_text


def test_the_script_checks_the_console_and_the_bundle_over_one_connection_and_runs_install_agent_sh(lab):
    done = lab.run("--token-file", str(lab.token_file()))
    assert done.returncode == 0, done.stdout + done.stderr
    assert_installed(lab, done.stdout)
    assert lab.lines("connection ") == ["connection console.example 8443"]   # a second would fail here
    assert lab.lines("served ") == ["served /api/v1/bundle"]


def test_the_script_hands_the_organisation_s_own_authority_and_checks_the_console_by_it(lab):
    """ADR-0013 A-3: the third way - the organisation's own authority written in the script, the console checked by it
    (and its name, and its fingerprint), and handed to the agent as the file it trusts the console by."""
    from test_installation import Made
    authority = Made(names=(), ca=True, cn="Made-up authority", days=365)
    leaf = Made(names=("console.example",), issuer=authority)
    lab.cert.write_bytes(leaf.pem())
    lab.key.write_bytes(leaf.key_pem())
    lab.configure()
    lab.facts = dict(lab.machine.certificate_facts(str(lab.cert)), way="authority",
                     authority=authority.pem().decode("ascii"))
    done = lab.run("--token-file", str(lab.token_file()))
    assert done.returncode == 0, done.stdout + done.stderr
    args = lab.seen["args"].read_text().splitlines()
    assert args[4:6] == ["--ca", os.path.dirname(args[3]) + "/console.crt"]
    assert lab.seen["ca"].read_text().strip() == authority.pem().decode("ascii").strip()
    assert "the agent verifies the console by the organisation's own authority" in done.stdout
    other = Made(names=(), ca=True, cn="Another authority")   # an authority that did not sign it: refused
    lab.facts = dict(lab.facts, authority=other.pem().decode("ascii"))
    refused = lab.run("--token-file", str(lab.token_file()))
    assert refused.returncode == 2 and "the console is not the one this script was made for" in refused.stderr


def test_the_one_command_fetches_the_script_checks_its_digest_and_runs_it(lab):
    script = lab.machine.make("console.example", 8443, lab.facts, lab.bundle)
    command = lab.machine.command("console.example", 8443, lab.facts, script, "%s.%s" % (lab.tenant, lab.fetch))
    here = lab.tmp / "fetched.sh"
    given = lab.token_file()
    tried = command.replace("sudo python3 ", "'%s' " % (lab.root / "usr" / "bin" / "python3"), 1).replace(
        "'%s'" % lab.machine.TARGET, "'%s'" % here).replace(
        "sudo sh %s" % lab.machine.TARGET, "sh %s --token-file %s --root %s --no-systemd" % (here, given, lab.root))
    assert "--root" in tried and lab.machine.TARGET not in tried and "sudo" not in tried
    done = subprocess.run(["sh", "-c", tried], capture_output=True, text=True, timeout=120, cwd=str(lab.tmp),
                          env={"PATH": "/usr/bin:/bin", "LANG": "C"}, start_new_session=True, stdin=subprocess.DEVNULL)
    assert done.returncode == 0, done.stdout + done.stderr
    assert here.read_text() == script and mode(here) == 0o700
    assert_installed(lab, done.stdout)
    assert lab.lines("served ") == ["served /api/v1/script/%s.%s" % (lab.tenant, lab.fetch), "served /api/v1/bundle"]
    other = command.replace(hashlib.sha256(script.encode("ascii")).hexdigest(), "00" * 32)
    other = other.replace("sudo python3 ", "'%s' " % (lab.root / "usr" / "bin" / "python3"), 1).replace(
        "'%s'" % lab.machine.TARGET, "'%s'" % (lab.tmp / "other.sh")).split(" && ")[0]
    refused = subprocess.run(["sh", "-c", other], capture_output=True, text=True, timeout=120, cwd=str(lab.tmp),
                             env={"PATH": "/usr/bin:/bin", "LANG": "C"}, stdin=subprocess.DEVNULL)
    assert refused.returncode != 0 and "the script is not the one of this page" in refused.stderr
    assert not (lab.tmp / "other.sh").exists()


def test_the_token_typed_at_the_prompt_is_taken_and_the_echo_given_back(lab):
    code, said, echo = lab.on_terminal(lab.token.encode("ascii") + b"\n")
    assert code == 0, said
    assert lab.token not in said and echo   # not shown as typed, and the echo given back
    assert_installed(lab, said)


@pytest.mark.parametrize("typed, words", [
    (b"a token" + b"\n", "the token: the value the console showed"),
    (b"\x03", ""),
], ids=["a token not of its form", "an interrupt at the prompt"])
def test_a_typed_token_not_of_its_form_or_an_interrupt_installs_nothing_and_gives_the_echo_back(lab, typed, words):
    code, said, echo = lab.on_terminal(typed)
    assert code != 0 and words in said and echo
    assert not lab.seen["args"].exists() and lab.lines("connection ") == []
    assert not os.listdir(str(lab.root / "var" / "tmp"))


def token_file(self, value=None, file_mode=0o600):
    path = self.tmp / "token.txt"
    path.write_text((value or self.token) + "\n")
    os.chmod(str(path), file_mode)
    return path


Machine.token_file = token_file


def refused_and_nothing_installed(lab, done, words):
    assert done.returncode == 2 and words in done.stderr, done.stdout + done.stderr
    assert not lab.seen["args"].exists()
    assert not os.path.exists(str(lab.root / "var" / "tmp")) or not os.listdir(str(lab.root / "var" / "tmp"))


@pytest.mark.parametrize("how, words", [
    ("fingerprint", "the console is not the one this script was made for"),
    ("digest", "the endpoint's bundle is not the one this script was made for"),
    ("size", "past its size"),
    ("bad token", "the console refused the bundle"),
    ("not reached", "the console could not be reached"),
    ("member outside", "outside its folder"),
    ("no install-agent.sh", "the bundle holds no install-agent.sh"),
    ("open token file", "can be read by others (mode 644)"),
    ("python writable by others", "can be written by others than root"),
    ("not root", "run it as root"),
    ("no terminal", "no terminal to ask the token on"),
    ("token on the command line", "--token is not taken"),
    ("a root without the word", "give --no-systemd with it"),
])
def test_the_script_refuses_and_installs_nothing(lab, how, words):
    args, more, root = ["--token-file", str(lab.token_file())], {}, True
    if how == "fingerprint":
        more["fingerprint"] = "00" * 32
    elif how == "digest":
        more["digest"] = "11" * 32
    elif how == "size":
        more["size"] = 10
    elif how == "bad token":
        args = ["--token-file", str(lab.token_file(lab.tenant + ".not-the-token-of-this-machine-at-all"))]
    elif how == "not reached":
        lab.configure(refuse=True)
    elif how == "member outside":
        lab.serve_bundle(outside="another-folder/" + "a-file")
        lab.configure()
    elif how == "no install-agent.sh":
        lab.serve_bundle(install=False)
        lab.configure()
    elif how == "open token file":
        args = ["--token-file", str(lab.token_file(file_mode=0o644))]
    elif how == "python writable by others":
        os.chmod(str(lab.root / "usr" / "bin" / "python3"), 0o777)
    elif how == "not root":
        lab.uid.write_text("1000\n")
    elif how == "no terminal":
        args = []
    elif how == "token on the command line":
        args = ["--token", lab.token]
    else:
        args, root = args + ["--root", str(lab.root)], False
    refused_and_nothing_installed(lab, lab.run(*args, root=root, **more), words)
    if how == "fingerprint":
        assert lab.lines("served ") == ["served "]   # the console refused: the token was never sent
    if how in ("open token file", "python writable by others", "not root", "no terminal",
               "token on the command line", "a root without the word"):
        assert lab.lines("connection ") == []        # refused before the console was asked anything


def test_the_script_holds_the_words_of_a_token_file_not_root_s(lab):
    """Read here; the refusal itself, of a file given to another user, needs root: tests/test_notice_root.py
    (ADR-0028 decision 1)."""
    assert "is not root's" in lab.script().read_text()


# --- ADR-0030: the script made for many, and the loop that carries it ---

def many_script(lab):
    path = lab.tmp / lab.machine.MANY_NAME
    path.write_text(lab.machine.make("console.example", 8443, lab.facts, lab.bundle, many=True))
    return path


def run_many(lab, *args):
    return subprocess.run(["sh", str(many_script(lab))] + list(args) + ["--root", str(lab.root), "--no-systemd"],
                          capture_output=True, text=True, timeout=300, cwd=str(lab.tmp), stdin=subprocess.DEVNULL,
                          env={"PATH": "/usr/bin:/bin", "LANG": "C"}, start_new_session=True)


def waits(lab, how_many, body='{"word": "wait", "seconds": 2}'):
    """The console answers that many askings that the machine is to wait, before it gives."""
    config = dict(json.loads(lab.config.read_text()), waits=[how_many, body])
    lab.config.write_text(json.dumps(config))


def slept(lab):
    return [int(line.split(" ")[1]) for line in lab.lines("slept ")]


def test_every_text_made_for_many_is_read_by_sh(lab):
    """Nothing is run here: `sh -n` reads each, as the shell that runs it reads it."""
    machine = lab.machine
    script = many_script(lab).read_text()
    one = machine.make("console.example", 8443, lab.facts, lab.bundle)
    command = machine.command("console.example", 8443, lab.facts, one, "%s.%s" % (lab.tenant, lab.fetch))
    loop = machine.loop(script)
    inside = loop.split("'sudo -n sh -c '\\''")[1].split("'\\'''")[0]   # what the shell on the machine is given
    for text in (script, loop, command, inside, loop.replace("done 3<", "done; done 3<")):
        got = subprocess.run(["sh", "-n"], input=text, capture_output=True, text=True, timeout=60)
        assert (got.returncode == 0) is ("done; done" not in text), got.stderr   # and it does read: one is broken
    assert "mktemp -d /root/" in inside and "'" not in inside


def test_the_script_made_for_many_installs_over_one_connection_as_the_one_for_one_machine_does(lab):
    done = run_many(lab, "--token-file", str(lab.token_file()))
    assert done.returncode == 0, done.stdout + done.stderr
    assert_installed(lab, done.stdout)
    assert lab.lines("connection ") == ["connection console.example 8443"] and slept(lab) == []


def test_the_script_made_for_many_waits_the_seconds_named_and_its_own_says_each_and_asks_again(lab):
    waits(lab, 4)
    done = run_many(lab, "--token-file", str(lab.token_file()))
    assert done.returncode == 0, done.stdout + done.stderr
    assert_installed(lab, done.stdout)
    given = slept(lab)
    assert len(given) == 4 and all(2 <= n <= 2 + lab.machine.SPREAD for n in given)
    assert len(lab.lines("connection ")) == 5   # a new connection each time, checked as the first
    for n, seconds in enumerate(given, 1):
        assert "is to wait (asked %d of 10 times): it is asked again in %d seconds" % (n, seconds) in done.stderr


def test_a_console_that_only_answers_to_wait_is_asked_ten_times_and_then_refused_in_words(lab):
    waits(lab, 99)
    done = run_many(lab, "--token-file", str(lab.token_file()))
    refused_and_nothing_installed(lab, done, "the console answered each of the 10 times it was asked that this "
                                             "machine is to wait; nothing was installed: run this again later")
    given = slept(lab)
    assert len(lab.lines("connection ")) == lab.machine.ASKS == 10 and len(given) == 9
    assert len(set(given)) > 1   # its own choosing: machines started together do not ask together again
    assert "(asked 10 of 10 times)" in done.stderr and lab.token not in lab.log.read_text()


@pytest.mark.parametrize("body, least", [('{"word": "wait", "seconds": 30}', 30), ('{"seconds": 1e999}', 1),
                                         ('{"seconds": 99999999}', 300), ('{"seconds": -5}', 1), ("not json", 1),
                                         ("[]", 1)])
def test_the_seconds_an_answer_names_are_bounded_and_an_answer_that_names_none_is_one(lab, body, least):
    waits(lab, 1, body)
    done = run_many(lab, "--token-file", str(lab.token_file()))
    assert done.returncode == 0, done.stdout + done.stderr
    (seconds,) = slept(lab)
    assert least <= seconds <= least + lab.machine.SPREAD


def test_a_key_not_good_and_another_console_are_refused_at_the_first_asking(lab):
    done = run_many(lab, "--token-file", str(lab.token_file(lab.tenant + ".not-the-token-of-this-machine-at-all")))
    refused_and_nothing_installed(lab, done, "the console refused the bundle")
    assert slept(lab) == [] and len(lab.lines("connection ")) == 1
    lab.facts = dict(lab.facts, fingerprint="00" * 32)
    waits(lab, 1)
    done = run_many(lab, "--token-file", str(lab.token_file()))
    refused_and_nothing_installed(lab, done, "the console is not the one this script was made for")
    assert slept(lab) == [] and lab.lines("waited") == []   # nothing was asked of it


def stands(root, *what):
    """What the agent's install leaves under a root: its state, its service's unit."""
    from raqib2.server import machine
    for name, path in (("state", machine.STATE_FILE), ("unit", machine.UNIT_FILE)):
        place = root / path.lstrip("/")
        if name in what:
            place.parent.mkdir(parents=True, exist_ok=True)
            place.write_text("{}")
        elif place.exists():
            place.unlink()


def nothing_fetched(lab):
    from raqib2.server import store
    assert lab.lines("connection ") == [] and not lab.seen["args"].exists()
    assert not (lab.root / "var" / "tmp").exists()
    with store.open(lab.url) as s:
        assert [line for line in s.record(lab.tenant) if "fetched" in line["what"]] == []


def test_where_the_agent_is_there_already_the_script_made_for_many_says_so_ends_well_and_fetches_nothing(lab):
    """B-1: there is its state and its service, both."""
    stands(lab.root, "state", "unit")
    for args in (["--token-file", str(lab.token_file())], []):   # the key is not even asked for
        done = run_many(lab, *args)
        assert done.returncode == 0 and done.stderr == "", done.stderr
        assert "the agent is on this machine already" in done.stdout and "nothing was fetched" in done.stdout
        assert "whether it runs, and whether the console still takes it, is not said here" in done.stdout
    nothing_fetched(lab)
    lab.uid.write_text("1000\n")   # who may not know is refused, and is told nothing of it
    assert run_many(lab).returncode == 2
    lab.uid.write_text("0\n")   # and the script for one machine stays as it was: it asks the console
    done = lab.run("--token-file", str(lab.token_file()))
    assert len(lab.lines("connection ")) == 1 and "already" not in done.stdout


@pytest.mark.parametrize("what, says, runs", [
    ("state", "an agent's state is on this machine (%(state)s) and its service is not (%(unit)s is not there)",
     "sh uninstall.sh agent --purge"),
    ("unit", "the agent's service is on this machine (%(unit)s) and its state is not (%(state)s is not there)",
     "-m raqib2.cli agent enrol --home /var/lib/raqib2-agent --server https://console.example:8443 --token-file FILE")])
def test_where_one_stands_without_the_other_the_script_made_for_many_says_which_and_what_to_run_and_is_refused(
        lab, what, says, runs):
    """B-1: an agent removed and its state left, an install that did not end, one installed to be enrolled later."""
    stands(lab.root, what)
    places = {"state": str(lab.root) + lab.machine.STATE_FILE, "unit": str(lab.root) + lab.machine.UNIT_FILE}
    for args in (["--token-file", str(lab.token_file())], []):
        done = run_many(lab, *args)
        assert done.returncode == 2 and done.stdout == "", done.stdout
        assert "refused: " + says % places in done.stderr and runs in done.stderr
        assert "Nothing was fetched and nothing was changed" in done.stderr and "already" not in done.stderr
        if what == "state":   # C-3: where the endpoint's bundle is, by the name of this console's own
            assert ("the endpoint's bundle: %s.tar, in /opt/raqib2/bundles on the console's machine, where "
                    "install-server.sh puts it" % lab.bundle["name"]) in done.stderr
            assert "Its SHA-256 (sha256sum) is to be %s; where it is another, do not unpack it" % hashlib.sha256(
                (lab.bundles / (lab.bundle["name"] + ".tar")).read_bytes()).hexdigest() in done.stderr   # D-2
            assert done.stderr.index("--purge") < done.stderr.index("only where that page says a credential is held") < (
                done.stderr.index("no other machine was enrolled under that name since")) < (
                done.stderr.index("--later --server https://console.example:8443, with --ca FILE"))
    nothing_fetched(lab)


def judging(fx, tmp_path):
    """The script made for many, run under the root this tree's own install and uninstall work in: what it answers."""
    from raqib2.server import machine
    from test_windows_console import facts_of
    facts = dict(facts_of(tmp_path), names=["console.example"])
    made = {"name": machine.bundle_name(), "digest": "ab" * 32, "data": b"x"}
    script = tmp_path / machine.MANY_NAME
    script.write_text(machine.make("console.example", 8443, facts, made, many=True))

    def asked():
        got = subprocess.run(["sh", str(script), "--root", str(fx.root), "--no-systemd"], capture_output=True,
                             text=True, timeout=120, stdin=subprocess.DEVNULL, start_new_session=True,
                             env={"PATH": "/usr/bin:/bin", "LANG": "C"})
        return got.returncode, got.stdout + got.stderr
    return asked


def test_what_the_install_and_the_uninstall_of_this_tree_leave_is_what_the_script_made_for_many_judges(fx, tmp_path):
    """B-1, by packaging/linux's own scripts: installed to be enrolled later; enrolled; removed with its state left;
    purged. The venv is this file's stand-in, which enrols nobody: the state the agent writes is written here."""
    from raqib2.server import machine
    from test_windows_console import SELF
    asked = judging(fx, tmp_path)
    ca = tmp_path / "ca.pem"
    ca.write_text(SELF)
    later = fx.run("install-agent.sh", "--server", "https://console.example:8443", "--ca", str(ca), "--later")
    assert later.returncode == 0, later.stderr
    (command,) = re.findall(r"(/opt/raqib2/agent/bin/python -I -m raqib2\.cli agent enrol .*)", later.stdout)
    code, said = asked()
    assert code == 2 and "the agent's service is on this machine" in said
    assert said.rstrip().endswith(command) and command.endswith("--ca /etc/raqib2/agent-ca.pem")   # the install's own
    state = fx.root / machine.STATE_FILE.lstrip("/")
    state.write_text("{}")
    code, said = asked()
    assert code == 0 and "the agent is on this machine already" in said
    assert fx.run("uninstall.sh", "agent").returncode == 0
    assert state.exists() and not (fx.root / machine.UNIT_FILE.lstrip("/")).exists()
    code, said = asked()
    assert code == 2 and "an agent's state is on this machine" in said and "uninstall.sh agent --purge" in said
    assert fx.run("uninstall.sh", "agent", "--purge").returncode == 0
    code, said = asked()
    assert code == 2 and "no terminal to ask the token on" in said   # neither: it goes on, to ask for the key


def test_each_way_named_for_a_state_alone_ends_where_it_says_by_this_tree_s_own_scripts(fx, tmp_path):
    """C-3: the command that keeps the enrolment, as the script says it, with the certificate given again - the
    uninstall took it away; that it holds only while the credential is good, by the agent's own word; and the purge,
    which goes whatever the state says."""
    asked = judging(fx, tmp_path)
    ca, home = tmp_path / "ca.pem", fx.at("var", "lib", "raqib2-agent")
    ca.write_text("a made-up certificate\n")
    first = fx.run("install-agent.sh", "--server", "https://console.example:8443", "--ca", str(ca), "--later")
    assert first.returncode == 0, first.stderr
    state_of_an_enrolment(fx, "https://console.example:8443")
    assert fx.run("uninstall.sh", "agent").returncode == 0
    assert (home / "state.json").exists() and not fx.at("etc", "raqib2", "agent-ca.pem").exists()
    code, said = asked()
    (keeps,) = re.findall(r"sh install-agent\.sh (--later --server \S+), with --ca FILE", said)
    kept = fx.run("install-agent.sh", *keeps.split(" "), "--ca", str(ca))
    assert code == 2 and kept.returncode == 0, kept.stderr
    assert "the enrolment in %s is kept, its credential with it" % home in kept.stdout
    assert fx.at("etc", "raqib2", "agent-ca.pem").exists() and asked()[0] == 0   # the agent is there again
    assert fx.run("uninstall.sh", "agent").returncode == 0
    heard = json.loads((home / "state.json").read_text())   # its credential withdrawn, and the agent told so
    agent.write_private(str(home / "state.json"), json.dumps(dict(heard, enrolled=False)).encode("ascii"))
    with pytest.raises(agent.Fault, match="holds no enrolment to move"):   # what install-agent.sh runs for --server
        agent.Agent(str(home)).move("https://console.example:8443")
    (purges,) = re.findall(r"sh uninstall\.sh (agent --purge)", asked()[1])
    (home / "engine" / "a-record").write_text("a made-up line of the engine's record\n")
    gone = fx.run("uninstall.sh", *purges.split(" "))
    assert gone.returncode == 0 and "removed: the engine's record and its event file" in gone.stdout
    code, said = asked()
    assert not home.exists() and code == 2 and "no terminal to ask the token on" in said   # it goes on, for the key


LOOP_SSH = """#!/bin/sh
# a stand-in for ssh: what it was given on its command line, and the command run here, /root a folder of the test's
[ "$1" = -- ] || exit 9
printf '%%s\\n' "$@" >> '%(log)s'
case "$2" in gone.example) echo "ssh: gone.example: not reached" >&2; exit 255 ;; esac
command=$(printf '%%s' "$3" | sed -e 's#/root/#%(there)s/#' -e 's#--token-file "$d/token"#& %(more)s#')
case "$2" in cut.example) sh -c "$command"; echo "ssh: cut.example: the connection was closed" >&2; exit 255 ;; esac
exec sh -c "$command"
"""
LOOP_SUDO = """#!/bin/sh
[ "$1" = -n ] || exit 9
shift
exec "$@"
"""


def looped(tmp, script, machines, more=""):
    """The loop run whole as the page gives it, its files beside it, with stand-ins for ssh and sudo alone."""
    there, here, log = tmp / "there", tmp / "here", tmp / "ssh.log"
    for folder in (there, here, here / "bin"):
        folder.mkdir(exist_ok=True)
    Fx.write(here / "bin" / "ssh", LOOP_SSH % {"log": log, "there": there, "more": more})
    Fx.write(here / "bin" / "sudo", LOOP_SUDO)
    from raqib2.server import machine
    (here / machine.MANY_NAME).write_text(script)
    (here / "machines.txt").write_text(machines)
    done = subprocess.run(["sh", "-c", machine.loop(script)], capture_output=True, text=True, timeout=300,
                          cwd=str(here), env={"PATH": "%s:/usr/bin:/bin" % (here / "bin"), "LANG": "C"},
                          stdin=subprocess.DEVNULL, start_new_session=True)
    return done, log.read_text() if log.exists() else "", os.listdir(str(there))


TELLS = """#!/bin/sh
# a stand-in for the script: how its files stand, and what it was given
[ "$#" = 2 ] && [ "$1" = --token-file ] || exit 9
echo "modes $(stat -c %a "$2") $(stat -c %a "$(dirname "$2")") $(stat -c %a "$0")"
echo "key $(cat "$2")"
"""


def test_the_loop_puts_the_key_in_a_file_root_alone_reads_runs_the_script_and_removes_it_on_every_way_out(tmp_path):
    key = "a-made-up-tenant.a-made-up-key-of-the-tests"
    (tmp_path / "here").mkdir()
    (tmp_path / "here" / "raqib2-token").write_text(key + "\n")
    machines = "one.example\n\ngone.example\n-oProxyCommand=x\ntwo.example"   # the last with no end of line
    done, log, left = looped(tmp_path, TELLS, machines)
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines() == ["raqib2-add-many.sh: OK"] + [
        line for name in ("one.example", "gone.example", "-oProxyCommand=x", "two.example")
        for line in ["== " + name] + (["== gone.example: NOT added"] if name == "gone.example" else
                                      ["modes 600 700 600", "key " + key])]
    assert key not in log and log.count("sudo -n sh -c") == 4 and left == []
    done, log, left = looped(tmp_path, TELLS + "exit 2\n", "one.example\ntwo.example\n")   # the script refused
    assert done.stdout.count("NOT added") == 2 and left == []
    for saved in (key, "\n" + key + "\n\n"):   # as an editor may save it: with no end of its line, or others
        (tmp_path / "here" / "raqib2-token").write_text(saved)
        done, log, left = looped(tmp_path, TELLS, "one.example\n")
        assert done.stdout.splitlines()[2:] == ["modes 600 700 600", "key " + key] and left == []
    (tmp_path / "here" / "raqib2-token").write_text("")   # no key in the file: no script is run
    done, log, left = looped(tmp_path, TELLS, "one.example\n")
    assert "modes" not in done.stdout and "== one.example: NOT added" in done.stdout and left == []
    assert done.stdout.splitlines()[1:] == ["== one.example", "== one.example: NOT added"] and done.stderr == ""   # D-1


def test_the_loop_stops_before_the_first_machine_where_the_script_is_not_the_one_it_was_made_for(tmp_path):
    from raqib2.server import machine
    (tmp_path / machine.MANY_NAME).write_text(TELLS + "# another\n")
    (tmp_path / "machines.txt").write_text("one.example\n")
    done = subprocess.run(["sh", "-c", machine.loop(TELLS)], capture_output=True, text=True, timeout=60,
                          cwd=str(tmp_path), env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    assert done.returncode != 0 and "FAILED" in done.stdout and "==" not in done.stdout


def test_the_loop_carries_the_script_made_for_many_which_installs_with_the_key_on_no_command_line(lab):
    (lab.tmp / "here").mkdir()
    (lab.tmp / "here" / "raqib2-token").write_text(lab.token + "\n")
    done, log, left = looped(lab.tmp, many_script(lab).read_text(), "one.example\n",
                             more="--root %s --no-systemd" % lab.root)
    assert done.returncode == 0 and "NOT added" not in done.stdout, done.stdout + done.stderr
    assert done.stdout.splitlines()[-1] == "install-agent.sh: a stand-in of the test"   # C-2: the install's own lines last
    assert_installed(lab, done.stdout)
    assert lab.token not in log and left == []


def test_a_machine_whose_connection_was_cut_after_its_install_is_said_as_not_added(lab):
    """D-1: the loop's line is by how ssh itself ended, and the whole install had been run there by then."""
    (lab.tmp / "here").mkdir()
    (lab.tmp / "here" / "raqib2-token").write_text(lab.token + "\n")
    done, log, left = looped(lab.tmp, many_script(lab).read_text(), "cut.example\n",
                             more="--root %s --no-systemd" % lab.root)
    assert_installed(lab, done.stdout)
    assert done.stdout.splitlines()[-2:] == ["install-agent.sh: a stand-in of the test", "== cut.example: NOT added"]
    assert "the connection was closed" in done.stderr and left == []


def test_an_install_that_fails_after_it_enrolled_ends_as_failed_which_the_loop_says_as_not_added(fx, tmp_path):
    """D-1, by this tree's install-agent.sh: its unit cannot be written, and the agent had enrolled by then. Its number
    is the script's own, and the loop says NOT added of any but 0."""
    (fx.root / "etc").mkdir()
    (fx.root / "etc" / "systemd").write_text("a file where the units' folder is to be\n")
    token = tmp_path / "a-token.txt"
    token.write_text("a-made-up-token\n")
    failed = fx.run("install-agent.sh", "--server", "https://console.example", "--token-file", str(token))
    assert failed.returncode != 0 and not fx.at("etc", "systemd", "system").exists()
    assert len([line for line in fx.calls() if " agent enrol " in line]) == 1
    assert "raqib2 agent enrol: enrolled (a stand-in)" in failed.stdout


@pytest.mark.parametrize("what, well, says", [(("state", "unit"), True, "the agent is on this machine already"),
                                              (("state",), False, "an agent's state is on this machine"),
                                              (("unit",), False, "the agent's service is on this machine")])
def test_the_loop_says_not_added_where_half_of_the_agent_stands_and_not_where_the_whole_does(lab, what, well, says):
    """B-1, the loop's line; C-2: where the whole stands the machine is not added either, and what is printed of it is
    the script's own line alone, as the page says."""
    from raqib2.server import words
    stands(lab.root, *what)
    (lab.tmp / "here").mkdir()
    (lab.tmp / "here" / "raqib2-token").write_text(lab.token + "\n")
    done, log, left = looped(lab.tmp, many_script(lab).read_text(), "one.example\n",
                             more="--root %s --no-systemd" % lab.root)
    assert ("== one.example: NOT added" not in done.stdout) is well and says in done.stdout + done.stderr
    named, *rest = done.stdout.splitlines()[1:]   # after the script's digest
    assert named == "== one.example" and len(rest) == 1 and (rest[0].startswith("raqib2 add-machine: " + says) if well else
                                                             rest == ["== one.example: NOT added"])
    assert not well or says in words.MANY_LOOP_ENDS
    assert lab.token not in log and left == []
    nothing_fetched(lab)


def test_a_server_install_takes_the_suffix_and_the_provider_and_makes_the_server_s_key_once(fx):
    """ADR-0008: --suffix and --provider reach server init; A-5: the server's own key that seals second factors is
    made once, in the state, 0600, named to the console, and kept on a run again."""
    done = server(fx, "--suffix", "alpha", "--provider")
    assert done.returncode == 0, done.stderr
    assert "NAME@alpha" in done.stdout and "NAME@provider" in done.stdout and len(codes(done.stdout)) == 2
    key = fx.at("etc", "raqib2", "factor.key")
    held = key.read_bytes()
    assert mode(key) == 0o600 and len(held.strip()) == 44
    assert "keep it with the organisation's backups" in done.stdout
    again = server(fx, "--suffix", "other")
    assert again.returncode == 0, again.stderr
    assert key.read_bytes() == held and "kept as it is" in again.stdout
    assert "--suffix and --provider are taken only when the store is made" in again.stdout
    for bad in ("Alpha", "-a", "a-", "provider", "a_b", "a" * 33):
        refused = server(fx, "--suffix", bad)
        assert refused.returncode == 2 and "--suffix" in refused.stderr, bad


def test_a_server_install_takes_the_organisation_s_own_time_and_refuses_a_zone_of_no_form_before_writing(fx):
    """ADR-0018 decision 11 (D-21): --zone and --week-start reach server init when the store is made; a zone of no
    form, or a day not of the week, is refused before anything is written; a zone of the form the server does not know
    is refused by raqib2 itself, and no store is made."""
    for bad in (("--zone", "../zone"), ("--zone", "Asia Muscat"), ("--zone", "Asia/"), ("--week-start", "Sunday"),
                ("--week-start", "someday")):
        refused = server(fx, *bad)
        assert refused.returncode == 2 and bad[0] in refused.stderr, bad
        assert not fx.at("etc", "systemd", "system", "raqib2-server.service").exists()
    unknown = server(fx, "--zone", "Not/Known")
    assert unknown.returncode != 0 and "zone:" in unknown.stdout + unknown.stderr
    assert not fx.at("etc", "systemd", "system", "raqib2-server.service").exists()
    done = server(fx, "--zone", "Asia/Muscat", "--week-start", "sunday")
    assert done.returncode == 0, done.stderr
    assert "the organisation's own time: the zone Asia/Muscat, its week beginning on sunday" in done.stdout
    url = "sqlite:///" + str(fx.at("var", "lib", "raqib2", "raqib2.db"))
    with store.open(url) as s:
        assert s.tenant_time(s.tenant_named("Alpha organisation"))["week"] == 6
    again = server(fx, "--zone", "UTC")
    assert again.returncode == 0 and "--zone and --week-start are taken only when the store is made" in again.stdout


def test_the_server_s_key_lies_apart_from_the_state_an_older_one_is_moved_and_purge_removes_it(fx):
    """ADR-0008 B-1, C-6: /etc/raqib2/factor.key, 0600, in no copy of the state; an install that finds the key in the
    state (an older install's) copies it, the same bytes, and removes the state's copy last; a key in /etc/raqib2 is
    checked; a key in the state that is no regular file, or another key than the one in /etc, is refused and no key
    is made; uninstall leaves it with the state, and --purge removes it."""
    state = fx.at("var", "lib", "raqib2")
    state.mkdir(parents=True)
    os.chmod(str(state), 0o700)
    older = state / "factor.key"
    older.mkdir()   # no regular file: refused, and no new key made over the factors it sealed
    mark = fx.at("etc", "raqib2", "install-server")
    mark.parent.mkdir(parents=True)
    mark.write_text("# raqib2-install/1 server: written by install-server.sh, removed by uninstall.sh server.\n"
                    "wrote /var/lib/raqib2\n")
    os.chmod(str(mark), 0o644)
    key = fx.at("etc", "raqib2", "factor.key")
    refused = server(fx)
    assert refused.returncode == 2 and "is not a regular file: no new key is made" in refused.stderr
    assert not key.exists() and not fx.at("opt", "raqib2").exists()
    older.rmdir()
    older.write_bytes(b"an-older-install-s-key-of-44-characters-xx=\n")
    os.chmod(str(older), 0o600)
    done = server(fx)
    assert done.returncode == 0, done.stderr
    assert key.read_bytes() == b"an-older-install-s-key-of-44-characters-xx=\n" and not older.exists()
    assert mode(key) == 0o600 and "copied: the server's key that seals second factors" in done.stdout
    assert done.stdout.index("copied: the server's key") < done.stdout.index("removed: the state's copy")
    assert "--factor-key /etc/raqib2/factor.key" in fx.at("etc", "systemd", "system", "raqib2-server.service").read_text()
    older.write_bytes(key.read_bytes())   # the same key left in the state: said, and removed
    again = server(fx)
    assert again.returncode == 0 and "removed: the state's copy" in again.stdout and not older.exists()
    older.write_bytes(b"another-key-of-the-same-length-of-44-chars=\n")
    two = server(fx)
    assert two.returncode == 2 and "two keys" in two.stderr and older.exists()
    older.unlink()
    os.chmod(str(key), 0o644)
    opened = server(fx)
    assert opened.returncode == 2 and "can be read by others than the service's user" in opened.stderr
    os.chmod(str(key), 0o600)
    left = fx.run("uninstall.sh", "server")
    assert left.returncode == 0 and key.exists() and "left: the server's key that seals second factors" in left.stdout
    purged = fx.run("uninstall.sh", "server", "--purge")
    assert purged.returncode == 0, purged.stderr
    assert not key.exists() and "removed: the server's key that seals second factors" in purged.stdout


@pytest.mark.parametrize("libc, words", [("glibc 2.31", "the system's glibc is 2.31, older than 2.34"),
                                         ("glibc 2.9", "the system's glibc is 2.9, older than 2.34"),
                                         (" ", "the system's C library is not glibc"),
                                         ("musl 1.2", "the system's C library is not glibc")])
def test_install_server_refuses_in_words_a_glibc_older_than_2_34(fx, libc, words):
    """ADR-0008 B-7: the server's wheels ask glibc 2.34 or later; the install refuses another, and writes nothing."""
    fx.libc.write_text(libc + "\n")
    done = server(fx)
    assert done.returncode == 2 and words in done.stderr and "nothing was written" in done.stderr
    assert not fx.at("etc", "raqib2", "install-server").exists() and not fx.at("opt", "raqib2").exists()
    fx.libc.write_text("glibc 2.34\n")
    assert server(fx).returncode == 0


ENTRY = ("etc", "xdg", "autostart", "raqib2-status.desktop")
EXEC = "Exec=/opt/raqib2/agent/bin/python -I -m raqib2.cli status --keep"


def test_c3_the_agent_s_install_writes_the_start_at_sign_in_says_it_and_uninstall_takes_it_away(fx):
    """ADR-0015 C-3, read as the installers' tests read the unit: one desktop entry in the system's own autostart
    folder, root's and written by no other, that starts `raqib2 status --keep` as the person; said by the install;
    taken away by the uninstall and said, or said not there."""
    done = fx.run("install-agent.sh", "--server", "https://console.example", "--later")
    assert done.returncode == 0, done.stderr
    entry = fx.at(*ENTRY)
    lines = entry.read_text().splitlines()
    assert mode(entry) == 0o644 and mode(entry.parent) == 0o755 and lines[0].startswith("# raqib2-install/1 agent")
    assert lines[lines.index("[Desktop Entry]"):] == ["[Desktop Entry]", "Type=Application", "Name=Raqib 2 status",
                                                      "Comment=What the endpoint's service found on this machine for "
                                                      "you (raqib2 status --keep)", EXEC, "Terminal=false"]
    assert cli.parser().parse_args(EXEC.split(" -m raqib2.cli ")[1].split()).keep   # the app's own words
    assert "wrote /etc/xdg/autostart/raqib2-status.desktop" in fx.at("etc", "raqib2", "install-agent").read_text()
    said = [line for line in done.stdout.splitlines() if "the start at sign-in" in line]
    assert len(said) == 1 and str(entry) in said[0] and "(0644, root's)" in said[0]
    for words in ("a person can end it, and nothing brings it back before their next sign-in",
                  "there is no icon on Linux in this number (no one way serves the desktops)", "--no-autostart"):
        assert words in said[0], words
    again = fx.run("install-agent.sh", "--server", "https://console.example", "--later")   # a run again: the entry of ours rewritten, the same
    assert again.returncode == 0, again.stderr
    assert entry.read_text().splitlines() == lines
    gone = fx.run("uninstall.sh", "agent")
    assert gone.returncode == 0, gone.stderr
    assert not entry.exists() and entry.parent.is_dir()   # the system's folder stays
    assert ("removed: the start at sign-in, %s (its path judged for a link a moment before, and removed by its name alone): nothing starts `raqib2 status --keep` at the next sign-in; a status "
            "command a person runs now goes on until it is ended or its person signs out" % entry) in gone.stdout
    assert "raqib2-status.desktop" not in fx.at("etc", "raqib2", "install-agent").read_text()
    assert fx.run("install-agent.sh", "--server", "https://console.example", "--later").returncode == 0
    entry.unlink()   # taken away by another hand: the uninstall says it was not there
    gone = fx.run("uninstall.sh", "agent", "--purge")
    assert gone.returncode == 0 and "the start at sign-in, %s: not there (nothing to take away)" % entry in gone.stdout


def test_c3_no_autostart_leaves_it_out_and_takes_away_one_an_earlier_install_of_ours_wrote(fx):
    done = fx.run("install-agent.sh", "--server", "https://console.example", "--later", "--no-autostart")
    assert done.returncode == 0, done.stderr
    assert not fx.at(*ENTRY).exists() and not fx.at("etc", "xdg").exists()
    assert ("the start at sign-in: left out (--no-autostart): nothing starts `raqib2 status --keep` at sign-in; a "
            "person may run it: /opt/raqib2/agent/bin/python -I -m raqib2.cli status --keep") in done.stdout
    assert fx.run("install-agent.sh", "--server", "https://console.example", "--later").returncode == 0 and fx.at(*ENTRY).is_file()
    left = fx.run("install-agent.sh", "--server", "https://console.example", "--later", "--no-autostart")
    assert left.returncode == 0 and not fx.at(*ENTRY).exists()
    assert "the entry an earlier install of ours wrote, %s, is removed (--no-autostart)" % fx.at(*ENTRY) in left.stdout
    assert "raqib2-status.desktop" not in fx.at("etc", "raqib2", "install-agent").read_text()
    gone = fx.run("uninstall.sh", "agent")
    assert gone.returncode == 0 and "the start at sign-in: none was written by an install of ours" in gone.stdout


@pytest.mark.parametrize("how", ["not ours", "not named", "a link", "folder open"])
def test_d4_an_entry_not_ours_or_a_folder_others_may_write_leaves_the_entry_out_said_and_the_watch_installed(fx, how):
    """ADR-0015 D-4: what stands in the entry's way never stops the watch's install: the entry is left out, said in a
    line of its own, and nothing of what is there is touched. With --no-autostart nothing of it stops anything."""
    entry = fx.at(*ENTRY)
    if how == "not named":   # an entry with our mark that no install of ours named
        assert fx.run("install-agent.sh", "--server", "https://console.example", "--later").returncode == 0
        mark = fx.at("etc", "raqib2", "install-agent")
        mark.write_text(mark.read_text().replace("wrote /etc/xdg/autostart/raqib2-status.desktop\n", ""))
        text = entry.read_text()
    else:
        entry.parent.mkdir(parents=True)
        if how == "a link":
            os.symlink("/etc/hostname", str(entry))
        elif how == "not ours":
            entry.write_text("[Desktop Entry]\nType=Application\nExec=someone-else\n")
        else:
            os.chmod(str(entry.parent), 0o777)
        text = entry.read_text() if how == "not ours" else None
    done = fx.run("install-agent.sh", "--server", "https://console.example", "--later")
    assert done.returncode == 0, done.stderr
    (line,) = [l for l in done.stdout.splitlines() if "the start at sign-in" in l]
    assert line.startswith("raqib2 install-agent: the start at sign-in is LEFT OUT: ") and (
        "the watch is installed all the same" in line)
    assert {"not ours": "is there and is not ours", "a link": "is there and is not ours", "not named":
            "is there and is not ours", "folder open": "can be written by others than root"}[how] in line, line
    assert fx.at("etc", "systemd", "system", "raqib2-agent.service").is_file()   # the watch's install whole
    assert "raqib2-status.desktop" not in fx.at("etc", "raqib2", "install-agent").read_text()
    if how == "a link":
        assert os.path.islink(str(entry))
    elif text is not None:
        assert entry.read_text() == text
    elif how == "folder open":
        assert not entry.exists()
    left = fx.run("install-agent.sh", "--server", "https://console.example", "--later", "--no-autostart")
    assert left.returncode == 0, left.stderr   # with the flag nothing of the entry stops anything
    assert "left out (--no-autostart)" in left.stdout
    if how in ("not ours", "a link", "not named"):
        assert "is there and is not ours: it is left as it is (--no-autostart)" in left.stdout


def test_d4_uninstall_leaves_an_entry_that_is_not_ours_says_it_and_goes_on(fx):
    assert fx.run("install-agent.sh", "--server", "https://console.example", "--later").returncode == 0
    entry = fx.at(*ENTRY)
    entry.write_text("[Desktop Entry]\nExec=someone-else\n")
    done = fx.run("uninstall.sh", "agent", "--purge")
    assert done.returncode == 0, done.stderr
    assert ("the start at sign-in, %s, is NOT ours (not a file whose first line is our mark): it is left as it is"
            % entry) in done.stdout
    assert entry.read_text() == "[Desktop Entry]\nExec=someone-else\n" and not fx.at("opt", "raqib2").exists()


@pytest.mark.parametrize("how", ["folder open", "folder a link", "a folder above a link"])
def test_g1_an_entry_of_ours_in_a_folder_others_may_write_is_taken_away_or_kept_named_and_said(fx, tmp_path, how):
    """ADR-0016 A-11 (P4.6b G-1): an entry an earlier install of ours wrote, standing in an autostart folder that is not
    root's alone to write, is taken away by its name and its mark dropped - or, where the folder is a link, kept and
    still named, and said so; the uninstall's words agree with what is on the disk."""
    entry = fx.at(*ENTRY)
    mark = fx.at("etc", "raqib2", "install-agent")
    if how == "folder a link":   # the folder made a link to an open one, after an install of ours wrote the entry
        assert fx.run("install-agent.sh", "--server", "https://console.example", "--later").returncode == 0
        open_folder = tmp_path / "an-open-folder"
        open_folder.mkdir()
        os.chmod(str(open_folder), 0o777)
        os.rename(str(entry), str(open_folder / entry.name))
        os.rmdir(str(entry.parent))
        os.symlink(str(open_folder), str(entry.parent))
    elif how == "a folder above a link":   # ADR-0017 A-8 (G-6): a link at a folder above the entry's own
        assert fx.run("install-agent.sh", "--server", "https://console.example", "--later").returncode == 0
        elsewhere = tmp_path / "elsewhere-xdg"
        os.rename(str(entry.parent.parent), str(elsewhere))
        os.symlink(str(elsewhere), str(entry.parent.parent))
        os.chmod(str(elsewhere / "autostart"), 0o777)
    else:
        assert fx.run("install-agent.sh", "--server", "https://console.example", "--later").returncode == 0
        os.chmod(str(entry.parent), 0o777)
    assert entry.is_file() and "wrote /etc/xdg/autostart/raqib2-status.desktop" in mark.read_text()
    done = fx.run("install-agent.sh", "--server", "https://console.example", "--later")
    assert done.returncode == 0, done.stderr
    lines = [l for l in done.stdout.splitlines() if "the start at sign-in" in l]
    if how == "folder open":
        assert not entry.exists() and "raqib2-status.desktop" not in mark.read_text()
        assert ("the entry an earlier install of ours wrote, %s, is taken away: its folder can be written by others "
                "than root" % entry) in lines[0]
        assert "nothing starts `raqib2 status --keep` at sign-in" in lines[1]
        gone = fx.run("uninstall.sh", "agent")
        assert "the start at sign-in: none was written by an install of ours" in gone.stdout
    else:
        assert entry.is_file() and "wrote /etc/xdg/autostart/raqib2-status.desktop" in mark.read_text()
        assert "is NOT taken away: a part of its path is a link" in lines[0] and "stays named in" in lines[0]
        assert "still starts `raqib2 status --keep` at sign-in" in lines[1] and "nothing starts" not in lines[1]
        gone = fx.run("uninstall.sh", "agent")
        assert gone.returncode == 0, gone.stderr
        # ADR-0018 A-10 (G-5): the uninstall judges every part of the entry's path for a link, as the install does
        assert entry.is_file() and ("the start at sign-in, %s, is NOT removed: a part of its path is a link" % entry
                                    ) in gone.stdout
        assert "wrote /etc/xdg/autostart/raqib2-status.desktop" in mark.read_text()


def test_g1_the_uninstall_says_an_entry_of_our_mark_that_no_install_named(fx):
    """ADR-0016 A-11 (G-1): an entry with our mark left out of the mark by an earlier install is said as there."""
    assert fx.run("install-agent.sh", "--server", "https://console.example", "--later").returncode == 0
    mark = fx.at("etc", "raqib2", "install-agent")
    mark.write_text(mark.read_text().replace("wrote /etc/xdg/autostart/raqib2-status.desktop\n", ""))
    gone = fx.run("uninstall.sh", "agent")
    assert gone.returncode == 0, gone.stderr
    assert "holds our mark, but" in gone.stdout and "it still starts `raqib2 status --keep` at sign-in" in gone.stdout
    assert "none was written by an install of ours" not in gone.stdout and fx.at(*ENTRY).is_file()



# --- ADR-0017 A-1: the installer's road over a store of an older form, both ways ----------------------------------

@pytest.fixture(params=sfx.PARAMS, ids=sfx.IDS)
def given(request, fx):
    """The database of an install: the state's own SQLite file, or each database the tests are given - then a file
    root's alone names it, and the venv's stand-in hands it to raqib2's own cli (fx.real_db)."""
    if request.param == 0:
        yield {"url": "sqlite:///" + str(fx.at("var", "lib", "raqib2", "raqib2.db")), "more": []}
        return
    url = sfx.GIVEN[request.param - 1]
    sfx.refuse_held(url)
    fx.real_db.write_text("")
    made = []   # ADR-0023 (ruled B): on a database server the installation is made beforehand at the machine - here
    store.TESTS_MADE = sfx.database_maker(url, made)   # by the tests, its organisation's database made for it
    try:
        with store.make(url) as s:
            s.tenant_add(store.new_tenant_id(), "Alpha organisation", sfx.at(0), code=store.digest_of("made-up"))
        yield {"url": url, "more": ["--db-file", str(secret_file(fx, url=url))]}
    finally:
        store.TESTS_MADE = None
        sfx.drop(url)
        sfx.databases_dropped(url, made)


def test_an_install_over_a_store_of_an_older_form_reads_it_first_moves_it_and_puts_the_code_back_if_it_fails(
        fx, given):
    """ADR-0017 A-1 (A-0, G-1): the form read by the new code before anything is replaced; the move by its own
    command after the new code is in place and before the unit; where the move fails, the code before put back and
    nothing more written; a store the new number cannot take refused with nothing replaced."""
    first = server(fx, *given["more"])
    assert first.returncode == 0, first.stderr
    venv, unit = fx.at("opt", "raqib2", "server"), fx.at("etc", "systemd", "system", "raqib2-server.service")
    sfx.older(given["url"], 7)   # the store as the seventh form left it
    (venv / "code-before").write_text("the code before\n")
    again = server(fx, *given["more"])
    said = again.stdout + again.stderr
    assert again.returncode == 0, said
    for words in ("the store's form: read by this number's code before anything is replaced",
                  "its store is of the form 7, older: to be moved",   # ADR-0023: each customer's store
                  "The move cannot be undone: raqib2 of the number before will not open the store again",
                  "the form 7 to 8: the tables of cases, their items, notes and acts (ADR-0017)",
                  "the form 8 to 9: the indexes of the reports by time, and the tables of each organisation's own "
                  "time and the provider's (ADR-0018)",   # ADR-0017 B-3: the installer gives the move its flag
                  "the form 9 to 10: the table of the output's form, its kind of destination, its path and the "
                  "record's mark",   # ADR-0019 decision 11
                  "the form 10 to 11: the tables of the reading tokens and their hours' counts",   # ADR-0020
                  "the form 11 to 12: the tables of collections and their lines",   # ADR-0021
                  "the form 12 to 13: the tables of single sign-on",   # ADR-0022
                  "and every store it names are of this number's form: the console may start",
                  "raqib2 server init: the store is made already"):
        assert words in said, words
    assert said.index("read by this number's code") < said.index("installed from the bundle alone") < said.index(
        "the form 7 to 8") < said.index("the unit: ")
    assert sfx.form_of(given["url"]) == store.VERSION and not (venv / "code-before").exists()
    assert not fx.at("opt", "raqib2", ".server.old").exists() and not codes(again.stdout)
    unit_before = unit.read_text()
    _set_form(given["url"], 0)   # a form no step moves: the move fails at its first step
    (venv / "code-before").write_text("the code before\n")
    failed = server(fx, *given["more"])
    said = failed.stdout + failed.stderr
    assert failed.returncode == 1, said
    assert "FAILED: no step moves a schema of version 0 forward" in said
    assert "the store's move failed (its words are above): the code before is put back in" in said
    assert "the unit is left as it was" in said and "the unit: " not in said
    assert (venv / "code-before").read_text() == "the code before\n" and unit.read_text() == unit_before
    assert not fx.at("opt", "raqib2", ".server.old").exists()
    _set_form(given["url"], store.VERSION + 1)
    newer = server(fx, *given["more"])
    assert newer.returncode == 2 and "newer than this store knows" in newer.stderr
    assert "nothing was replaced - the code, the unit and the store are as they were" in newer.stderr
    assert (venv / "code-before").exists() and unit.read_text() == unit_before


INTERRUPTED = """
if [ "$5" = upgrade-store ] && [ "$8" = --cannot-be-undone ]; then
    p=$PPID top=""
    while [ "$p" -gt 1 ]; do
        case "$(tr '\\000' ' ' < /proc/$p/cmdline)" in "sh "*/install-server.sh" "*) top=$p ;; esac
        p=$(cut -d ' ' -f 4 /proc/$p/stat)
    done
    [ -n "$top" ] && kill -TERM "$top"
    exit 0
fi
"""


def test_an_interrupt_before_the_store_s_move_ended_well_puts_the_code_before_back_and_says_so(fx, given):
    """ADR-0018 A-10 (G-1): from the new code's placing until the move has ended well, any end of the installer - an
    interrupt among them - puts the code before back and says so; the store is left at the form the move left it."""
    first = server(fx, *given["more"])
    assert first.returncode == 0, first.stderr
    venv = fx.at("opt", "raqib2", "server")
    sfx.older(given["url"], 7)
    (venv / "code-before").write_text("the code before\n")
    stand_in = fx.tmp / "venv-python"   # the new venv's python: at the move, the installer is sent TERM
    text = stand_in.read_text()
    stand_in.write_text(text.replace("\n", "\n" + INTERRUPTED, 1))
    interrupted = server(fx, *given["more"])
    said = interrupted.stdout + interrupted.stderr
    assert interrupted.returncode == 130, said
    assert "the run ended before the store's move ended well: the code before is put back in %s" % venv in said
    assert (venv / "code-before").read_text() == "the code before\n"   # the code before, in its place
    assert not fx.at("opt", "raqib2", ".server.old").exists() and sfx.form_of(given["url"]) == 7
    stand_in.write_text(text)


def _set_form(url, version):
    """The store's form written by hand, as one who holds the database could (sfx.tamper)."""
    sfx.tamper(url, lambda st: st.update(st.SCHEMA).values(version=version))


LEFT = "left as it was"


def function_of(name):
    """A function of install-server.sh, whole, to be run by itself (under a root of a test no systemctl is
    called)."""
    with open(os.path.join(PACKAGING, "install-server.sh"), encoding="ascii") as handle:
        return re.search(r"^%s\(\) \{\n.*?^\}\n" % name, handle.read(), re.M | re.S).group(0)


@pytest.mark.parametrize("stopped,no_systemd,was,says", [
    ("1", "", "running", "raqib2-server.service is stopped now: it was running before, and this run stopped it "
                         "for the store's move; "),
    ("1", "", "starting", "raqib2-server.service is stopped now: it was starting before, and this run stopped "
                          "it for the store's move; "),
    ("", "", "not active", "raqib2-server.service was not active when this run came to the store's move (an "
                           "install before this one may have stopped it for a move), and this run did not "
                           "start it; "),
    ("", "", "stopping", "raqib2-server.service was stopping when this run came to the store's move (an "
                         "install before this one may have stopped it for a move), and this run did not start "
                         "it; "),
    ("", "1", "not active", None)], ids=["stopped by this run", "stopped by this run as it was starting",
                                         "not active before", "stopping before", "a root of a test"])
def test_an_install_that_ends_at_the_store_s_move_says_what_it_leaves_of_the_service_and_what_starts_it(
        tmp_path, stopped, no_systemd, was, says):
    """ADR-0028 decision 6: a service this run stopped is said to be stopped, to have been running before
    (B-3: or starting, as it was read), and the one command that starts it - never that the unit is left as it
    was; one that was not active, or was stopping, is said so, with the same command. Those words are kept for
    a root of a test, where systemd is not asked at all. The
    same function speaks at the move's failure and at an end before the move ended well (ended_back), which puts
    the code before back."""
    venv, old = tmp_path / "server", tmp_path / ".server.old"
    venv.mkdir(), old.mkdir()
    (old / "code-before").write_text("the code before\n")
    script = (function_of("unit_left") + function_of("ended_back") + function_of("ended_stopped") +
              "set -eu\nvenv='%s' old='%s' moving=1 stopped=%s no_systemd=%s restarted='' said_stopped=''\n"
              "unit_was='%s'\nended_back\nended_stopped\n" % (venv, old, stopped, no_systemd, was))
    got = subprocess.run(["sh", "-c", script], capture_output=True, text=True, timeout=30)
    assert got.returncode == 0 and len(got.stderr.splitlines()) == 1, got.stderr   # said once
    assert "before the store's move ended well: the code before is put back in %s" % venv in got.stderr
    assert (venv / "code-before").exists() and not old.exists()
    if says is None:
        assert got.stderr.endswith("; the unit is %s\n" % LEFT) and STARTS_IT not in got.stderr
    else:
        assert got.stderr.endswith("; " + says + STARTS_IT + "\n") and LEFT not in got.stderr


# ADR-0028 A-7, B-3: systemd's word of the unit's state and is-active's exit, as systemctl(1) gives them, and
# what the install does before the store's move: stops the service (the word it is said by), goes on, or
# refuses
UNIT_STATES = [("active", 0, "running"), ("reloading", 0, "running"), ("refreshing", 0, "running"),
               ("activating", 3, "starting"), ("inactive", 3, None), ("failed", 3, None), ("inactive", 4, None),
               ("maintenance", 3, "refused"), ("unknown", 4, "refused"), ("", 1, "refused")]
ASKED, STOPS = "systemctl is-active raqib2-server.service", "systemctl stop raqib2-server.service"
KEPT = "the store is not moved while the service may hold it, and nothing was replaced"


def before_the_move(form, answers, stop=0):
    """The script's own lines before a move, run with a system() that answers as systemd does - each word and
    exit of answers in its turn, the last again and again - and a sleep that passes at once: (its exit, what
    it said, what it asked of systemd and each second it waited, in order, with its refusal's line)."""
    with open(os.path.join(PACKAGING, "install-server.sh"), encoding="ascii") as handle:
        text = handle.read()
    begins = text.index('    stopped="" restarted="" said_stopped=""')
    act = text[begins:text.index('    if [ -e "$venv" ]; then\n', begins)]
    answer = "".join("%s) echo '%s'; return %d ;; " % (n if n < len(answers) else "*", word, code)
                     for n, (word, code) in enumerate(answers, 1))
    script = ("set -eu\nn=0\nme='raqib2 install-server'\nsay() { printf 'say %%s\\n' \"$*\"; }\n%s\n"
              "sleep() { echo \"sleep $1\" >&2; n=$((n + 1)); }\n"
              "system() { printf '%%s\\n' \"$*\" >&2; [ \"$2\" != stop ] || return %d; "
              "case $((n + 1)) in %s esac; }\n" % (
                  re.search(r"^refuse\(\) .*$", text, re.M).group(0), stop, answer))
    script += re.search(r"^UNIT_WAIT=[0-9]+\n", text, re.M).group(0)
    script += function_of("unit_stilled") + function_of("unit_left")
    script += "form=%s no_systemd='' state=kept\n%sunit_left\nprintf '%%s\\n' \"$state\" \"$left\"\n" % (
        form, act)
    got = subprocess.run(["sh", "-c", script], capture_output=True, text=True, timeout=60)
    return got.returncode, got.stdout.splitlines(), got.stderr.splitlines()


@pytest.mark.parametrize("word,code,does", UNIT_STATES, ids=["%s %d" % (one[0] or "no word", one[1])
                                                             for one in UNIT_STATES])
@pytest.mark.parametrize("form", ["3", "5", "0", "4"])
def test_a_unit_that_is_starting_is_stopped_for_the_store_s_move_as_one_that_runs(form, word, code, does):
    """ADR-0028 A-7: before a move (the forms 3 and 5) a unit that runs or is starting is stopped, said by the
    word that was read (B-3), so that nothing begins to serve the store while it moves; one that does neither
    is not, and before no move nothing is asked. B-3: a state that is not read - no word, or one the install
    does not know - refuses the move, with nothing stopped. The script's own lines, run with a system() that
    answers as systemd does: whether systemd does so is the field's (not measured)."""
    ended, said, asked = before_the_move(form, [(word, code)])
    if form not in ("3", "5"):
        assert ended == 0 and asked == [] and said[0] == "kept"
        assert said[1].startswith("raqib2-server.service was not active when this run came")
        return
    if does == "refused":
        assert ended == 2 and said == [] and asked == [ASKED, (
            "raqib2 install-server: refused: the state of raqib2-server.service could not be read (systemd's "
            "word for it was '%s'; its other words, if any, are above): %s" % (word, KEPT))]
        return
    assert ended == 0 and asked == [ASKED] + ([STOPS] if does else [])
    *said, state, left = said
    assert state == "kept"   # the script's own word of its folder, not written over
    assert said == (["say raqib2-server.service was %s and is stopped for the store's move: no console holds "
                     "the store while it moves" % does] if does else [])
    assert left.startswith("raqib2-server.service is stopped now: it was %s before, and this run stopped "
                           % does if does else "raqib2-server.service was not active when this run came")


@pytest.mark.parametrize("after,does", [("inactive", None), ("failed", None), ("activating", "starting"),
                                        ("active", "running"), ("", "refused")])
def test_a_unit_that_is_stopping_is_waited_for_before_the_store_s_move_and_stopped_where_it_starts_again(after,
                                                                                                         does):
    """ADR-0028 B-3 (P14.2's q-5): asked again each second until it has stopped; one that failed passes through
    this state before it starts again, and is stopped then; a state no longer read refuses."""
    ended, said, asked = before_the_move("3", [("deactivating", 3), ("deactivating", 3), (after, 3)])
    waited = [ASKED, "sleep 1", ASKED, "sleep 1", ASKED]
    first = ("say raqib2-server.service is stopping: its end is waited for before the store's move, at most "
             "120 seconds")
    assert said[0] == first and said.count(first) == 1 and asked[:5] == waited
    if does == "refused":
        assert ended == 2 and len(said) == 1 and len(asked) == 6 and "could not be read" in asked[5]
        return
    assert ended == 0 and asked[5:] == ([STOPS] if does else [])
    assert said[-1].startswith("raqib2-server.service is stopped now: it was %s before, " % does if does else
                               "raqib2-server.service was stopping when this run came to the store's move")


def test_a_wait_that_ends_with_the_unit_still_stopping_and_a_stop_that_fails_refuse_the_move():
    """ADR-0028 B-3: at the wait's stated bound the install refuses, having stopped nothing; and so where
    systemd does not stop a service that runs. Its refusal comes before anything is replaced: the script's own
    order."""
    ended, said, asked = before_the_move("5", [("deactivating", 3)])
    assert ended == 2 and len(said) == 1 and asked[:-1] == [ASKED, "sleep 1"] * 120 + [ASKED]
    assert asked[-1] == ("raqib2 install-server: refused: raqib2-server.service is still stopping after 120 "
                         "seconds: %s; run this again once systemd says it has stopped" % KEPT)
    ended, said, asked = before_the_move("3", [("activating", 3)], stop=1)
    assert ended == 2 and said == [] and asked[:2] == [ASKED, STOPS] and len(asked) == 3
    assert asked[2] == ("raqib2 install-server: refused: raqib2-server.service was starting and could not be "
                        "stopped (systemd's words are above); whether it runs now is not known: %s. Where it "
                        "does not run, %s" % (KEPT, STARTS_IT))   # C-7: and what starts it
    with open(os.path.join(PACKAGING, "install-server.sh"), encoding="ascii") as handle:
        text = handle.read()
    read = text.index('[ -z "$no_systemd" ]; then unit_stilled; fi')
    assert text.index('store_said "$new" --check || form=$?') < read < text.index('mv -- "$venv" "$old"')
    assert text.count("unit_stilled; fi") == 1 and read < text.index('mv -- "$new" "$venv"')


def test_the_install_says_a_unit_left_as_it_was_in_one_place_alone_and_the_move_s_failure_speaks_by_it():
    with open(os.path.join(PACKAGING, "install-server.sh"), encoding="ascii") as handle:
        code = "\n".join(line for line in handle.read().splitlines() if not line.lstrip().startswith("#"))
    assert code.count("the unit is " + LEFT) == 1 and "the unit is " + LEFT in function_of("unit_left")
    failed = code[code.index('if [ "$moved" != 0 ]; then'):]
    assert failed.index("unit_left\n") < failed.index('fail "the store\'s move failed') < failed.index("$left\"\n")


def test_an_end_with_the_service_stopped_for_the_move_and_not_started_again_says_so_in_words():
    """ADR-0019 A-10 (G-7): an end of the installer after the service was stopped for the store's move and before
    the move began, or after the move ended well and before the start, says in words that the service is stopped and
    how to start it. Under a root of a test no service is stopped (no systemctl is called), so the function the EXIT
    trap runs is run here by itself with each state, and its place in the script is read."""
    with open(os.path.join(PACKAGING, "install-server.sh"), encoding="ascii") as handle:
        text = handle.read()
    body = re.search(r"^ended_stopped\(\) \{\n.*?^\}\n", text, re.M | re.S).group(0)
    for stopped, restarted, said, speaks, was in (
            ("1", "", "", True, "running"), ("1", "", "", True, "starting"),   # ADR-0028 B-3: as it was read
            ("1", "1", "", False, "running"), ("", "", "", False, "running"), ("1", "", "1", False, "running")):
        script = body + ("venv=/opt/raqib2/server stopped=%s restarted=%s said_stopped=%s unit_was=%s\n"
                         "ended_stopped\n" % (stopped, restarted, said, was))
        got = subprocess.run(["sh", "-c", script], capture_output=True, text=True, timeout=30)
        assert got.returncode == 0 and ("raqib2-server.service stopped for the store's move and not started again: "
                                        "it is stopped now" in got.stderr) is speaks, (stopped, restarted, said)
        assert ("it was %s before this run" % was in got.stderr and
                got.stderr.endswith(STARTS_IT + "\n")) is speaks
    assert "ended_back; ended_stopped;" in text   # the EXIT trap runs it, after the code before is put back
    stop, moving, ended, restart = (text.index("then unit_stilled; fi"), text.index('then moving=1; fi'),
                                    text.index('if [ "$moved" = 0 ]; then moving=""; fi'),
                                    text.index("        restarted=1"))
    assert stop < moving < ended < restart   # both windows lie between the stop and the start again
    assert text.index("system systemctl restart raqib2-server.service") < restart


def test_an_install_over_a_store_held_before_the_split_splits_it_and_keeps_the_old_one(fx):
    """ADR-0023 decisions 4 and 9: an install over a store of the form held before (every organisation in one store)
    splits it as it moves a store - the new code in place, before the unit; the old store kept, renamed."""
    first = server(fx)
    assert first.returncode == 0, first.stderr
    state = fx.at("var", "lib", "raqib2")
    url = "sqlite:///" + str(state / "raqib2.db")
    shutil.rmtree(str(state / "stores"))   # what this test's first install made, in the test's own root
    (state / "raqib2.db").unlink()
    with sfx.single(url) as s:   # in its place, a store as P9.1b made it
        s.tenant_add(store.new_tenant_id(), "Alpha organisation", sfx.at(0), code=store.digest_of("made-up"))
        s.record_add(s.tenant_named("Alpha organisation"), "alpha-admin", "alpha act", sfx.at(1))
    done = server(fx)
    said = done.stdout + done.stderr
    assert done.returncode == 0, said
    assert "the store is held before the split (ADR-0023)" in said and "every one agrees" in said
    assert said.index("installed from the bundle alone") < said.index("every one agrees") < said.index("the unit: ")
    assert sfx.held_kind(url) == "directory" and sfx.held_kind(url + ".before-split") == "single"
    with store.open(url) as s:
        tenant = s.tenant_named("Alpha organisation")
        assert [r["what"] for r in s.record(tenant)] == ["alpha act"] and s.not_served() == {}
    assert "--keys /etc/raqib2/keys" in fx.at("etc", "systemd", "system", "raqib2-server.service").read_text()
    assert oct(fx.at("etc", "raqib2", "keys").stat().st_mode & 0o777) == "0o700"
