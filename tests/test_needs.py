"""ADR-0028 decisions 1 to 3 (P14.1): what a machine may not have, and what the tests do there. Every file of
tests that is collected on Windows is loaded where neither zones nor POSIX's own modules are; a test of a zone
by its name is skipped there with its reason, and is made where zones are held; and the console itself, on a
machine that holds no zones, shows UTC and says so (ADR-0025 decision 3) - made on every system."""

import os
import subprocess
import sys

import gate
import needs
import server_fixtures as fx
from raqib2.server import store, web, words
from test_investigation import console
from test_server_web import clock, escaped, fast_digests  # noqa: F401 - the console's clock, replaced

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSIX_ALONE = ("fcntl", "grp", "pwd", "resource", "termios")   # modules Windows' Python does not have
LOADS = """
import sys
import pytest
for name in %r:
    sys.modules[name] = None   # its import fails, as where it is not
sys.exit(pytest.main(["--collect-only", "-q", "-p", "no:cacheprovider"] + sys.argv[1:]))
""" % (POSIX_ALONE,)


def run(*args):
    env = dict(os.environ, PYTHONTZPATH="", PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")   # no zones
    for name in ("PYTEST_ADDOPTS", "PYTEST_PLUGINS", "RAQIB2_TEST_DATABASES"):   # SQLite alone: this run's databases
        env.pop(name, None)                                                      # are this run's
    return subprocess.run([sys.executable] + list(args), cwd=ROOT, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=600)


def test_every_file_of_tests_collected_on_windows_is_loaded_where_zones_and_posix_s_modules_are_not():
    """F-2: five files were not loaded there, and a file not loaded is every one of its tests not run. Files
    collected on Linux alone, or as root alone, are the gate's to say (tools/gate.py)."""
    left = ["--ignore=%s" % path for path in gate.LINUX_ALONE + gate.ROOT_ALONE]
    done = run("-c", LOADS, *left, "tests")
    assert done.returncode == 0, (done.stdout + done.stderr)[-3000:]
    for path in ("tests/test_shown_time.py", "tests/test_shown_time_p122.py", "tests/test_shown_time_p123.py",
                 "tests/test_stores_p122.py", "tests/test_stores_p123.py"):
        assert path + "::" in done.stdout, path


def test_a_test_of_a_named_zone_is_skipped_with_its_reason_where_no_zones_are_and_the_others_are_made():
    done = run("-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider", "tests/test_shown_time.py", "-k",
               "two_instants_an_hour_apart or a_typed_time_is_read")
    assert done.returncode == 0, (done.stdout + done.stderr)[-3000:]
    assert "1 passed, 2 skipped" in done.stdout
    assert "holds no data of time zones (ADR-0028 decision 2)" in done.stdout


def test_the_mark_is_the_machine_s_own_word_and_a_name_is_given_as_it_is_where_zones_are():
    assert needs.ZONES is bool(store._zones())   # what the console itself reads
    assert needs.known("Asia/Muscat") == ("Asia/Muscat" if needs.ZONES else "UTC")
    assert (needs.zone("Asia/Muscat") is not None) is needs.ZONES


def test_a_console_on_a_machine_that_holds_no_zones_shows_utc_and_says_so(
        tmp_path, clock, monkeypatch):  # noqa: F811
    """A zone set while the store lay on another machine: the page is in UTC and says that the zone is not known
    here, as every page does; the setting itself is refused in words that say why."""
    url = fx.sqlite_url(tmp_path)
    s, tenant, _application, c = console(url, clock)
    try:
        s.tenant_time_set(tenant, "UTC", 0, web.now(), ("alpha-admin", lambda before: "time set"))
        fx.tamper(url, lambda st: st.update(st.TENANT_TIME).values(zone="Asia/Muscat"))
        monkeypatch.setattr(store, "_ZONES", [frozenset()])   # a system with no data of zones
        for path in ("/record", "/fleet"):
            page = c.get(path)
            assert page.status_code == 200 and page.text.count(escaped(words.TIME_ZONE_UNREAD)) == 1, path
            assert "+00:00" in page.text and "+04:00" not in page.text and "Asia/Muscat" not in page.text, path
    finally:
        s.close()
