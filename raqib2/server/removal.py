"""ADR-0023 decisions 7 and 8, Amendment B's B-5 (a) to (i), Amendment E's E-5 and E-7, Amendment F: removing a
customer, its export, and the key's command - each an administrator's command at the machine, on the product's own
stores and nothing else (D-1): no program is stopped, nothing is blocked.

- store-detach: the customer's sign-in, ingest and API get the one refusal (answered as a tenant no directory names);
  its row kept as detached, its store left as it is, where it is; the timer's passes skip it without a finding; a
  console that runs lets go of it at its next pass and writes so in the directory (F-5).
- store-attach: only of a detached customer whose store and key answer the directory's identifiers.
- store-export: the customer's store copied into a new SQLite file - read-only, never over a file - with its
  verifiers, credentials' and tokens' digests not carried (F-8), marked as an export for good, compared, with a
  manifest (B-5 f) written last beside it and said on the terminal.
- store-destroy: only of a detached customer the console let go of (or --console-stopped), with --cannot-be-undone;
  its store and its key deleted, its row kept as destroyed with the day alone. Deleted, not sanitised (B-5 a, b, c);
  the product issues no certificate.
- customer-key (E-5): --reseal-from FILE, or --clear --cannot-be-undone, for a customer with an open key finding.

F-1: an act opens the installation's directory and its one customer's store, no other. Each act is refused unless run
as the directory's owner, and (F-2) a key folder given is tied to the installation by a key the directory names. F-4:
each writes "begun" in both records before anything changes, then a closing line - done, or the step that failed and
what was and was not changed up to it - and says on the terminal no more than was done. What it says names the one
customer acted on (D-2). Every function returns an exit: 0 done; 1 failed after its begun lines were written (the
closing line, or the terminal where it cannot be written, says what was changed: perhaps the lines alone); 2 refused,
before its begun lines (nothing changed) - H-3 (S-5). H-1: a key folder judged by owner and mode alone only where the
directory names no key; --keys-untied the one way past, for customer-key --clear and store-destroy --key-lost. H-2:
destroy refused where no store is found, but for --store-gone; each thing said as removed only where this run removed
it."""

import base64
import hashlib
import json
import os
import re
import shutil
import stat

from cryptography.fernet import Fernet, InvalidToken

from raqib2 import __version__
from raqib2.server import apart, copy, store, web, words

DONE, FAILED, REFUSED = 0, 1, 2
MANIFEST_END = ".manifest.json"   # B-5 (f): the manifest beside the export's file
PART_END = ".part"                # F-7 (S-4): the manifest written whole here first, then given its name
DIGEST_SAID = "SHA-256 (the text of 2006 of NIST SP 800-86 names SHA-1 and MD5; SHA-256 is taken as the stronger)"
ACT_WHO = words.SERVER_COMMAND   # who the records' lines name; the person at the machine is in the line's words
DELETED = ("deleted, not sanitised: a file removed leaves its blocks on the device (none of NIST SP 800-88's three "
           "acts - clear, purge, destroy - is made by it), and every backup made before still holds it")
KEY_SAID = ("its key deleted is not a cryptographic erase of its store: the store's lines lay on the device unsealed, and "
            "the key sealed a few fields alone, which are unreadable only where no copy of the key is left - a backup of "
            "the key folder is such a copy")
KEY_LOST_SAID = ("its key was not found in the key folder and was not deleted (--key-lost): a copy of it, wherever it "
                 "lies, still opens its sealed fields in every backup")
WHOLE_SAID = ("on a partition, a volume or a device of the customer's own the machine's administrator can sanitise the "
              "whole of it and touch no other customer; the sanitising, its verification and its certificate are the "
              "administrator's, under the organisation's own programme: the product issues no certificate of "
              "sanitisation")
PASS_SAID = ("a console that runs lets go of its store at its timer's next pass - which begins %d seconds after the last "
             "one ended; before the customers' passes it runs the operators' entered sessions' lapses, each by the "
             "timer's deadline of %d seconds, and that time is not counted here; a pass of N customers whose stores do "
             "not answer may take N/4 times %d seconds - and writes in the directory that it let go (raqib2 server "
             "stores --check shows it), at a pass where no call on that customer's store is running in it; until then "
             "it serves it by the engine it holds; " + store.UNCLOSED_SAID)
UNTIED = "the key folder could not be tied to the installation: the directory names no key"
NOT_TIED = ("the key folder could not be tied to this installation: the directory keeps a key's identifier for this "
            "customer, its key file is not in the folder, and no other customer's key file ties the folder")
KEYS_UNTIED_SAID = ("--keys-untied: the administrator's word that this customer's one key is truly lost and that the "
                    "folder given is the installation's key folder - the folder could not be tied to this installation "
                    "by any key")
NO_STORE = ("no store of it is found where the directory says (%s): nothing was removed. A volume not mounted is one "
            "cause: mount it and run again. Where its store is truly gone, --store-gone is your word, written in the "
            "line")
ABSENT_SAID = "; the database server answers that its database is not there"   # I-5 (3)
UNREACHED = ("its database, %s, cannot be used (%s): nothing can be known of its store, and nothing was removed - "
             "--store-gone or not. Where it was dropped at the machine and its server's answer cannot be read here (a "
             "database on another server than the directory's), make an empty database of that name at the machine, "
             "then run again with --store-gone")
NO_LONGER = "its row is no longer detached (it is now %s)"   # I-4: another act at the machine, between
STORE_GONE_SAID = ("--store-gone: the administrator's word that its store is truly gone - no store was found where the "
                   "directory says, and none was removed by this run")
NOT_CARRIED = {"verifiers": "accounts' password verifiers and spare codes' digests, set empty",
               "credentials": "endpoints' credential digests and their enrolment tokens' digests, set empty",
               "read_tokens": "reading tokens, ended and their digests set empty (as a copy ends them)",
               "tokens": "enrolment tokens, not carried", "sessions": "sessions, not carried"}


class Refusal(Exception):
    """An act refused before anything was changed (its words)."""


def who_at_machine():
    """B-5 (d), (g): who ran the act at the machine - the user it runs as, and the one signed in where it differs."""
    uid = os.geteuid() if hasattr(os, "geteuid") else None
    try:
        import pwd
        name = pwd.getpwuid(uid).pw_name
    except (ImportError, KeyError, TypeError):
        name = "the user of number %s" % uid
    try:
        login = os.getlogin()
    except OSError:
        login = None
    said = "%s at the machine%s" % (name, " (signed in as %s)" % login if login and login != name else "")
    return said[:store.NAME]


def owner_problem(url, keys):
    """E-7: an act refused unless run as the directory's owner - on SQLite the owner of the directory's file; on a
    database server the owner of the installation's key folder (--keys: the service's user's own, 0700), tied to the
    installation by tie(). The problem in words, or None."""
    try:
        parsed = store._url(url)
    except store.StoreError as exc:
        return str(exc)
    sqlite = parsed.get_backend_name() == "sqlite"
    if sqlite and parsed.database not in (None, "", ":memory:") and os.name != "nt":
        try:
            owner = os.stat(parsed.database).st_uid
        except OSError:
            owner = None
        if owner is not None and owner != os.geteuid():
            return ("the directory's file is not the user's who runs the command: run it as the directory's owner (as "
                    "install-server.sh runs its commands)")
    if not sqlite and keys is None:
        return ("on a database server the act is run as the directory's owner, the service's user, who owns the "
                "installation's key folder: give --keys DIR")
    if keys is not None:
        folder = _stores_folder(url)
        problem = web.keys_problem(keys, state=os.path.dirname(folder) if folder else None, stores=folder)
        if problem is not None:
            return "--keys: %s" % problem
    return None


def _stores_folder(url):
    parsed = store._url(url)
    if parsed.get_backend_name() == "sqlite" and parsed.database not in (None, "", ":memory:"):
        return store.stores_folder(parsed.database)
    return None


def _key_file(keys, tenant, key_id):
    """F-2, F-3: whether the folder holds the customer's key file of that identifier (read after the owner check)."""
    path = os.path.join(keys, tenant + web.KEY_SUFFIX)
    if not os.path.lexists(path):
        return False
    try:
        return web.key_id_of(web.factor_key_read(path)) == key_id
    except ValueError:
        return False


def tie(s, tenant, keys, lost=False, untied=False):
    """F-2, H-1: a key folder given tied to the installation - it holds the key file whose identifier the directory keeps
    for the customer acted on (lost: that key is not looked for); where the directory keeps none for it (or lost), a key
    file it names for another customer. None where tied; UNTIED where the directory names no key for any customer (the
    act goes on by owner and mode alone, and its line says so). H-1: where the directory names a key for this customer
    alone and its file is not there, refused unless untied (--keys-untied, the administrator's word: KEYS_UNTIED_SAID is
    returned, written in both begun lines); --keys-untied where the folder is tied or names no key is refused, as a
    word given that is not true. Refusal otherwise."""
    kept = s.customer_key(tenant)
    if kept is not None and not lost:
        if _key_file(keys, tenant, kept):
            return _not_untied(None, untied)
        raise Refusal("the key folder given holds no key file whose identifier the directory keeps for this customer: "
                      "it is not the installation's key folder (or the key is lost)")
    others = [(t, k) for t, k in s.key_ids() if t != tenant]
    for other, key_id in others:
        if _key_file(keys, other, key_id):
            return _not_untied(None, untied)
    if others:
        raise Refusal("the key folder given holds none of the key files the directory names: it is not the "
                      "installation's key folder")
    if kept is None:
        return _not_untied(UNTIED, untied)
    if untied:   # H-1: the installation's one key truly lost - the administrator's word
        return KEYS_UNTIED_SAID
    raise Refusal("%s: nothing was made or changed. Where its one key is truly lost, --keys-untied is your word (asked "
                  "by customer-key --clear and store-destroy --key-lost alone)" % NOT_TIED)


def _not_untied(tied, untied):
    if untied:
        raise Refusal("--keys-untied is given, but the key folder %s: the word is given only where the folder cannot be "
                      "tied and the customer's one key is lost" % (
                          "is tied to the installation by a key the directory names" if tied is None else
                          "is judged by owner and mode alone (the directory names no key)"))
    return tied


def _opened(url, keys, me, say):
    """F-1: the installation's directory alone, opened to be written, or None (said)."""
    problem = owner_problem(url, keys)
    if problem is not None:
        say("%s: REFUSED: %s; nothing was changed" % (me, problem))
        return None
    try:
        return store.open_acts(url)
    except store.StoreError as exc:
        say("%s: REFUSED: %s; nothing was changed" % (me, exc))
        return None


STATE_SAID = {store.BEING_MADE: "its making did not end: raqib2 server customer-add run again finishes it or removes it",
              store.SERVING: "it is served, not detached: raqib2 server store-detach detaches it first",
              store.NOT_SERVED: "it is not served, and not detached: raqib2 server store-detach detaches it first"}


def _row(s, suffix, states):
    """The customer of that suffix, in one of states, or Refusal (in words that name no other customer)."""
    row = s.act_row(suffix.strip().lower() if isinstance(suffix, str) else suffix)
    if row is None:
        raise Refusal("no customer of that suffix (a destroyed customer keeps no suffix)")
    if row["state"] not in states:
        said = STATE_SAID.get(row["state"]) or (
            "it is detached (since %s): raqib2 server store-attach serves it again, store-export hands it over, "
            "store-destroy deletes it" % store.detached_at(row["why"]))
        raise Refusal("the customer %s: %s" % (row["suffix"], said))
    return row


ROW_NOT_KNOWN = ("it is not known whether its row was %s: raqib2 server stores says whether the customer is detached "
                 "now, and since when")   # ADR-0024 D-3: where the commit of the row's write was not answered
# ADR-0024 E-3: what a commit not answered leaves not known, and a key's file found left by a later run
DESTROY_NOT_KNOWN = ("it is not known whether its row was written destroyed: raqib2 server stores says whether a "
                     "customer of that suffix is held still, detached; where it names none, its row was written")
LINE_NOT_KNOWN = "it is not known whether its closing line%s is in the installation's record (%s): %s shows it"
RECORD_ON_THE_CONSOLE = "the provider's record on the console"   # ADR-0024 F-4: what is there in this installation
RECORD_AT_THE_MACHINE = "raqib2 server installation-record, at the machine,"
OWN_LINE_NOT_KNOWN = ("it is not known whether the customer's own record holds its line '%s' (%s): its page of the "
                      "record shows it")
KEY_LEFT = ("its key's file, %s, is left in the key folder, though the customer that had this suffix is destroyed: it "
            "is to be deleted at the machine")
KEY_MAY_BE_LEFT = "its key's file, %s, in the key folder, where its name shows it: to be deleted at the machine"   # F-5
COUNTS_LEFT = ("its sign-in counts, under the suffix it had: kept as digests, which nothing lists; each ends by "
               "itself, swept at a sign-in once its window has passed, and until then a customer given that suffix "
               "has them")
DATABASE_LEFT = ("its database, %s, to be dropped at the machine (or its cluster where it was a cluster of its own): "
                 "the database server's own list of its databases shows it")
LEFT_BY_A_DESTROY = "of the customer that had this suffix and is destroyed, may be left: %s"
KEYS_UNLISTED = "the key folder could not be listed (%s): whether a key's file of that suffix is left is not known"


def _line_not_known(s, state, exc):
    """ADR-0024 E-3, F-4: a closing line's commit not answered: not known, and where that line is seen in this very
    installation - the provider's page where it has a provider, the command at the machine where it has none, both where
    that cannot be read now."""
    try:
        where = RECORD_AT_THE_MACHINE if s.provider() is None else RECORD_ON_THE_CONSOLE
    except store.StoreError:
        where = "%s (or, where the installation has a provider, %s)" % (RECORD_AT_THE_MACHINE, RECORD_ON_THE_CONSOLE)
    return LINE_NOT_KNOWN % (state, exc, where)


class Lines:
    """F-4: an act's lines - "begun" in both records before anything changes, then a closing line in both (after a
    destroy, in the installation's alone). H-3 (S-5): begun once its begun lines are asked for - an act that fails
    before them ends 2, after them 1. S-6: a closing line that cannot be written is said on the terminal, with what
    was changed. ADR-0023 Q-2: look, a destroy's own look at what lies at its store's path, before the customer's
    record is opened by it: StoreError where it is no real file - its line is then in the installation's alone."""

    def __init__(self, s, row, act, who, me, say, owe=False, look=None):
        self.s, self.row, self.act, self.who, self.me, self.say, self.owe = s, row, act, who, me, say, owe
        self.look = look or (lambda: None)
        self.own_written = []
        self.begun = False

    def own(self, state, detail=""):
        if state == "begun":
            self.begun = True
        what, at = words.record_act(self.act, state, self.who, detail), web.now()
        why, unsure = None, False
        try:
            self.look()
            held = self.s.act_store(self.row)
        except store.StoreError as exc:
            held, why = None, str(exc)
        if held is not None:
            try:
                held.record_add(self.row["tenant"], ACT_WHO, what, at)
                self.own_written.append(state)
                return True
            except store.StoreError as exc:
                why, unsure = str(exc), exc.unsure
            finally:
                held.close()
        if self.owe:   # its record owed the line, written when its store can be (the timer's pass, or an attach)
            self.s.owe(self.row["tenant"], ACT_WHO, what, at)
            self.say("%s: the customer's own record could not be written (%s): its line '%s' is owed, kept in the "
                     "directory until it can be" % (self.me, why, state))
        elif unsure:   # ADR-0024 E-3: a commit not answered is never said as a line not written
            self.say("%s: %s" % (self.me, OWN_LINE_NOT_KNOWN % (state, why)))
        else:
            self.say("%s: the customer's own record could not be written (%s): its line '%s' is in the installation's "
                     "record alone" % (self.me, why, state))
        return False

    def installation(self, state, detail=""):
        if state == "begun":
            self.begun = True
        said = "%s %s%s" % (self.act, state, ": " + detail if detail else "")
        self.s.installation_record_add(ACT_WHO, words.record_server_command(words.record_customer_act(
            said, self.row["suffix"], self.row["tenant"], self.who)), web.now())

    def both(self, state, detail="", installation_first=False):
        if installation_first:   # S-6: the export's - the installation's closing line before the customer's
            self.installation(state, detail)
            self.own(state, detail)
            return
        self.own(state, detail)
        self.installation(state, detail)

    def closing(self, state, detail, changed, alone=False, installation_first=False):
        """S-6: the closing line, in both records (alone: the installation's); where it cannot be written, the terminal
        says what was changed and that the line was not written - or (ADR-0024 E-3) where its commit was not answered,
        that it is not known, and where to look. Returns whether it was written."""
        try:
            if alone:
                self.installation(state, detail)
            else:
                self.both(state, detail, installation_first)
            return True
        except store.StoreError as exc:
            if exc.unsure:
                self.say("%s: %s. Changed: %s" % (self.me, _line_not_known(self.s, " '%s'" % state, exc), changed))
                return False
            self.say("%s: its closing line '%s' could not be written (%s): it is not in the installation's record. "
                     "Changed: %s" % (self.me, state, exc, changed))
            return False


def _ended(me, say, exc, lines):
    """S-5: a failure outside a step - ending 1 where the act's begun lines were asked for (said), else 2."""
    if lines is not None and lines.begun:
        say("%s: FAILED after its begun lines (%s); what was changed is said above" % (me, exc))
        return FAILED
    say("%s: REFUSED: %s; nothing was changed" % (me, exc))
    return REFUSED


def _refused(me, say, exc):
    say("%s: REFUSED: %s; nothing was changed" % (me, exc))
    return REFUSED


# --- detach and attach (decision 7) ----------------------------------------------------------------------------------

def detach(url, suffix, say=print, keys=None):
    me = "raqib2 server store-detach"
    s = _opened(url, keys, me, say)
    if s is None:
        return REFUSED
    lines = None
    try:
        try:
            row = _row(s, suffix, (store.SERVING, store.NOT_SERVED))
            tied = tie(s, row["tenant"], keys) if keys is not None else None
        except Refusal as exc:
            return _refused(me, say, exc)
        tenant, who = row["tenant"], who_at_machine()
        lines = Lines(s, row, "detach", who, me, say, owe=True)
        lines.both("begun", tied or "")
        left, detached, step = 0, False, "its directory's row"
        try:   # H-3 (S-3): the row first - from its write no entry is bound (by the row's state) - then each leaving
            if not s.detach(tenant, web.now()):
                raise store.StoreError("its state changed while the act ran")
            detached, step = True, "the leaving of the operators entered in it"
            for bound in s.bound_sessions(tenant):   # each operator entered in it leaves, its line in its record
                whats = {role: words.record_left_detached(bound["operator"], role)
                         for role in ("auditor", "administrator")}
                if s.operator_leave(bound["digest"], web.now(), words.operator_who(bound["operator"]), whats):
                    left += 1
        except store.StoreError as exc:   # ADR-0024 D-3: a commit not answered is never said as nothing changed
            said = "at %s (%s); changed: %s" % (step, exc, (
                "its row detached; %d operators entered in it left%s, any other still entered" % (left, (
                    "; it is not known whether one more left (the line of its leaving, in the customer's record or "
                    "owed to it, says so)") if exc.unsure else "")) if detached else
                ROW_NOT_KNOWN % "detached" + "; no operator entered in it left by this run" if exc.unsure else
                "nothing - its row is as it was")
            lines.closing("failed", said, said)
            say("%s: FAILED %s" % (me, said))
            return FAILED
        done = "%d operators entered in it left; its store left as it is, where it is" % left
        if not lines.closing("done", done, "its row detached; " + done):
            return FAILED
    except store.StoreError as exc:
        return _ended(me, say, exc, lines)
    finally:
        s.close()
    say("%s: the customer %s is detached: the master page's acts, an operator's entry and a binding are refused at "
        "once, by its row; its sign-in, its endpoints' lines, its reading API and its collection get the one refusal - "
        "as a customer no directory names is answered - from the console's next pass where a console holds its store "
        "open, at once where none does; the timer's passes skip it without a finding" % (me, row["suffix"]))
    say("%s: %s" % (me, PASS_SAID % (store.TICK, apart.TIMER_SECONDS, apart.TIMER_SECONDS)))
    say("%s: done: %d operators entered in it left, each its line in its record; 'begun' and 'done' are in its own "
        "record and in the installation's%s" % (me, left, "; " + tied if tied else ""))
    say("%s: not done: its store is left as it is, where it is - not moved, not copied, not deleted - and its key is "
        "kept; nothing on the endpoints is stopped. raqib2 server store-attach serves it again" % me)
    return DONE


def _key_answers(s, tenant, keys):
    """Attach: None where the customer's key answers the identifier the directory keeps (or none is kept), else why."""
    kept = s.customer_key(tenant)
    if kept is None:
        return None
    if keys is None:
        return "the directory keeps its key's identifier, and no --keys DIR was given to read it by"
    path = os.path.join(keys, tenant + web.KEY_SUFFIX)
    try:
        data = web.factor_key_read(path)
    except ValueError as exc:
        return "its key in the key folder: %s" % exc
    if web.key_id_of(data) != kept:
        return "its key in the key folder is not the one the directory names (another identifier)"
    return None


def attach(url, suffix, say=print, keys=None):
    me = "raqib2 server store-attach"
    s = _opened(url, keys, me, say)
    if s is None:
        return REFUSED
    lines = None
    try:
        try:
            row = _row(s, suffix, (store.DETACHED,))
            tenant = row["tenant"]
            why = _key_answers(s, tenant, keys)
            if why is not None:
                raise Refusal(why)
            tied = tie(s, tenant, keys) if keys is not None else None
            try:
                s.act_store(row).close()
            except store.Older as exc:   # F-9 (Q-9): said as what it is, with its road
                raise Refusal("its store is of an older form (%s): raqib2 server upgrade-store --detached %s moves it "
                              "first" % (exc, row["suffix"]))
            except store.StoreError as exc:
                raise Refusal("its store does not answer the directory: %s" % exc)
        except Refusal as exc:
            return _refused(me, say, exc)
        lines = Lines(s, row, "attach", who_at_machine(), me, say)
        lines.both("begun", tied or "")
        try:
            if not s.attach(tenant):
                raise store.StoreError("its state changed while the act ran")
        except store.StoreError as exc:
            known = ROW_NOT_KNOWN % "written as served again" if exc.unsure else None   # ADR-0024 D-3
            lines.closing("failed", "at its directory's row (%s); %s" % (exc, known or "nothing else was changed"),
                          known or "nothing")
            say("%s: FAILED at its directory's row (%s); %s" % (me, exc, known or "its row is as it was"))
            return FAILED
        if not lines.closing("done", "served again", "its row served again"):
            return FAILED
    except store.StoreError as exc:
        return _ended(me, say, exc, lines)
    finally:
        s.close()
    say("%s: the customer %s is served again: its store and its key answer the directory's identifiers. A console that "
        "runs takes it at its timer's next pass; the lines owed to its record are written then. Its agents that kept "
        "their lines while it was detached send them, where the engine's file still holds them" % (me, row["suffix"]))
    say("%s: not done: nothing of its store but its record's lines was changed; its endpoints are not told; a "
        "collection ended by its agent while it was detached is not asked again" % me)
    return DONE


# --- the export (decision 8; B-5 e, f, h; F-8) ------------------------------------------------------------------------

def file_digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def _inside(path, place):
    if place is None:
        return False
    real, place = os.path.realpath(path), os.path.realpath(place)
    return real == place or real.startswith(place.rstrip(os.sep) + os.sep)


def _export_path(to, url, keys):
    """The file of --to sqlite:///FILE, or ValueError in words: never over a file, never inside the state, a stores'
    folder or the key folder (F-7, S-5: one customer's store is never written onto another's partition)."""
    if not isinstance(to, str) or not to.startswith("sqlite:///") or "?" in to:
        raise ValueError("--to: sqlite:///FILE - a new SQLite file, whatever the store's own kind")
    path = to[len("sqlite:///"):]
    if not path or path.endswith(os.sep):
        raise ValueError("--to: sqlite:///FILE names no file")
    path = os.path.abspath(path)
    folder = _stores_folder(url)
    for name, place in (("the state", os.path.dirname(folder) if folder else None), ("a stores' folder", folder),
                        ("the key folder", keys)):
        if _inside(path, place):
            raise ValueError("--to lies inside %s: an export is written outside the installation's folders" % name)
    for one in (path, path + MANIFEST_END, path + MANIFEST_END + PART_END, path + "-journal", path + "-wal"):
        if os.path.lexists(one):
            raise ValueError("%s is there: an export is never written over a file" % one)
    if not os.path.isdir(os.path.dirname(path)):
        raise ValueError("no folder at %s" % os.path.dirname(path))
    return path


def _to_problem(s, path):
    """H-3 (S-10): --to judged against each customer's folder by its real path - a folder that is a link to the
    customer's own volume among them (on SQLite; on a database server no customer's store has a folder here, and what
    is not judged is said in README). The words name no customer. None, or the problem."""
    if s.kind != "sqlite":
        return None
    after = None
    while True:
        rows = s._directory.customer_rows(after=after, limit=store.BATCH)
        for row in rows:
            if row["state"] == store.DESTROYED or not row["store"]:
                continue
            try:
                folder = os.path.dirname(store._url(s.where(row)).database)
            except store.StoreError:
                continue
            if _inside(path, folder):
                return "--to lies inside a customer's folder: an export is written outside the installation's folders"
        if len(rows) < store.BATCH:
            return None
        after = rows[-1]["tenant"]


EMPTIED = {"accounts": {"kdf": "", "salt": "", "digest": "", "factor_spare": None},
           "credentials": {"digest": "", "token": ""}}


def exported_row(table, row, at):
    """F-8: a row as the export carries it - no password verifier, spare codes' digest, credential digest or token
    digest; a reading token ended as a copy ends it (ADR-0020 decision 19)."""
    if table in EMPTIED:
        row = dict(row, **{k: v for k, v in EMPTIED[table].items() if k in row})
    if table == "read_tokens":
        row = copy._ended(table, row, at)
    return row


def _export_same(source, target, tenant, counted, batch, at):
    """Decision 4's compare of one tenant, but for what F-8 leaves out: the small tables whole, as the export carries
    them; the large ones by count; each run's head worked out again; the record's own check."""
    for table in store.ORDER:
        if not source.copy_count(tenant, table) == target.copy_count(tenant, table) == counted[table]:
            return False
        if table in store.SMALL or table in copy.SEALED or table in EMPTIED:
            after = None
            while True:
                mine = source.copy_rows(tenant, table, after=after, limit=batch)
                theirs = target.copy_rows(tenant, table, after=after, limit=batch)
                if table == "read_tokens":   # ended at the export's now: compared but for how it ended
                    mine = copy._arrived(table, [exported_row(table, r, at) for r in mine])
                    theirs = copy._arrived(table, theirs)
                else:
                    mine = [exported_row(table, r, at) for r in mine]
                if mine != theirs:
                    return False
                if len(mine) < batch:
                    break
                after = copy._after(table, mine[-1])
    mine, other = source.copy_heads(tenant), target.copy_heads(tenant)
    if set(mine) != set(other) or any(mine[r]["held"] != other[r]["worked"] or other[r]["held"] != other[r]["worked"]
                                      for r in mine):
        return False
    return target.record_check(tenant) == []


def _removed(path):
    """The export's file, its journal and its manifest (whole or a part) removed - none left beside no file."""
    for one in (path, path + "-journal", path + "-wal", path + "-shm", path + MANIFEST_END,
                path + MANIFEST_END + PART_END):
        if os.path.lexists(one):
            os.unlink(one)


def export(url, suffix, to, say=print, keys=None, batch=store.BATCH):
    me = "raqib2 server store-export"
    try:
        path = _export_path(to, url, keys)
    except ValueError as exc:
        return _refused(me, say, exc)
    s = _opened(url, keys, me, say)
    if s is None:
        return REFUSED
    made, lines = False, None
    try:
        try:
            problem = _to_problem(s, path)
            if problem is not None:
                raise Refusal(problem)
            row = _row(s, suffix, (store.SERVING, store.DETACHED))
            tied = tie(s, row["tenant"], keys) if keys is not None else None
            try:
                s.act_store(row).close()
            except store.StoreError as exc:
                raise Refusal("its store cannot be read: %s" % exc)
        except Refusal as exc:
            return _refused(me, say, exc)
        tenant, source_url, who = row["tenant"], s.where(row), who_at_machine()
        detached_file = row["state"] == store.DETACHED and store.kind(source_url) == "sqlite"
        source_file = store._url(source_url).database if detached_file else None
        lines = Lines(s, row, "export", who, me, say)
        lines.both("begun", tied or "")   # B-5 (g): before the read - so that the file holds its own export's line
        step = "the store's own digest before"
        try:
            before = file_digest(source_file) if detached_file else None
            step = "the store's one read"
            source = store.open_customer_held(source_url, tenant)
            try:
                step = "the export's file"
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # never over a file
                os.close(fd)
                made = True
                at = web.now()
                target = store._customer_made("sqlite:///" + path, tenant, None, None, None, store.MARK, copying=True)
                try:
                    step = "the walk"
                    counted, not_carried = {}, {}
                    for table in store.ORDER:   # decision 4's walk, one tenant: every row as F-8 carries it
                        counted[table], after = 0, None
                        while True:
                            rows = source.copy_rows(tenant, table, after=after, limit=batch)
                            if not rows:
                                break
                            counted[table] += target.copy_put(tenant, table, [exported_row(table, r, at) for r in rows],
                                                              whole=True)
                            after = copy._after(table, rows[-1])
                            if len(rows) < batch:
                                break
                    heads = source.chain_heads(tenant)
                    not_carried = {"verifiers": counted["accounts"], "credentials": counted["credentials"],
                                   "read_tokens": counted["read_tokens"],
                                   "tokens": source.copy_count(tenant, "tokens"), "sessions": heads.pop("sessions")}
                    step = "the compare"
                    if not _export_same(source, target, tenant, counted, batch, at):
                        raise store.StoreError("the file does not agree with the store (rows, a run's head or the "
                                               "record's own check)")
                    rows_ = {table: target.copy_count(tenant, table) for table in store.ORDER}
                    runs = sorted(({"endpoint_key": k[0], "run_key": k[1], "digest": v["held"]}
                                   for k, v in target.copy_heads(tenant).items()),
                                  key=lambda r: (r["endpoint_key"], r["run_key"]))
                    step = "its mark"
                    store.export_marked(target)   # F-8: an export for good - no opening serves it
                finally:
                    target.close()
            finally:
                source.close()
            step = "the store's own digest after"
            after_ = file_digest(source_file) if detached_file else None
            if before != after_:
                raise store.StoreError("the detached store's own file changed while it was read (SHA-256 before %s, "
                                       "after %s): refused" % (before, after_))
            step = "the export's file's digest"   # I-7: its own step, never the store's
            digest = file_digest(path)
            manifest = {
                "product": "raqib2", "version": __version__, "form": store.VERSION, "made": web.now(), "by": who,
                "customer": {"suffix": row["suffix"], "tenant": tenant}, "file": os.path.basename(path),
                "sha256": digest, "digest": DIGEST_SAID, "mark": store.EXPORT_MARK,
                "source_sha256": {"before": before, "after": after_} if detached_file else None,
                "source_said": ("the detached store's own file, before the export and after it: equal" if detached_file
                                else "one read of the store (served, or on a database server): its own digest is not "
                                     "said"),
                "rows": rows_, "heads": dict(heads, runs=runs),
                "not_carried": {k: {"count": not_carried[k], "said": NOT_CARRIED[k]} for k in NOT_CARRIED},
                "kind": ("a logical copy of the customer's store (NIST SP 800-86's term): the rows that are, not rows "
                         "deleted, free pages or slack; not an image - an image of the partition is the "
                         "administrator's act, with tools and a write blocker of their own"),
                "sealed": ("second-factor keys, the output's token and the single sign-on client secret are carried "
                           "sealed: they are void outside the installation, and the customer's key is not handed over"),
                "served": ("marked as an export for good: the product never opens it as a store to serve; who needs "
                           "the verifiers as evidence has the store itself on its own partition"),
                "times": ("made is the time of this file's making (UTC); each line's time lies in its row and is "
                          "carried as it is")}
            text = json.dumps(manifest, indent=1, sort_keys=True, ensure_ascii=True) + "\n"
            mark = hashlib.sha256(text.encode("ascii")).hexdigest()
            step = "the closing lines"
            closing = "file SHA-256 %s, manifest SHA-256 %s" % (digest, mark)
            step = "the manifest"   # F-7 (S-4): written last, whole, then given its name - never over a file
            fd = os.open(path + MANIFEST_END + PART_END, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="ascii") as handle:
                handle.write(text)
            os.link(path + MANIFEST_END + PART_END, path + MANIFEST_END)
            os.unlink(path + MANIFEST_END + PART_END)
            step = "the closing lines"
            lines.both("done", closing, installation_first=True)   # S-6: the installation's line first
            made = False
        except (store.StoreError, OSError) as exc:
            if made:
                _removed(path)
            said = "at %s (%s); %s" % (step, exc if isinstance(exc, store.StoreError) else type(exc).__name__,
                                       "the export's file and its manifest are removed" if made else "no file was made")
            lines.closing("failed", said, "nothing but its begun lines" + (
                " (the customer's own 'done' line may stand, written before the failure)" if
                "done" in lines.own_written else ""), installation_first=True)
            say("%s: FAILED %s; nothing was handed over" % (me, said))
            return FAILED
    except store.StoreError as exc:
        return _ended(me, say, exc, lines)
    finally:
        s.close()
    say("%s: the store of %s is copied into %s and compared as a copy is: every row of the small tables whole as the "
        "export carries it, the count of the large ones, each run's head worked out again and the record's own check "
        "agree" % (me, row["suffix"], path))
    say("%s: its manifest, beside the file as %s - send its SHA-256 by another road:" % (me, os.path.basename(
        path + MANIFEST_END)))
    for line in text.splitlines():
        say(line)
    say("%s: the file's SHA-256: %s; the manifest's SHA-256: %s; both are in the installation's record and the "
        "customer's" % (me, digest, mark))
    say("%s: not carried: %s" % (me, "; ".join("%s: %d" % (NOT_CARRIED[k], not_carried[k]) for k in NOT_CARRIED)))
    say("%s: not done: the store is not changed nor detached by it (a hand-over is this, then store-detach); the file "
        "is marked as an export and is never served; what becomes of it after is its holder's own record" % me)
    return DONE


# --- destroy (decision 7; B-5 a to d; F-3, F-5) -------------------------------------------------------------------------

def _keys_left(s, suffix, keys):
    """ADR-0024 E-3: where no customer of that suffix is held, the key files the key folder still holds of one that had
    it and was destroyed - by the file's name. A destroyed row keeps no suffix: whose a file is, is read from
    the installation's record, whose line of that destroy names both (words.customer_said). No other customer's file is
    named (rule 11), and nothing is removed."""
    suffix = suffix.strip().lower() if isinstance(suffix, str) else suffix
    if keys is None or not isinstance(suffix, str) or not store.SUFFIX.match(suffix) or s.act_row(suffix) is not None:
        return []
    gone = set()
    for name in os.listdir(keys):
        tenant = name[:-len(web.KEY_SUFFIX)] if name.endswith(web.KEY_SUFFIX) else ""
        row = s.customer(tenant) if store.TENANT_ID.match(tenant) else None
        if row is not None and row["state"] == store.DESTROYED:
            gone.add(tenant)
    found, after = set(), 0
    while gone - found:
        lines = s.installation_record(after=after, limit=store.BATCH_MOST)
        found |= {t for t in gone if any(r["what"].startswith(words.customer_said(suffix, t)) for r in lines)}
        if len(lines) < store.BATCH_MOST:
            break
        after = lines[-1]["seq"]
    return sorted(t + web.KEY_SUFFIX for t in found)


BEGUN = re.compile(r": destroy begun: to remove (?:its store \((.+?)\)|no store \((.+?): none found\))(?: and its key)?"
                   r"(?:; | by )")   # what a destroy's begun line says it would remove (destroy, below), read back


def _rest_left(s, suffix):
    """ADR-0024 F-5: where no customer of that suffix is held, what else may be left of one that had it and was
    destroyed, read from the installation's record, whose lines of that destroy name both: its sign-in counts where
    that run's closing line does not stand (it says of them itself), and its database where its server lists it still,
    or cannot be asked here. Of no other customer (rule 11); nothing is removed."""
    suffix = suffix.strip().lower() if isinstance(suffix, str) else suffix
    if not isinstance(suffix, str) or not store.SUFFIX.match(suffix) or s.act_row(suffix) is not None:
        return []
    begun, ended, after = {}, set(), 0
    head = words.customer_said(suffix, "")[:-1]   # its suffix and the bracket its id is in
    while True:
        lines = s.installation_record(after=after, limit=store.BATCH_MOST)
        for what in (r["what"] for r in lines if r["what"].startswith(head)):
            tenant = what[len(head):].partition(")")[0]
            said = BEGUN.match(what, len(head) + len(tenant) + 1)
            if said is not None:
                begun[tenant] = said.group(1) or said.group(2)
            elif what[len(head) + len(tenant) + 1:].startswith(" destroyed by "):
                ended.add(tenant)
        if len(lines) < store.BATCH_MOST:
            break
        after = lines[-1]["seq"]
    left = []
    for tenant, named in sorted(begun.items()):
        row = s.customer(tenant) if store.TENANT_ID.match(tenant) else None
        if row is None or row["state"] != store.DESTROYED:
            continue
        left += [COUNTS_LEFT] if tenant not in ended else []
        if not named.startswith("the SQLite file ") and s.database_left(named) is not False:
            left.append(DATABASE_LEFT % named)
    return left



def destroy(url, suffix, undone, say=print, keys=None, key_lost=False, console_stopped=False, keys_untied=False,
            store_gone=False):
    """I-2: its store removed first, then its row written destroyed, then its key's file deleted, then its sign-in
    counts removed - each said as removed at its own removal. A run that fails before its row says to run again (with
    --store-gone where this run removed the store), its key's file still in the folder for that run; one that fails
    after its row never does: it says what is left and how that ends."""
    me = "raqib2 server store-destroy"
    if keys_untied and not key_lost:   # H-1: asked by --key-lost alone here (and by customer-key --clear)
        return _refused(me, say, "--keys-untied is given with --key-lost alone")
    if key_lost and keys is None:   # F-3: a key is said as not found only where it was looked for
        return _refused(me, say, "--key-lost: give --keys DIR, the installation's key folder its key was looked for in")
    s = _opened(url, keys, me, say)
    if s is None:
        return REFUSED
    lines = None
    try:
        try:
            try:
                row = _row(s, suffix, (store.DETACHED,))
            except Refusal as exc:
                ended = _refused(me, say, exc)
                rest = _rest_left(s, suffix)
                if rest:   # ADR-0024 F-5: beside its key's file, below
                    say("%s: %s" % (me, LEFT_BY_A_DESTROY % "; ".join(rest)))
                try:
                    for name in _keys_left(s, suffix, keys):   # ADR-0024 E-3
                        say("%s: %s" % (me, KEY_LEFT % name))
                except OSError as failed:
                    say("%s: %s" % (me, KEYS_UNLISTED % type(failed).__name__))
                return ended
            tenant, where = row["tenant"], s.where(row)
            kind, named = store.kind(where), store.named(where)
            if store.let_go_at(row["why"]) is None and not console_stopped:
                raise Refusal("no console has written that it let go of its store since its detach at %s: a console "
                              "that runs writes it at its timer's next pass (%s); or give --console-stopped, your "
                              "word that no console of the installation runs" % (store.detached_at(row["why"]),
                                                                                  store.UNCLOSED_SAID))
            def look():   # Q-2: before each thing of this run that opens the store by its path, its own look at it
                if kind == "sqlite":
                    _told_real(os.path.abspath(store._url(where).database), absent=True)
            if kind == "sqlite":   # N-6 (Q-11), ADR-0023 O-2: with --store-gone or without it, what lies at its store's
                _real_file_or_none(where, named)   # path is told a real file before anything reads it; a link, a folder
            absent = False                         # or anything else there is refused, named, never followed
            try:
                if store.sessions_on(where):   # F-5: as the split refuses, whatever was said
                    raise Refusal("another session is connected to its database: it is not let go of - a console that "
                                  "still holds it is one cause; %s" % store.SESSION_ENDING)
            except store.Unreachable as exc:   # I-5 (3): not there by its server's answer, or nothing can be known
                absent = s.database_absent(where) is True
                if not absent:
                    raise Refusal(UNREACHED % (named, exc))
            kept = s.customer_key(tenant)
            key_path = os.path.join(keys, tenant + web.KEY_SUFFIX) if keys is not None else None
            found = (keys is not None and _key_file(keys, tenant, kept)) if kept is not None else (
                key_path is not None and os.path.lexists(key_path))
            if key_lost and found:   # H-3 (S-4): the word is not true - refused before anything is removed
                raise Refusal("--key-lost is given, but its key's file is in the key folder: it is not lost")
            if kept is not None and not found and not key_lost:   # F-3: refused before anything is removed
                raise Refusal("the directory keeps its key's identifier and %s: give the installation's key "
                              "folder, or --key-lost where its key is truly lost" % (
                                  "no --keys DIR was given" if keys is None else
                                  "the folder given holds no key file of it"))
            if not found:
                key_path = None
            tied = tie(s, tenant, keys, lost=key_lost, untied=keys_untied) if keys is not None else None
            if kind == "sqlite":
                _real_file_or_none(where, named)   # Q-2: what holds it is read next
            try:
                holds = None if absent else store.customer_holds(where, tenant)   # F-7 (S-1): its store alone
            except store.Busy:
                raise
            except store.Unread as exc:   # N-6 (S-6): the library could not read it - not known to be another's
                if not (store_gone and kind == "sqlite"):
                    raise
                raise Refusal("%s is at its store's path and could not be read (%s): not touched" % (named, exc))
            except store.StoreError as exc:   # M-1: a file there the product did not write is named, never removed
                if not (store_gone and kind == "sqlite"):
                    raise
                raise Refusal("%s is at its store's path and holds what the product did not write (%s): not touched" % (
                    named, exc))
            if holds is False:
                raise Refusal("its database holds what is not its own store alone (%s): not touched" % named)
            if holds is None and not store_gone:   # H-2: no store found - perhaps a volume not mounted
                raise Refusal(NO_STORE % (named + (ABSENT_SAID if absent else "")))
            if holds and store_gone:   # H-2: the word is not true
                raise Refusal("--store-gone is given, but its store is found where the directory says (%s): nothing "
                              "was removed" % named)
            if holds and kind == "sqlite":   # H-3 (S-2): its exclusive lock can be had now, or refused
                _real_file_or_none(where, named)   # Q-2
                store.store_locked(where, tenant).close()
        except Refusal as exc:
            return _refused(me, say, exc)
        what = "%s%s" % ("its store (%s)" % named if not store_gone else "no store (%s: none found)" % named,
                         " and its key" if key_path else "")
        given = "; ".join(w for w in (tied, "--console-stopped: the administrator's word that no console runs" if
                                      console_stopped else "", "--key-lost: " + KEY_LOST_SAID if key_lost else "",
                                      STORE_GONE_SAID if store_gone else "") if w)
        if not undone:
            say("%s: it would delete %s of the customer %s; nothing was changed. It cannot be undone: give "
                "--cannot-be-undone" % (me, what, row["suffix"]))
            for said in (DELETED, KEY_SAID if key_path else KEY_LOST_SAID if key_lost else None, WHOLE_SAID):
                if said:
                    say("%s: %s" % (me, said))
            return REFUSED
        who = who_at_machine()
        lines = Lines(s, row, "destroy", who, me, say, look=look)
        lines.both("begun", "to remove %s%s" % (what, "; " + given if given else ""))
        names, not_counted = None, None   # F-9 (Q-5), H-3 (S-8): the sign-in counts under its suffix, by the counts' key
        if keys is None:
            not_counted = "no --keys DIR was given, and the counts' key is read from the installation's key folder"
        elif store_gone:
            not_counted = "its store is gone, and its accounts' names are read from it"
        else:
            try:
                if _counting(s, keys):
                    look()   # Q-2: its accounts' names are read from it next
                    names = _account_names(s, row)
                else:
                    not_counted = ("the key folder holds no key of the sign-in counts (a console that ran without "
                                   "one kept them under a key of its run, which nothing keeps)")
            except (store.StoreError, ValueError) as exc:
                not_counted = "they could not be read (%s)" % exc
        removed, left, step, gone = [], [], "its row's state", False
        try:
            now_ = s.customer(tenant)   # I-4: read again just before the removal - refused there where not detached
            if now_ is None or now_["state"] != store.DETACHED:
                raise store.StoreError(NO_LONGER % (now_["state"] if now_ else "not named") + ": refused there, before "
                                       "its store's removal")
            step = "its store"
            if store_gone:   # H-2: no store of it removed, its folder left as it is
                bare = False
                if kind == "sqlite":   # M-1: a file at its store's path holding no table is its own: removed and said;
                    bare = _store_gone_main(where, tenant, removed)   # any other there fails the run here, named
                left.append("no store found, %s (--store-gone)" % ("its file held no table and was removed" if bare else
                                                                   "none removed"))
                if kind == "sqlite":   # K-6: a side file found is removed as the store's own, or the run fails here
                    sides = _store_gone_sides(where, removed, left)
                    if sides:
                        step = "its store's side files"
                        raise store.StoreError("a side file of its store could not be removed: %s" % ", ".join(sides))
                    stuck = _judging_removed(where, removed, left)   # L-1 K8-1: under --store-gone too
                    if stuck:
                        step = "its policy's judging folders"
                        raise store.StoreError("a folder of its policy's judging could not be removed: %s" % ", ".join(
                            stuck))
                    left += _store_gone_left(where)
                elif absent:
                    left.append("its database, %s, is not there by its server's answer: nothing of it is left to "
                                "drop" % named)
            elif kind == "sqlite":
                try:   # I-2 (S-3): each said at its own removal; K-4: the main file known as removed at its unlink,
                    _store_file_removed(where, tenant, removed, left)   # whatever fails after it
                finally:
                    gone = STORE_FILE_SAID in removed
                if left:
                    step = "its store's side files"
                    raise store.StoreError("a side file of its store could not be removed")
                stuck = _judging_removed(where, removed, left)   # L-1 K8-1: the product's own, removed with the store
                if stuck:
                    step = "its policy's judging folders"
                    raise store.StoreError("a folder of its policy's judging could not be removed: %s" % ", ".join(
                        stuck))
                folder = os.path.dirname(store._url(where).database)
                try:
                    os.rmdir(folder)
                    removed.append("its folder")
                except FileNotFoundError:
                    pass
                except OSError as exc:
                    left.append("its folder, %s, left: %s" % (folder, "it is a mount point in use" if
                                                             getattr(exc, "errno", None) == 16 else
                                                             "it holds files the product did not write"))
            else:
                try:
                    store.customer_dropped(where, tenant)
                except store.Empty:
                    raise store.StoreError("no store was found there to drop, where its last check found one")
                gone = True
                removed.append("its store's tables")
            step = "its directory's row"
            if not s.destroyed(tenant, web.now()):   # I-4: written only where the row is still detached
                now_ = s.customer(tenant)
                raise store.StoreError(NO_LONGER % (now_["state"] if now_ else "not named") + ": it is not written "
                                       "destroyed")
            removed.append("its row's name, suffix and store (the day kept)")
        except (store.StoreError, OSError) as exc:
            why = exc if isinstance(exc, store.StoreError) else type(exc).__name__
            unsure = step == "its directory's row" and getattr(exc, "unsure", False)   # ADR-0024 E-3
            said = "at %s (%s); removed by this run: %s%s; %s; its own record holds no closing line" % (
                step, why, ", ".join(removed) or "nothing", "; left: " + "; ".join(left) if left else "",
                DESTROY_NOT_KNOWN if unsure else "its row is not written destroyed")
            lines.closing("failed", said, said, alone=True)
            if unsure:   # E-3: where it was taken, a second run finds no customer - what it says is said here too
                rest = [KEY_MAY_BE_LEFT % os.path.basename(key_path)] if key_path else []   # F-5: all that may be left,
                rest.append(COUNTS_LEFT)                                        # and how each is seen
                if kind != "sqlite" and (gone or not absent):
                    rest.append(DATABASE_LEFT % named)
                say("%s: FAILED %s - where it is held still, run it again with --store-gone to finish it; where it is "
                    "not, may be left: %s" % (me, said, "; ".join(rest)))
            elif "no longer detached" in str(why):   # I-4: another act's - said truly, no second run named
                say("%s: FAILED %s - another act at the machine changed its row while this one ran: one act at a time "
                    "on one customer" % (me, said))
            else:   # I-2: before its row - run again; its key's file is still in the folder for that run
                say("%s: FAILED %s - run it again%s to finish it%s" % (
                    me, said, " with --store-gone (its store was removed by this run)" if gone else
                    " with --store-gone (as this run was given)" if store_gone else "",
                    "; its key's file is still in the key folder for that run" if key_path else ""))
            return FAILED
        failed_after, key_gone, counted = [], False, None   # I-2: after its row - never run again; what is left said
        if key_path is not None:
            try:
                os.unlink(key_path)
                key_gone = True
                removed.append("its key's file")
            except OSError as exc:
                failed_after.append("its key (%s)" % type(exc).__name__)
                left.append(("its key's file, of the identifier %s, left in the key folder: to be deleted at the "
                             "machine" % kept) if kept is not None else   # K-4: no identifier kept, none named
                            ("its key's file, %s, left in the key folder (the directory keeps no identifier of it): "
                             "to be deleted at the machine" % os.path.basename(key_path)))
        if names is not None:
            try:
                counted = s.attempts_forgotten(row["suffix"], names)
            except store.StoreError as exc:
                failed_after.append("its sign-in counts (%s)" % exc)
                left.append("its sign-in counts under its suffix, not removed: they end by themselves - each is swept "
                            "at a sign-in once its window has passed")
        at = web.now()
        dropped = kind != "sqlite" and (gone or (store_gone and not absent))   # I-2 (S-4): named whenever it is there
        deleted = gone or key_gone or any(one.startswith((STORE_FILE_SAID, SIDE_SAID, JUDGING_SAID)) for one in
                                          removed)   # K-6, K8-1, M-1
        method = "; ".join(m for m in (
            DELETED if deleted else "no file was deleted by this run",
            KEY_SAID if key_gone else KEY_LOST_SAID if key_lost else None,
            "its database, %s, is to be dropped at the machine (or its cluster)" % named if dropped else None) if m)
        counts = ("%d sign-in counts kept under its suffix removed" % counted if counted is not None else
                  "its sign-in counts were not looked for: %s" % not_counted if names is None else
                  "its sign-in counts were not removed")
        failed = (" and ".join(failed_after) if failed_after else None)
        done = ("the run failed at %s, after its row was written destroyed; " % failed if failed else "") + \
            ", ".join(removed) + "; " + counts + ("; left: " + "; ".join(left) if left else "")
        try:
            s.installation_record_add(ACT_WHO, words.record_server_command(words.record_destroyed(
                who, at, row["suffix"], tenant, kind, done, __version__, method, given)), at)
        except store.StoreError as exc:
            say("%s: %s. Removed by this run: %s" % (me, _line_not_known(s, "", exc) if exc.unsure else (   # E-3
                "its closing line could not be written (%s): it is not in the installation's record" % exc), done))
            return FAILED
    except store.StoreError as exc:
        return _ended(me, say, exc, lines)
    finally:
        s.close()
    if failed:
        say("%s: FAILED at %s, after its row was written destroyed: the customer %s is destroyed; removed by this run: "
            "%s; %s; left: %s. A second run finds no customer of that suffix: what is left ends as said" % (
                me, failed, row["suffix"], ", ".join(removed), counts, "; ".join(left)))
        if dropped:   # K-4: on a database server its database is still to be dropped at the machine, said here too
            say("%s: its database, %s, is to be dropped at the machine (or its cluster where it was a cluster of its "
                "own): the console's role holds no right to drop a database (ADR-0023, ruled B)" % (me, named))
        return FAILED
    say("%s: the customer %s is destroyed: removed by this run: %s; its row kept as destroyed, with the day %s and no "
        "other data - its name and suffix free again; %s" % (me, row["suffix"], ", ".join(removed), at[:10], counts))
    for one in left:
        say("%s: %s" % (me, one))
    if dropped:
        say("%s: its database, %s, is to be dropped at the machine (or its cluster where it was a cluster of its own): "
            "the console's role holds no right to drop a database (ADR-0023, ruled B); %s" % (
                me, named, "its tables alone were dropped" if gone else "it holds no store, and this run dropped "
                                                                        "nothing"))
    for said in (DELETED if deleted else None, KEY_SAID if key_gone else KEY_LOST_SAID if key_lost else None,
                 WHOLE_SAID):
        if said:
            say("%s: %s" % (me, said))
    say("%s: not done: no backup is touched, and every backup made before - of its store, of the key folder, of the "
        "whole state - still holds it; its closing line is in the installation's record alone" % me)
    return DONE


SIDE_ENDS = ("-journal", "-wal", "-shm")   # a SQLite store's side files, beside its main file
STORE_FILE_SAID = "its store's file"       # K-4: said at the main file's unlink, and read back for the words after
SIDE_SAID = "its store's side file"        # K-6: said at a side file's unlink
JUDGING_SAID = "its policy's judging folder"   # L-1 K8-1: said at a judging folder's removal
JUDGING_PREFIX = "raqib2-policy-"          # policy.Judge's act's folder, made under the customer's own folder (K-8 q-2)


def _store_file_removed(where, tenant, removed, left):
    """I-2 (S-3): a customer's SQLite store removed under its exclusive lock (H-3, S-2: taken again, a lock lost between
    the two takes fails the run with nothing removed) - its main file said as removed as soon as it is unlinked, each
    side file at its own unlink, a side file that cannot be unlinked named in left apart. Whether the main file went.
    ADR-0023 P-2 (S-4): what lies at the path is told a real file here too before anything opens it, and again before
    its unlink (O-2)."""
    folder = os.path.dirname(store._url(where).database)
    main = os.path.join(folder, store.STORE_FILE)
    _told_real(main)   # P-2: a link found here is never followed, not even to be locked
    held = store.store_locked(where, tenant)   # S-2: held from its last check to the removal
    try:
        if os.name == "nt":   # a file held open is not removed there: let go just before (NOT measured)
            held.close()
        _told_real(main)   # O-2: at the removal too, only a real file is unlinked and said as its store's file
        os.unlink(main)
        removed.append(STORE_FILE_SAID)
        for end in SIDE_ENDS:
            if os.path.lexists(main + end):
                try:
                    os.unlink(main + end)
                    removed.append("%s %s" % (SIDE_SAID, store.STORE_FILE + end))
                except OSError as exc:
                    left.append("its store's side file %s, left in its folder (%s)" % (store.STORE_FILE + end,
                                                                                       type(exc).__name__))
    finally:
        held.close()
    return True


def _told_real(main, absent=False):
    """O-2, P-2: what lies at a store's path told a real file by the system's own word of it, a link never followed;
    StoreError, named, where it is anything else or not there - or (R-1) where the look itself failed otherwise, which
    says nothing of what is there. absent (Q-2): nothing there is left to what would open it, which makes no file and
    says so in its own words."""
    try:
        st = os.lstat(main)
    except FileNotFoundError:
        if absent:
            return
        raise store.StoreError("its store's file was not there when it was to be removed") from None
    except OSError as exc:
        raise store.StoreError(NOT_LOOKED % type(exc).__name__) from None
    if not stat.S_ISREG(st.st_mode):
        raise store.StoreError("what lies at its store's path is not a real file (%s): not removed, never "
                               "followed" % ("a link" if stat.S_ISLNK(st.st_mode) else "a folder" if
                                             stat.S_ISDIR(st.st_mode) else "neither a file nor a folder"))


NOT_LOOKED = ("what lies at its store's path could not be looked at (%s): it is not known whether a store is there - "
              "not opened, not removed")   # R-1
BARE_SAID = STORE_FILE_SAID + ", which held no table"   # M-1: said at the unlink of a file at its store's path


def _real_file_or_none(where, named):
    """N-6 (Q-11), the first of M-1's two moments: what lies at its store's path is told to be a real file (or
    nothing) before the database library reads it - a link, a folder or anything else is refused, named, never read
    (a link is never followed). ADR-0023 O-2: on SQLite with --store-gone or without it, before anything is begun."""
    main = os.path.abspath(store._url(where).database)
    try:
        st = os.lstat(main)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise Refusal("%s is at its store's path and could not be looked at (%s): not touched" % (
            named, type(exc).__name__)) from None
    if not stat.S_ISREG(st.st_mode):
        raise Refusal("%s is at its store's path and is not a real file (%s): not read, not touched" % (
            named, "a link, never followed" if stat.S_ISLNK(st.st_mode) else
            "a folder" if stat.S_ISDIR(st.st_mode) else "neither a file nor a folder"))


def _store_gone_main(where, tenant, removed):
    """M-1 (K-6 for the main file, under --store-gone on SQLite): a file at its store's own path. None there: False. One
    that holds no table at all (no bytes, or emptied) is the store's own: removed, said as removed and as holding no
    table (BARE_SAID): True. Anything else there - a link, a folder, a store found, what the product did not write, or
    a file of no table that cannot be removed - fails the run here, before its row, named (StoreError): no run ends
    done with a file at its store's path."""
    main = os.path.abspath(store._url(where).database)
    try:   # R-1: a look that fails otherwise than "not there" is never read as nothing there
        os.lstat(main)
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise store.StoreError(NOT_LOOKED % type(exc).__name__) from None
    if os.path.islink(main) or not os.path.isfile(main):
        raise store.StoreError("%s is at its store's path and is not a file the product wrote: not removed" % main)
    try:
        holds = None if os.path.getsize(main) == 0 else store.customer_holds(where, tenant)
    except (store.Unread, store.Busy) as exc:   # N-6 (S-6): not read - not known to hold no table, nor another's
        raise store.StoreError("its store's file, %s, is there and could not be read (%s): not removed" % (
            main, exc)) from None
    except store.StoreError as exc:
        raise store.StoreError("its store's file, %s, is there and holds what the product did not write (%s): not "
                               "removed" % (main, exc)) from None
    except OSError as exc:
        raise store.StoreError("its store's file, %s, is there and could not be read (%s): not removed" % (
            main, type(exc).__name__)) from None
    if holds is not None:
        raise store.StoreError("its store's file, %s, is there and holds %s: not removed" % (
            main, "its store" if holds else "what is not its own store alone"))
    try:
        os.unlink(main)
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise store.StoreError("its store's file, %s, holds no table and could not be removed (%s)" % (
            main, type(exc).__name__)) from None
    removed.append(BARE_SAID)
    return True


def _store_gone_sides(where, removed, left):
    """K-6 (J-1 q-2 under --store-gone): each side file of its store found in its folder removed as the store's own,
    said at its own unlink; one that cannot be removed named in left. Returns the names of those left (the run then
    fails before its row: no row is written destroyed while a file of its store is known to remain)."""
    main = os.path.join(os.path.dirname(store._url(where).database), store.STORE_FILE)
    stuck = []
    for end in SIDE_ENDS:
        if os.path.lexists(main + end):
            try:
                os.unlink(main + end)
                removed.append("%s %s" % (SIDE_SAID, store.STORE_FILE + end))
            except OSError as exc:
                stuck.append(store.STORE_FILE + end)
                left.append("its store's side file %s, left in its folder (%s)" % (store.STORE_FILE + end,
                                                                                   type(exc).__name__))
    return stuck


def _judging_removed(where, removed, left):
    """L-1 K8-1: a folder of its policy's judging left under the customer's own folder (a console that died while it
    judged) is the product's own and holds a rule of that customer: removed with its store, each said at its own
    removal, never named as files the product did not write. Only a folder of the judge's own name, a folder and not a
    link, directly in the customer's folder; one that cannot be removed is named in left. Returns the names of those
    left (the run then fails before its row, as for a side file: K-6)."""
    folder = os.path.dirname(store._url(where).database)
    try:
        names = sorted(os.listdir(folder))
    except FileNotFoundError:
        return []
    stuck = []
    for name in names:
        path = os.path.join(folder, name)
        if not name.startswith(JUDGING_PREFIX) or os.path.islink(path) or not os.path.isdir(path):
            continue
        try:
            shutil.rmtree(path)
            removed.append("%s %s" % (JUDGING_SAID, name))
        except OSError as exc:
            stuck.append(name)
            left.append("%s %s, left in its folder (%s)" % (JUDGING_SAID, name, type(exc).__name__))
    return stuck


def _store_gone_left(where):
    """I-2 (S-5), I-5: under --store-gone on SQLite - its folder said as there and left as it is (it may be a mount
    point), or as not there (K-6: its side files were removed before, or the run failed)."""
    folder = os.path.dirname(store._url(where).database)
    out = []
    out.append(("its folder, %s, left as it is (it may be a mount point)" if os.path.isdir(folder) else
                "its folder, %s, is not there") % folder)
    return out


def _counting(s, keys):
    """F-9 (Q-5): the installation's key of the sign-in counts, read from the key folder where it is (never made here);
    whether it was. Without it the counts were made under a console's own key of its run, which nothing keeps."""
    path = os.path.join(keys, web.COUNTS_KEY) if keys is not None else None
    if path is None or not os.path.lexists(path):
        return False
    s.counting(base64.urlsafe_b64decode(web.factor_key_read(path)))
    return True


def _account_names(s, row):
    held = s.act_store(row)
    try:
        names, after = [], None
        while True:
            got = held.accounts(row["tenant"], after=after, limit=store.BATCH)
            names += [a["name"] for a in got]
            if len(got) < store.BATCH:
                return names
            after = got[-1]["name"]
    finally:
        held.close()


# --- the key's command (E-5; F-4) ----------------------------------------------------------------------------------------

def _counted(fields):
    counts = {}
    for f in fields:
        counts[f["kind"]] = counts.get(f["kind"], 0) + 1
    return counts


def _kinds(counts):
    return "; ".join("%d of the kind %s" % (counts[k], words.FIELD_KINDS[k]) for k in "fos" if counts.get(k)) or "none"


def _opens(sealer, value, tenant):
    """The plain words of a sealed field where sealer opens it and it is that customer's, else None."""
    if sealer is None:
        return None
    try:
        plain = sealer.decrypt(value.encode("ascii"))
        owner = json.loads(plain.decode("utf-8"))[0]
    except (InvalidToken, ValueError, UnicodeError, TypeError, IndexError, KeyError):
        return None
    return plain if isinstance(owner, list) and owner and owner[0] == tenant else None


def _key_held(s, tenant, keys):
    """E-5: the customer's key as held - ("none", None): no file; ("good", (its Fernet, its identifier, whether the
    directory keeps none)); ("bad", why) - read, never printed."""
    path = os.path.join(keys, tenant + web.KEY_SUFFIX)
    if not os.path.lexists(path):
        return "none", None
    try:
        data = web.factor_key_read(path)
    except ValueError as exc:
        return "bad", "its key file cannot be read: %s" % exc
    kept = s.customer_key(tenant)
    if kept is not None and web.key_id_of(data) != kept:
        return "bad", "its key file is not the key the directory names (another identifier)"
    return "good", (Fernet(data), web.key_id_of(data), kept is None)


def customer_key(url, suffix, keys, reseal_from=None, clear=False, undone=False, say=print, keys_untied=False):
    me = "raqib2 server customer-key"
    if keys is None:
        return _refused(me, say, "--keys DIR, the installation's key folder")
    if (reseal_from is None) == (not clear):
        return _refused(me, say, "--reseal-from FILE or --clear, one of them")
    if keys_untied and not clear:   # H-1: asked by --clear alone here (and by store-destroy --key-lost)
        return _refused(me, say, "--keys-untied is given with --clear alone")
    s = _opened(url, keys, me, say)
    if s is None:
        return REFUSED
    lines = None
    try:
        try:
            given = None
            if reseal_from is not None:   # F-7 (S-7): read after the owner check
                try:
                    given = Fernet(web.factor_key_read(reseal_from))
                except ValueError as exc:
                    raise Refusal("--reseal-from: %s" % exc)
            row = _row(s, suffix, (store.SERVING, store.NOT_SERVED, store.DETACHED))
            tenant = row["tenant"]
            if not any(f["tenant"] == tenant and f["kind"] == store.KEY_KIND for f in s.installation_findings(
                    limit=store.BATCH_MOST)):
                raise Refusal("the customer %s has no open finding of its key: nothing is to be mended" % row["suffix"])
            state, held = _key_held(s, tenant, keys)
            if state == "bad":
                raise Refusal("%s - the command never deletes nor writes over a key file: put back the right one, or "
                              "move this one aside at the machine" % held)
            tied = tie(s, tenant, keys, lost=state != "good", untied=keys_untied)
            try:
                own = s.act_store(row)
            except store.StoreError as exc:
                raise Refusal("its store cannot be read: %s" % exc)
        except Refusal as exc:
            return _refused(me, say, exc)
        lines = Lines(s, row, "key's fields resealed from a key given" if given is not None else "key's fields cleared",
                      who_at_machine(), me, say)
        try:
            return _key_mended(s, own, row, keys, given, clear, undone, state, held, tied, me, say, lines)
        finally:
            own.close()
    except store.StoreError as exc:
        return _ended(me, say, exc, lines)
    finally:
        s.close()


def _key_mended(s, own, row, keys, given, clear, undone, state, held, tied, me, say, lines):
    tenant, suffix = row["tenant"], row["suffix"]
    mine = held[0] if state == "good" else None
    fields = own.sealed_fields(tenant)
    unopened = [f for f in fields if _opens(mine, f["value"], tenant) is None]
    say("%s: the customer %s holds %d sealed fields; its key %s; not opened by it: %s" % (
        me, suffix, len(fields), "reads well" if mine is not None else "is not there (a new one would be made)",
        _kinds(_counted(unopened))))
    who = lines.who
    if given is not None:
        plains = {id(f): _opens(given, f["value"], tenant) for f in unopened}
        taken = [f for f in unopened if plains[id(f)] is not None]
        if unopened and not taken:
            return _refused(me, say, "the key given opens none of the %d fields not opened: it is not the key they "
                                     "were sealed with" % len(unopened))
        way = "key's fields resealed from a key given"
        changes = [{"table": f["table"], "key": f["key"], "field": f["field"], "old": f["value"], "new": "pending"}
                   for f in taken]
    else:
        taken = unopened
        way = "key's fields cleared"
        if not undone:
            return _refused(me, say, "it would set empty %s - second factors enrolled again, the output's token and "
                                     "the client secret given again, every session of an account whose factor is "
                                     "cleared ended. It cannot be undone: give --cannot-be-undone" % _kinds(
                                         _counted(unopened)))
        changes = [{"table": f["table"], "key": f["key"], "field": f["field"], "old": f["value"], "new": None}
                   for f in unopened]
        try:   # F-4: judged before any key is made - the one-administrator-left rule among it
            own.sealed_put(tenant, changes, web.now(), (ACT_WHO, words.record_act(way, "judged", who)), judge=True)
        except store.BreakGlass as exc:
            return _refused(me, say, "%s - turn its single sign-on off first (raqib2 server sso-off)" % exc)
    lines.both("begun", "%s%s" % (_kinds(_counted(taken)), "; " + tied if tied else ""))
    made, step, changed_ = False, "its key", []   # I-7: each change said where it was made, and no other
    try:
        if mine is None:   # E-5: a new key made only where none is held; its identifier kept in place of the one before
            path = os.path.join(keys, tenant + web.KEY_SUFFIX)
            if not web.factor_key_make(path):
                raise store.StoreError("a key file came to be there while the act ran")
            made = True
            changed_.append("a new key made")
            data = web.factor_key_read(path)
            mine = Fernet(data)
            step = "its key's identifier"
            s.key_replace(tenant, web.key_id_of(data))
            changed_.append("its identifier kept")
        elif held[2]:   # a key made before the directory kept identifiers: kept from here on
            step = "its key's identifier"
            s.customer_key_set(tenant, held[1])
            changed_.append("its key's identifier kept")
        if given is not None:
            for change, f in zip(changes, taken):
                change["new"] = mine.encrypt(plains[id(f)]).decode("ascii")
        step = "the fields"
        done = own.sealed_put(tenant, changes, web.now(), (ACT_WHO, words.record_act(way, "written", who, _kinds(
            _counted(taken)))))
        changed_.append("%d fields written (%s)" % (done, _kinds(_counted(taken))))
        step = "the read again"
        after = own.sealed_fields(tenant)
        if given is not None:   # compared as the split compares: each field opened, the new by its own key
            wanted = {(c["table"], c["key"], c["field"]): plains[id(f)] for c, f in zip(changes, taken)}
            got = {(f["table"], f["key"], f["field"]): _opens(mine, f["value"], tenant) for f in after}
            if any(got.get(k) != v for k, v in wanted.items()):
                raise store.StoreError("a field resealed does not open to what it held")
    except (store.StoreError, OSError, ValueError) as exc:
        said = "at %s (%s); changed: %s" % (step, exc if isinstance(exc, (store.StoreError, ValueError)) else
                                            type(exc).__name__, "; ".join(changed_) or "nothing but these lines")
        lines.closing("failed", said, said)
        say("%s: FAILED %s; the finding stays open" % (me, said))
        return FAILED
    left = [f for f in after if _opens(mine, f["value"], tenant) is None]
    changed = "%d fields changed (%s)%s; after, not opened by its key: %s" % (
        done, _kinds(_counted(taken)), "; a new key made" if made else "", _kinds(_counted(left)))
    try:
        if left:
            s.finding(store.KEY_KIND, tenant, words.counted_why("key unopened", _counted(left)), web.now())
        elif s.finding_ended(tenant, store.KEY_KIND, web.now()) is not None:
            s.installation_record_add(ACT_WHO, words.record_key_well(suffix), web.now())
    except store.StoreError as exc:   # S-6: what was changed said, with the line not written
        lines.closing("failed", "at its finding (%s); changed: %s" % (exc, changed), changed)
        say("%s: FAILED at its finding (%s); changed: %s" % (me, exc, changed))
        return FAILED
    if left:
        lines.closing("done", changed + "; the finding stays open", changed)
        say("%s: %s - the finding stays open" % (me, changed))
        return FAILED
    if not lines.closing("done", changed + "; its finding ended", changed + "; its finding ended"):
        return FAILED
    say("%s: %s; read again, every sealed field of %s opens by its own key: its finding is ended" % (me, changed, suffix))
    say("%s: not done: the key's file is never printed nor read from a page; %s" % (
        me, "second factors cleared are enrolled again at their next sign-in, and the output's token and the client "
            "secret are given again on their pages" if given is None else "nothing was cleared"))
    return DONE


def manifest_of(path):
    """The manifest written beside an export's file, read back (the tests', and an administrator's check)."""
    with open(path + MANIFEST_END, "r", encoding="ascii") as handle:
        return json.load(handle)
