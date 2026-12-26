"""ADR-0024 E-3 (P13.2), at the machine: a destroy whose row's commit, or whose closing line's, was not answered is said
as not known, with how to see it, never as not written; and a later run that finds no customer of that suffix says that
its key's file is left in the key folder, naming no other customer's. On SQLite and on each database
RAQIB2_TEST_DATABASES names. A commit whose answer is lost is the driver's own commit made to fail, done or not."""

import os

import pytest

import server_fixtures as fx
from raqib2.server import removal, store, web, words
from test_accounts_p123 import commit_lost
from test_stores_p102 import tenant_of
from test_stores_p103 import keys, own_record, said  # noqa: F401
from test_stores_p103e import _destroy_setup, quiet
from test_stores_p124 import DONE, acting

SHOWN = "raqib2 server installation-record, at the machine, shows it"   # ADR-0024 F-4: these have no provider
NOT_SO = ("is not written destroyed", "could not be written", "it is not in the installation's record")


@pytest.fixture(params=fx.PARAMS, ids=fx.IDS)
def url(request, tmp_path):
    yield from fx.database(request.param, tmp_path)


def installation_said(url_):
    with store.open_acts(url_) as s:
        assert s.installation_record_check() == []
        return [r["what"] for r in s.installation_record(limit=store.BATCH_MOST)]


def state_of(url_, tenant):
    with store.open_acts(url_) as s:
        return s._directory.customer_row(tenant)["state"]


def line_lost(monkeypatch, done, part):
    """The commit of the installation's record's line that holds part fails at the commit itself, once."""
    real, raised = store.Stores.installation_record_add, []

    def lost(self, who, what, at):
        if part in what and not raised:
            raised.append(commit_lost(monkeypatch, self._directory, done))
        return real(self, who, what, at)
    monkeypatch.setattr(store.Stores, "installation_record_add", lost)
    return raised


@DONE
def test_a_destroy_whose_row_s_commit_is_not_answered_is_said_as_not_known_and_a_later_run_says_its_key_is_left(
        url, monkeypatch, keys, done):  # noqa: F811
    """E-3 (S-3): the closing line and the terminal; where it was taken the customer's suffix is gone, and the key's
    file left in the folder is said by the run given again - else that run ends the act and removes it."""
    a, _kept, where = _destroy_setup(url, keys)
    out, key = said(), a + web.KEY_SUFFIX
    with monkeypatch.context() as m:
        lost = acting(m, "destroyed", done)
        assert removal.destroy(url, "alpha-organisation", True, out, keys=keys, console_stopped=True) == removal.FAILED
        assert lost
    line = installation_said(url)[-1]
    for one in (line, " ".join(out.lines)):
        flat = " ".join(one.split())
        assert "it is not known whether its row was written destroyed" in flat, flat
        assert "raqib2 server stores" in flat and not any(n in flat for n in NOT_SO), flat
        assert "removed by this run: its store" in flat
    assert key in out.lines[-1] and os.path.exists(os.path.join(keys, key))
    assert state_of(url, a) == (store.DESTROYED if done else store.DETACHED)
    quiet(url, where)
    again = said()
    ended = removal.destroy(url, "alpha-organisation", True, again, keys=keys, console_stopped=True, store_gone=True)
    if done:
        assert ended == removal.REFUSED and "no customer of that suffix" in again.lines[0], again.lines
        assert key in again.lines[-1] and "is left in the key folder" in again.lines[-1], again.lines
        assert "to be deleted at the machine" in again.lines[-1] and os.path.exists(os.path.join(keys, key))
        assert installation_said(url)[-1] == line   # a run refused writes no line
        os.unlink(os.path.join(keys, key))   # as it says; and then nothing more is said of it
        third = said()
        assert removal.destroy(url, "alpha-organisation", True, third, keys=keys) == removal.REFUSED
        assert not any(key in line or "key folder" in line for line in third.lines), third.lines   # F-5: of the rest
        #                                                                 it speaks still (tests/test_stores_p133.py)
    else:
        assert ended == removal.DONE and not os.path.exists(os.path.join(keys, key)), again.lines


def test_a_key_left_of_another_destroyed_customer_is_not_named_to_a_run_of_another_suffix(url, monkeypatch,
                                                                                         keys):  # noqa: F811
    """E-3 beside rule 11: what a run says names the one customer it was asked of - a suffix never held, and a suffix of
    a customer still held, hear nothing of the key left."""
    a, _kept, where = _destroy_setup(url, keys)
    with monkeypatch.context() as m:
        acting(m, "destroyed", True)
        assert removal.destroy(url, "alpha-organisation", True, said(), keys=keys, console_stopped=True) == (
            removal.FAILED)
    quiet(url, where)
    with store.open(url) as s:
        s.tenant_add(store.new_tenant_id(), "Beta organisation", web.now())
    for suffix in ("alpha", "organisation", "never-held", "beta-organisation", a):
        out = said()
        assert removal.destroy(url, suffix, True, out, keys=keys, console_stopped=True) == removal.REFUSED
        assert not any(web.KEY_SUFFIX in line for line in out.lines), (suffix, out.lines)
    with store.open(url) as s:   # the suffix given again to another: the run is of that one, and names nothing else
        s.tenant_add(store.new_tenant_id(), "Alpha organisation", web.now(), suffix="alpha-organisation")
    out = said()
    assert removal.destroy(url, "alpha-organisation", True, out, keys=keys) == removal.REFUSED
    assert a not in " ".join(out.lines), out.lines


@DONE
def test_a_destroy_whose_closing_line_s_commit_is_not_answered_says_that_it_is_not_known(url, monkeypatch, keys,
                                                                                        done):  # noqa: F811
    """E-3 (Q-2): everything was removed, and the one line of it may stand or not: the terminal says so and where to
    look, with what was removed, never that the record does not hold it."""
    a, _kept, _where = _destroy_setup(url, keys)
    out = said()
    with monkeypatch.context() as m:
        lost = line_lost(m, done, " destroyed by ")
        assert removal.destroy(url, "alpha-organisation", True, out, keys=keys, console_stopped=True) == removal.FAILED
        assert lost
    last = out.lines[-1]
    assert "it is not known whether its closing line is in the installation's record" in last, last
    assert SHOWN in last and not any(n in last for n in NOT_SO), last
    assert "its row's name, suffix and store" in last and "its key's file" in last
    assert any(" destroyed by " in w for w in installation_said(url)) is done
    assert state_of(url, a) == store.DESTROYED and not os.path.exists(os.path.join(keys, a + web.KEY_SUFFIX))


@DONE
def test_the_closing_line_of_a_failed_destroy_and_of_a_detach_not_answered_is_said_as_not_known(url, monkeypatch, keys,
                                                                                               done):  # noqa: F811
    """E-3 (Q-2), the closing line every act at the machine shares (Lines.closing)."""
    out = said()
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
    with monkeypatch.context() as m:
        assert line_lost(m, done, "detach done") == []
        assert removal.detach(url, "alpha-organisation", out, keys=keys) == removal.FAILED
    out2 = said()
    with monkeypatch.context() as m:
        line_lost(m, done, "destroy failed")
        m.setattr(store.Stores, "destroyed", lambda self, *_a: False)
        assert removal.destroy(url, "alpha-organisation", True, out2, keys=keys, console_stopped=True) == removal.FAILED
    for lines, state in ((out.lines, "done"), (out2.lines, "failed")):
        (one,) = [line for line in lines if "it is not known whether its closing line '%s'" % state in line]
        assert SHOWN in one and "Changed: " in one, one
        assert not any(n in one for n in ("could not be written", "it is not in the installation's record")), one
    held = installation_said(url)
    assert any("detach done" in w for w in held) is done and any("destroy failed" in w for w in held) is done
    assert state_of(url, a) == store.DETACHED


@DONE
def test_a_line_of_the_customer_s_own_record_not_answered_is_said_as_not_known(url, monkeypatch, keys,
                                                                              done):  # noqa: F811
    """E-3 read of the customer's own record: its closing line's commit not answered - an attach, which owes it none."""
    with store.open(url) as s:
        a = tenant_of(s, "Alpha organisation")
    assert removal.detach(url, "alpha-organisation", said(), keys=keys) == removal.DONE
    real, raised, out = store.CustomerStore.record_add, [], said()

    def lost(self, tenant, who, what, at):
        if "attach done" in what and not raised:
            raised.append(commit_lost(monkeypatch, self, done))
        return real(self, tenant, who, what, at)
    with monkeypatch.context() as m:
        m.setattr(store.CustomerStore, "record_add", lost)
        assert removal.attach(url, "alpha-organisation", out, keys=keys) == removal.DONE
    (one,) = [line for line in out.lines if "own record" in line and "'done'" in line]
    assert raised and "it is not known whether the customer's own record holds its line 'done'" in one, one
    assert "could not be written" not in one and "in the installation's record alone" not in one, one
    with store.open_acts(url) as s:
        assert any("attach done" in w for w in own_record(s, a)) is done


def test_a_customer_is_named_alike_at_the_head_of_each_act_s_line():
    """What E-3's later run reads back: the head every line of an act holds, as it always did."""
    head = words.customer_said("alpha", "ab" * 16)
    assert words.record_customer_act("destroy begun", "alpha", "ab" * 16, "who").startswith(head + ": ")
    assert words.record_destroyed("who", "at", "alpha", "ab" * 16, "sqlite", "r", "v", "m").startswith(head + " ")


def test_a_key_folder_that_cannot_be_listed_is_said_and_never_read_as_none_left(url, monkeypatch, keys):  # noqa: F811
    """E-3 and rule 4: the look for a key left that failed is a line of its own."""
    with store.open(url) as s:
        tenant_of(s, "Alpha organisation")
    out = said()
    with monkeypatch.context() as m:
        m.setattr(removal, "_keys_left", lambda *_a: (_ for _ in ()).throw(PermissionError("a made-up fault")))
        assert removal.destroy(url, "never-held", True, out, keys=keys) == removal.REFUSED
    assert len(out.lines) == 2 and "is not known" in out.lines[1] and "PermissionError" in out.lines[1], out.lines
