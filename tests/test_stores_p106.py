"""ADR-0023 Amendment L (P10.6), L-1 K8-1: a judging folder left under a customer's own folder is the product's own and
holds a rule of that customer - destroy removes it with the store, says it as removed, and never names it as files the
product did not write; a file the product did not write beside it is still left and said so."""

import os

import pytest

import server_fixtures as fx
from raqib2.server import policy, removal, store, web
from test_stores_p102 import tenant_of
from test_stores_p103 import said
from test_stores_p105 import detached, text

MARKER = b"MY-TF"   # the customer's own text: the id of a rule it added


@pytest.fixture
def keys(tmp_path_factory):
    folder = tmp_path_factory.mktemp("keys")
    os.chmod(str(folder), 0o700)
    return str(folder)


def judging_left(s, tenant, monkeypatch):
    """A judging of the customer's policy, made by the console as it makes one (its act's folder under the customer's
    own folder), whose folder was not removed after (as at a console's death): the folder's path."""
    homes = []

    def run(self, doc, home):
        homes.append(home)
        rule = os.path.join(home, ".raqib", "rules.d", "MY-TF")
        os.makedirs(rule)
        with open(os.path.join(rule, "MY-TF.yaml"), "wb") as handle:
            handle.write(b"id: " + MARKER + b"\n")
        return doc, {"applied": [], "off": []}
    monkeypatch.setattr(policy.Judge, "run", run)
    monkeypatch.setattr(policy, "removed_folder", lambda home: "left")
    web.app(s).console.judged(policy.switched(policy.empty(), "NET-TOOL", "off"), tenant)
    monkeypatch.undo()
    assert os.path.isdir(homes[-1])
    return homes[-1]


def held_anywhere(folder):
    for root, _dirs, names in os.walk(folder):
        for name in names:
            with open(os.path.join(root, name), "rb") as handle:
                if MARKER in handle.read():
                    return True
    return False


@pytest.mark.parametrize("stranger", [False, True])
def test_destroy_removes_a_judging_folder_left_under_the_customer_s_folder_and_says_it_as_removed(
        tmp_path, keys, monkeypatch, stranger):
    """K8-1: the judging folder left is removed with the store and said as removed, and is never named as files the
    product did not write; a file the product did not write beside it is left, and the folder said as holding it."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        folder = os.path.dirname(store._url(fx.store_url(s, a)).database)
        home = judging_left(s, a, monkeypatch)
    assert os.path.dirname(home) == folder and held_anywhere(folder)
    if stranger:
        with open(os.path.join(folder, "note.txt"), "wb") as handle:
            handle.write(b"written by another")
    detached(url, keys)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.DONE, \
        text(got)
    said_ = text(got)
    name = os.path.basename(home)
    assert not os.path.exists(home) and "%s %s" % (removal.JUDGING_SAID, name) in said_
    assert removal.DELETED in said_
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DESTROYED
    if stranger:
        assert os.listdir(folder) == ["note.txt"] and not held_anywhere(folder)
        assert "it holds files the product did not write" in said_
    else:
        assert not os.path.exists(folder) and "its folder" in said_
        assert "did not write" not in said_


def test_under_store_gone_a_judging_folder_left_is_removed_as_the_customer_s_own_and_said(tmp_path, keys, monkeypatch):
    """K8-1 under --store-gone: its store's file is gone, a judging folder is left in its folder - removed and said as
    removed, the row written destroyed, no file of its rule left."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        path = store._url(fx.store_url(s, a)).database
        home = judging_left(s, a, monkeypatch)
    detached(url, keys)
    os.remove(path)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True,
                           store_gone=True) == removal.DONE, text(got)
    assert not os.path.exists(home) and not held_anywhere(os.path.dirname(path))
    assert "%s %s" % (removal.JUDGING_SAID, os.path.basename(home)) in text(got)
    assert "did not write" not in text(got)


def test_a_judging_folder_that_cannot_be_removed_fails_the_run_before_its_row_and_is_named(tmp_path, keys,
                                                                                         monkeypatch):
    """K8-1, as K-6 for a side file: no row is written destroyed while a file of the customer's rule is known to
    remain - the run fails before its row, names the folder, and says to run it again with --store-gone."""
    url = fx.sqlite_url(tmp_path)
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
        home = judging_left(s, a, monkeypatch)
    detached(url, keys)
    real = removal.shutil.rmtree

    def refused(path, *a_, **kw):
        if os.path.basename(path) == os.path.basename(home):
            raise OSError("refused")
        return real(path, *a_, **kw)
    monkeypatch.setattr(removal.shutil, "rmtree", refused)
    got = said()
    assert removal.destroy(url, "alpha-organisation", True, got, keys=keys, console_stopped=True) == removal.FAILED
    monkeypatch.undo()
    assert os.path.isdir(home) and os.path.basename(home) in got.lines[-1]
    assert "its row is not written destroyed" in got.lines[-1] and "run it again with --store-gone" in got.lines[-1]
    with store.open_acts(url) as s:
        assert s._directory.customer_row(a)["state"] == store.DETACHED
