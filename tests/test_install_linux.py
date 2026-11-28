"""ADR-0005 decisions 4 to 7: the install scripts and the uninstall script, run whole against a folder of the
test's own (--root DIR) with the word that stops them before systemd (--no-systemd), and read for what they
wrote: the unit files, the modes, the environment file, the one-time code printed once, the refusals (a bad
checksum, an old Python, not root), the uninstall's leaving and purging.

The system's python3, the id that says who runs, and every command that would touch the system (systemctl,
useradd, userdel, chown) are stand-ins of the tests' own, first on PATH; the last four only write that they
were called, and every test reads that none was. The venv's python is a stand-in too: its pip writes what it was
asked; its `raqib2 server init` is raqib2's own, run on this tree, so the store is truly made in the folder."""

import os
import re
import shutil
import stat
import subprocess
import sys

import pytest

from raqib2 import agent, bundle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGING = os.path.join(ROOT, "packaging", "linux")
SYSTEM_PATH = "/usr/bin:/bin"
NEVER = ("systemctl", "useradd", "userdel", "chown")
WHEELS = (("agent", "raqib2-0.3.0-py3-none-any.whl"), ("agent", "raqib-0.17.0-py3-none-any.whl"),
          ("server", "starlette-1.10.0-py3-none-any.whl"))

PYTHON3 = """#!/bin/sh
printf 'python3 %%s\\n' "$*" >> '%(log)s'
if [ "$1" = -I ] && [ "$2" = -c ]; then cat '%(said)s'; exit 0; fi
if [ "$1" = -m ] && [ "$2" = venv ]; then
    mkdir -p "$3/bin" && cp '%(venv_python)s' "$3/bin/python" && chmod 755 "$3/bin/python"; exit $?
fi
exit 9
"""
VENV_PYTHON = """#!/bin/sh
printf 'venv-python %%s\\n' "$*" >> '%(log)s'
if [ "$3" = pip ]; then exit 0; fi
if [ "$3" = raqib2.cli ] && [ "$4" = --version ]; then echo "raqib2 0.3.0"; exit 0; fi
if [ "$3" = raqib2.cli ] && [ "$4" = server ]; then
    shift 3
    exec '%(real)s' -I -c 'import sys; sys.path.insert(0, sys.argv.pop(1)); from raqib2.cli import main; sys.exit(main(sys.argv[1:]))' '%(tree)s' "$@"
fi
if [ "$3" = raqib2.cli ] && [ "$4" = agent ] && [ "$5" = enrol ]; then echo "raqib2 agent enrol: enrolled (a stand-in)"; exit 0; fi
exit 9
"""
ID = """#!/bin/sh
printf 'id %%s\\n' "$*" >> '%(log)s'
cat '%(uid)s'
"""
CALLED = """#!/bin/sh
printf '%%s %%s\\n' "$(basename "$0")" "$*" >> '%(log)s'
exit 1
"""


class Fx:
    def __init__(self, tmp_path):
        self.tmp = tmp_path
        self.bin = tmp_path / "bin"
        self.bin.mkdir()
        self.log = tmp_path / "calls.log"
        self.log.write_text("")
        self.said = tmp_path / "python-says"
        self.said.write_text("3 12 x86_64\n")
        self.uid = tmp_path / "uid"
        self.uid.write_text("0\n")
        self.root = tmp_path / "root"
        self.root.mkdir()
        words = {"log": self.log, "said": self.said, "uid": self.uid, "venv_python": tmp_path / "venv-python",
                 "real": sys.executable, "tree": ROOT}
        self.write(tmp_path / "venv-python", VENV_PYTHON % words)
        self.write(self.bin / "python3", PYTHON3 % words)
        self.write(self.bin / "id", ID % words)
        for name in NEVER:
            self.write(self.bin / name, CALLED % words)
        self.bundle = tmp_path / "bundle" / "raqib2-0.3.0-linux"
        (self.bundle / "wheels").mkdir(parents=True)
        for name in bundle.SCRIPTS + (bundle.README,):
            shutil.copyfile(os.path.join(PACKAGING, name), str(self.bundle / name))
        for _role, name in WHEELS:
            (self.bundle / "wheels" / name).write_bytes(b"a made-up wheel: " + name.encode("ascii"))
        (self.bundle / "WHEELS").write_text("".join("%s %s\n" % pair for pair in WHEELS))
        (self.bundle / "TARGET").write_text("agent any\nserver any\n")
        self.sums()

    @staticmethod
    def write(path, text):
        path.write_text(text)
        os.chmod(str(path), 0o755)

    def sums(self):
        bundle.write_sums(str(self.bundle))

    def run(self, script, *args, root=True):
        argv = ["sh", str(self.bundle / script)] + list(args)
        if root:
            argv += ["--root", str(self.root), "--no-systemd"]
        env = {"PATH": str(self.bin) + os.pathsep + SYSTEM_PATH, "LANG": "C", "HOME": str(self.tmp)}
        return subprocess.run(argv, capture_output=True, text=True, env=env, timeout=300)

    def calls(self):
        return self.log.read_text().splitlines()

    def at(self, *parts):
        return self.root.joinpath(*parts)


@pytest.fixture
def fx(tmp_path):
    made = Fx(tmp_path)
    yield made
    called = [line for line in made.calls() if line.split(" ")[0] in NEVER]
    assert called == [], "a command that touches the system was called"


def mode(path):
    return stat.S_IMODE(os.lstat(str(path)).st_mode)


def server(fx, *more):
    return fx.run("install-server.sh", "--organisation", "Alpha organisation", *more)


def test_a_server_install_writes_its_unit_its_environment_file_and_its_state_and_prints_the_code_once(fx):
    done = server(fx)
    assert done.returncode == 0, done.stderr
    unit = fx.at("etc", "systemd", "system", "raqib2-server.service")
    lines = unit.read_text().splitlines()
    assert mode(unit) == 0o644 and lines[0].startswith("# raqib2-install/1 server")
    for line in ("User=raqib2", "Group=raqib2", "EnvironmentFile=/etc/raqib2/server.env",
                 "ExecStart=/opt/raqib2/server/bin/python -I -m raqib2.cli server run --listen 127.0.0.1:8443",
                 "NoNewPrivileges=yes", "ProtectSystem=strict", "ReadWritePaths=/var/lib/raqib2", "PrivateTmp=yes",
                 "ProtectHome=yes", "WantedBy=multi-user.target"):
        assert line in lines, line
    env = fx.at("etc", "raqib2", "server.env")
    assert mode(env) == 0o640 and "RAQIB2_DB=sqlite:////var/lib/raqib2/raqib2.db" in env.read_text().splitlines()
    state = fx.at("var", "lib", "raqib2")
    assert mode(state) == 0o700 and (state / "raqib2.db").is_file() and (state / ".raqib2-install").is_file()
    codes = [line for line in done.stdout.splitlines() if re.fullmatch(r"[A-Za-z0-9_-]{32}", line)]
    assert len(codes) == 1
    assert "stopped before systemd (--no-systemd)" in done.stdout
    assert "the console: http://127.0.0.1:8443/ on this machine alone" in done.stdout
    assert "the user raqib2: not made" in done.stdout
    calls = fx.calls()
    assert "python3 -m venv %s" % fx.at("opt", "raqib2", "server") in calls
    pip = [line for line in calls if line.startswith("venv-python -I -m pip install --no-index --no-deps ")]
    assert len(pip) == 1 and all(name in pip[0] for _role, name in WHEELS)
    assert not [line for line in calls if "sqlite:" in line]   # the database's URL stands on no command line
    again = server(fx)
    assert again.returncode == 0, again.stderr
    assert "the store is made already" in again.stdout
    assert not [line for line in again.stdout.splitlines() if re.fullmatch(r"[A-Za-z0-9_-]{32}", line)]


def test_a_server_with_a_certificate_serves_https_and_its_key_is_root_s_and_the_service_s(fx, tmp_path):
    cert, key = tmp_path / "cert.txt", tmp_path / "secret.txt"
    cert.write_text("a made-up certificate\n")
    key.write_text("a made-up private part\n")
    done = server(fx, "--listen", "192.0.2.10:443", "--cert", str(cert), "--key", str(key))
    assert done.returncode == 0, done.stderr
    lines = fx.at("etc", "systemd", "system", "raqib2-server.service").read_text().splitlines()
    assert ("ExecStart=/opt/raqib2/server/bin/python -I -m raqib2.cli server run --listen 192.0.2.10:443 --cert "
            "/etc/raqib2/server.crt --key /etc/raqib2/server.key") in lines
    assert "AmbientCapabilities=CAP_NET_BIND_SERVICE" in lines
    assert mode(fx.at("etc", "raqib2", "server.key")) == 0o640 and mode(fx.at("etc", "raqib2", "server.crt")) == 0o644
    assert "the console: https://192.0.2.10:443/" in done.stdout


def test_a_server_behind_the_organisation_s_proxy_says_its_origin_and_refuses_one_with_a_path(fx):
    done = server(fx, "--origin", "https://console.example")
    assert done.returncode == 0, done.stderr
    lines = fx.at("etc", "systemd", "system", "raqib2-server.service").read_text().splitlines()
    assert ("ExecStart=/opt/raqib2/server/bin/python -I -m raqib2.cli server run --listen 127.0.0.1:8443 --origin "
            "https://console.example") in lines
    assert "the console: https://console.example (the organisation's proxy" in done.stdout
    refused = server(fx, "--origin", "https://console.example/a/path")
    assert refused.returncode == 2 and "scheme and host alone" in refused.stderr
    wide = server(fx, "--listen", "192.0.2.10:8443")
    assert wide.returncode == 2 and "loopback address alone" in wide.stderr


def test_an_endpoint_install_enrols_by_its_token_file_and_writes_its_unit_and_its_home(fx, tmp_path):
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
    assert not [line for line in fx.calls() if "a-made-up-token" in line]   # on no command line
    pip = [line for line in fx.calls() if " pip install " in line]
    assert len(pip) == 1 and "raqib2-0.3.0" in pip[0] and "raqib-0.17.0" in pip[0] and "starlette" not in pip[0]
    unit = fx.at("etc", "systemd", "system", "raqib2-agent.service")
    lines = unit.read_text().splitlines()
    assert mode(unit) == 0o644 and lines[0].startswith("# raqib2-install/1 agent")
    for line in ("ExecStart=/opt/raqib2/agent/bin/python -I -m raqib2.cli agent service --home /var/lib/raqib2-agent",
                 "KillMode=mixed", "NoNewPrivileges=yes", "ProtectSystem=strict", "ReadWritePaths=/var/lib/raqib2-agent",
                 "PrivateTmp=yes", "ProtectHome=read-only", "CapabilityBoundingSet=CAP_SYS_PTRACE CAP_DAC_READ_SEARCH"):
        assert line in lines, line
    assert not [line for line in lines if line.startswith("User=")]   # as root: decision 2
    assert any(line.startswith("# Not ProtectHome=yes:") for line in lines)   # said where it is not hardened
    assert any("every user's processes" in line for line in lines)


def test_an_endpoint_installed_to_enrol_later_waits_unenrolled_and_its_status_says_so(fx):
    done = fx.run("install-agent.sh", "--server", "https://console.example", "--later")
    assert done.returncode == 0, done.stderr
    assert not [line for line in fx.calls() if " agent enrol " in line]
    assert "not enrolled: the service is installed to run the engine's watch and wait" in done.stdout
    code, lines = agent.Agent(str(fx.at("var", "lib", "raqib2-agent"))).status()
    assert code == 2 and "not enrolled" in lines[0]
    neither = fx.run("install-agent.sh", "--server", "https://console.example")
    assert neither.returncode == 2 and "--later" in neither.stderr


def bad_sum(fx):
    with open(str(fx.bundle / "wheels" / WHEELS[0][1]), "ab") as handle:
        handle.write(b"changed")


def unlisted(fx):
    (fx.bundle / "wheels" / "another-1.0-py3-none-any.whl").write_bytes(b"not in the sums")


def old_python(fx):
    fx.said.write_text("3 10 x86_64\n")


def not_root(fx):
    fx.uid.write_text("1000\n")


def other_python(fx):
    (fx.bundle / "TARGET").write_text("agent 3.99 x86_64\nserver 3.99 x86_64\n")
    fx.sums()


REFUSALS = [(bad_sum, "does not match its SHA256SUMS"), (unlisted, "is in the bundle and not in its SHA256SUMS"),
            (old_python, "is 3.10; 3.11 or later is needed"), (not_root, "run it as root"),
            (other_python, "are for Python 3.99 x86_64")]


@pytest.mark.parametrize("script", ["install-server.sh", "install-agent.sh"])
@pytest.mark.parametrize("change,words", REFUSALS, ids=[change.__name__ for change, _ in REFUSALS])
def test_an_install_refuses_and_writes_nothing(fx, script, change, words):
    change(fx)
    args = ["--organisation", "Alpha"] if script == "install-server.sh" else ["--server", "https://console.example",
                                                                             "--later"]
    done = fx.run(script, *args)
    assert done.returncode == 2 and words in done.stderr, done.stderr
    assert os.listdir(str(fx.root)) == []
    assert not [line for line in fx.calls() if line.startswith("venv-python") or " -m venv " in line]


@pytest.mark.parametrize("script,args", [("install-server.sh", ["--organisation", "Alpha"]),
                                         ("install-agent.sh", ["--server", "https://console.example", "--later"]),
                                         ("uninstall.sh", ["agent"])])
def test_a_root_other_than_slash_needs_the_word_that_stops_before_systemd(fx, script, args):
    done = fx.run(script, *args, "--root", str(fx.root), root=False)
    assert done.returncode == 2 and "give --no-systemd with it" in done.stderr, done.stderr


def test_uninstall_server_names_what_it_leaves_and_purge_removes_each_and_says_it(fx, tmp_path):
    assert server(fx).returncode == 0
    done = fx.run("uninstall.sh", "server")
    assert done.returncode == 0, done.stderr
    for gone in (("etc", "systemd", "system", "raqib2-server.service"), ("etc", "raqib2", "server.env"),
                 ("opt", "raqib2", "server")):
        assert not fx.at(*gone).exists(), gone
    assert fx.at("var", "lib", "raqib2", "raqib2.db").is_file()
    assert "left: the state, %s, and the database in it" % fx.at("var", "lib", "raqib2") in done.stdout
    assert "left: the user raqib2" in done.stdout
    purged = fx.run("uninstall.sh", "server", "--purge")
    assert purged.returncode == 0, purged.stderr
    assert not fx.at("var", "lib", "raqib2").exists()
    assert "removed: the state and the database in it" in purged.stdout
    assert "left: the user raqib2" in purged.stdout   # no install of ours made it here


def test_uninstall_server_says_a_database_of_its_own_server_is_never_removed(fx, tmp_path):
    elsewhere = "sqlite:///" + str(tmp_path / "elsewhere.db")
    assert server(fx, "--db", elsewhere).returncode == 0
    assert (tmp_path / "elsewhere.db").is_file()
    done = fx.run("uninstall.sh", "server", "--purge")
    assert done.returncode == 0, done.stderr
    assert "not removed: the database the environment file named" in done.stdout
    assert (tmp_path / "elsewhere.db").is_file()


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


def test_uninstall_touches_no_unit_that_is_not_ours(fx):
    unit = fx.at("etc", "systemd", "system", "raqib2-agent.service")
    unit.parent.mkdir(parents=True)
    unit.write_text("[Unit]\nDescription=someone else's\n")
    done = fx.run("uninstall.sh", "agent", "--purge")
    assert done.returncode == 2 and "is not ours" in done.stderr
    assert unit.read_text() == "[Unit]\nDescription=someone else's\n"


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
        assert word not in text, word
    done = subprocess.run(["sh", "-n", path], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_the_readme_is_ascii_and_says_the_two_commands_no_signature_and_what_is_not_measured():
    with open(os.path.join(PACKAGING, "README"), "rb") as handle:
        data = handle.read()
    assert data.isascii()
    text = data.decode("ascii")
    assert "sudo sh install-server.sh --organisation" in text
    assert "sudo sh install-agent.sh --server https://console.example --token-file" in text
    assert "NO SIGNATURE" in text and "What is not measured" in text


def test_uninstall_agent_of_an_endpoint_never_enrolled_names_no_credential(fx):
    assert fx.run("install-agent.sh", "--server", "https://console.example", "--later").returncode == 0
    done = fx.run("uninstall.sh", "agent")
    assert done.returncode == 0, done.stderr
    assert "its credential" not in done.stdout and "no credential is left: this endpoint was not enrolled" in done.stdout
    assert ("left: the agent's home, %s, the engine's home and what it wrote there: its record, its event file "
            "(engine); --purge removes it" % fx.at("var", "lib", "raqib2-agent")) in done.stdout


def test_an_install_on_a_real_systemd_restarts_its_unit_so_that_what_runs_is_what_it_installed():
    for name in ("install-server.sh", "install-agent.sh"):
        with open(os.path.join(PACKAGING, name), encoding="ascii") as handle:
            text = handle.read()
        role = name[len("install-"):-len(".sh")]
        assert "systemctl enable raqib2-%s.service\n" % role in text
        assert "systemctl restart raqib2-%s.service\n" % role in text and "--now" not in text


def test_an_endpoint_install_whole_with_the_real_python_its_venv_and_pip_from_a_bundle_built_here(tmp_path):
    """The bundle made by the build from wheels of the tests' own (no network); install-agent.sh run whole on it
    with this Python as the system's, its venv and its pip (--no-index); then the engine at its pin answers from
    the venv made, the status says the endpoint waits unenrolled, and uninstall --purge leaves nothing of ours."""
    from test_bundle import repack
    from raqib2 import engine
    given, out, root, bin_ = tmp_path / "wheels", tmp_path / "out", tmp_path / "root", tmp_path / "bin"
    for folder in (given, out, root, bin_):
        folder.mkdir()
    for _name, _version, _role, dist in bundle.needed(ROOT)[0]:
        repack(dist, str(given))
    folder = bundle.build(ROOT, str(out), [str(given)], None, say=lambda text: None)
    log = tmp_path / "calls.log"
    log.write_text("")
    for name in NEVER:
        Fx.write(bin_ / name, CALLED % {"log": log})
    os.symlink(sys.executable, str(bin_ / "python3"))
    env = {"PATH": str(bin_) + os.pathsep + SYSTEM_PATH, "LANG": "C", "HOME": str(tmp_path)}

    def run(script, *args):
        return subprocess.run(["sh", os.path.join(folder, script)] + list(args) + ["--root", str(root),
                              "--no-systemd"], capture_output=True, text=True, env=env, timeout=300)
    done = run("install-agent.sh", "--server", "https://console.example", "--later")
    assert done.returncode == 0, done.stderr
    python = str(root / "opt" / "raqib2" / "agent" / "bin" / "python")
    said = subprocess.run([python, "-I", "-m", "raqib", "--version"], capture_output=True, text=True, timeout=60)
    assert said.returncode == 0 and engine.VERSION in said.stdout + said.stderr
    home = str(root / "var" / "lib" / "raqib2-agent")
    status = subprocess.run([python, "-I", "-m", "raqib2.cli", "agent", "status", "--home", home],
                            capture_output=True, text=True, timeout=60)
    assert status.returncode == 2 and "not enrolled" in status.stdout
    purged = run("uninstall.sh", "agent", "--purge")
    assert purged.returncode == 0, purged.stderr
    left = sorted(os.path.relpath(os.path.join(base, n), str(root)) for base, dirs, names in os.walk(str(root))
                  for n in dirs + names)
    assert not [path for path in left if "raqib2" in path], left
    assert not [line for line in log.read_text().splitlines() if line.split(" ")[0] in NEVER]
