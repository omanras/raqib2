"""ADR-0023 decisions 7 and 8, Amendment B's B-5 (a) to (i), Amendment E's E-5 and E-7: removing a customer, its
export, and the key's command - each an administrator's command at the machine, on the product's own stores and
nothing else (D-1): no program is stopped, nothing is blocked.

- store-detach: the customer's sign-in, ingest and API get the one refusal (answered as a tenant no directory names);
  its row kept as detached, its store left as it is, where it is; the timer's passes skip it without a finding.
- store-attach: only of a detached customer whose store and key answer the directory's identifiers.
- store-export: the customer's store copied by the split's walk into a new SQLite file, opened read-only, never over a
  file, compared as a copy is, with a manifest (B-5 f) said on the terminal and written beside the file.
- store-destroy: only of a detached customer, with --cannot-be-undone; its store deleted, its key deleted, its row kept
  as destroyed with the day alone. Deleted, not sanitised (B-5 a, b, c); the product issues no certificate.
- customer-key (E-5): --reseal-from FILE, or --clear --cannot-be-undone, for a customer with an open key finding.

Each act is refused unless run as the directory's owner; writes its line in the installation's record and in the
customer's own before the store leaves or changes (B-5 g); and says on the terminal what it did and what it did not.
What it says names the one customer acted on and no other (D-2). Every function returns an exit: 0 done, 1 failed (said,
with what is left), 2 refused (nothing was changed)."""

import hashlib
import json
import os

from cryptography.fernet import Fernet, InvalidToken

from raqib2 import __version__
from raqib2.server import copy, store, web, words

DONE, FAILED, REFUSED = 0, 1, 2
LET_GO = 2 * store.TICK   # seconds after a detach before a destroy: a console that runs lets go at its timer's next pass
MANIFEST_END = ".manifest.json"   # B-5 (f): the manifest beside the export's file
DIGEST_SAID = ("SHA-256 (the text of 2006 of NIST SP 800-86 names SHA-1 and MD5; SHA-256 is taken as the stronger)")
ACT_WHO = words.SERVER_COMMAND   # who the records' lines name; the person at the machine is in the line's words
DELETED = ("deleted, not sanitised: a file removed leaves its blocks on the device (none of NIST SP 800-88's three "
           "acts - clear, purge, destroy - is made by it)")
KEY_SAID = ("its key deleted is not a cryptographic erase of its store: the store's lines lay on the device unsealed, and "
            "the key sealed a few fields alone, which are unreadable only where no copy of the key is left - a backup of "
            "the key folder is such a copy")
WHOLE_SAID = ("on a partition, a volume or a device of the customer's own the machine's administrator can sanitise the "
              "whole of it and touch no other customer; the sanitising, its verification and its certificate are the "
              "administrator's, under the organisation's own programme: the product issues no certificate of "
              "sanitisation")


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
    database server the owner of the installation's key folder (--keys: the service's user's own, 0700), the one user
    the database is reached as. The problem in words, or None."""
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
                    "install-server.sh runs its commands, by runuser)")
    if not sqlite and keys is None:
        return ("on a database server the act is run as the directory's owner, the service's user, who owns the "
                "installation's key folder: give --keys DIR")
    if keys is not None:
        folder = store.stores_folder(parsed.database) if sqlite and parsed.database not in (None, "", ":memory:") \
            else None
        problem = web.keys_problem(keys, state=os.path.dirname(folder) if folder else None, stores=folder)
        if problem is not None:
            return "--keys: %s" % problem
    return None


def _opened(url, keys, me, say):
    """The installation at url, opened to be written, or None (said)."""
    problem = owner_problem(url, keys)
    if problem is not None:
        say("%s: REFUSED: %s; nothing was changed" % (me, problem))
        return None
    try:
        store.open_source(url).close()
        return store.open(url)
    except store.StoreError as exc:
        say("%s: REFUSED: %s; nothing was changed" % (me, exc))
        return None


def _row(s, suffix, me, say, states):
    """The customer of that suffix, in one of states, or None (said in words that name no other customer)."""
    row = s.act_row(suffix.strip().lower() if isinstance(suffix, str) else suffix)
    if row is None:
        say("%s: REFUSED: no customer of that suffix (a destroyed customer keeps no suffix); nothing was changed" % me)
        return None
    if row["state"] not in states:
        said = {store.DETACHED: "it is detached (since %s): raqib2 server store-attach serves it again, or "
                                "store-export hands it over, or store-destroy deletes it" % row["why"],
                store.BEING_MADE: "its making did not end: raqib2 server customer-add run again finishes it or removes "
                                  "it",
                store.SERVING: "it is served, not detached: raqib2 server store-detach detaches it first",
                store.NOT_SERVED: "it is not served, and not detached: raqib2 server store-detach detaches it first"}
        say("%s: REFUSED: the customer %s: %s; nothing was changed" % (me, row["suffix"], said.get(
            row["state"], row["state"])))
        return None
    return row


def _line(s, row, what, at, say, me, owe=False):
    """B-5 (g): the act's line in the customer's own record, before its store leaves or changes - opened apart from the
    router. Returns whether it was written; where it could not be and owe is set, it is owed (the directory's)."""
    try:
        own = s.act_store(row)
    except store.StoreError as exc:
        own, why = None, str(exc)
    if own is not None:
        try:
            own.record_add(row["tenant"], ACT_WHO, what, at)
            return True
        except store.StoreError as exc:
            why = str(exc)
        finally:
            own.close()
    if owe:
        s.owe(row["tenant"], ACT_WHO, what, at)
        say("%s: the customer's own record could not be written (%s): its line is owed, kept in the directory until "
            "it can be" % (me, why))
    else:
        say("%s: the customer's own record could not be written (%s): its line is in the installation's record alone"
            % (me, why))
    return False


def _installation_line(s, what, at):
    s.installation_record_add(ACT_WHO, words.record_server_command(what), at)


# --- detach and attach (decision 7) ----------------------------------------------------------------------------------

def detach(url, suffix, say=print, keys=None):
    me = "raqib2 server store-detach"
    s = _opened(url, keys, me, say)
    if s is None:
        return REFUSED
    try:
        row = _row(s, suffix, me, say, (store.SERVING, store.NOT_SERVED))
        if row is None:
            return REFUSED
        tenant, at, who = row["tenant"], web.now(), who_at_machine()
        left = 0
        for bound in s.bound_sessions(tenant):   # each operator entered in it leaves first, its line in its record
            whats = {role: words.record_left_detached(bound["operator"], role) for role in ("auditor", "administrator")}
            if s.operator_leave(bound["digest"], at, words.operator_who(bound["operator"]), whats, end=False):
                left += 1
        written = _line(s, row, words.record_act_detached(who), at, say, me, owe=True)
        _installation_line(s, words.record_customer_act("detached", row["suffix"], tenant, who), at)
        if not s.detach(tenant, at):
            say("%s: FAILED: its state changed while the act ran; its lines are written, its row is as it was - run it "
                "again" % me)
            return FAILED
    except store.StoreError as exc:
        say("%s: FAILED: %s" % (me, exc))
        return FAILED
    finally:
        s.close()
    say("%s: the customer %s is detached: its sign-in, its endpoints' lines and its reading API get the one refusal, "
        "as a customer no directory names is answered; the timer's passes skip it without a finding. A console that "
        "runs lets go of its store at its timer's next pass (within %d seconds)" % (me, row["suffix"], store.TICK))
    say("%s: done: %d operators entered in it left, each its line in its record; the act's line in its own record%s and "
        "in the installation's" % (me, left, "" if written else " (owed)"))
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
    try:
        data = web.factor_key_read(os.path.join(keys, tenant + web.KEY_SUFFIX))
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
    try:
        row = _row(s, suffix, me, say, (store.DETACHED,))
        if row is None:
            return REFUSED
        tenant = row["tenant"]
        try:
            own = s.act_store(row)
        except store.StoreError as exc:
            say("%s: REFUSED: its store does not answer the directory: %s; nothing was changed" % (me, exc))
            return REFUSED
        try:
            why = _key_answers(s, tenant, keys)
            if why is not None:
                say("%s: REFUSED: %s; nothing was changed" % (me, why))
                return REFUSED
            at, who = web.now(), who_at_machine()
            own.record_add(tenant, ACT_WHO, words.record_act_attached(who), at)
        finally:
            own.close()
        _installation_line(s, words.record_customer_act("attached", row["suffix"], tenant, who), at)
        if not s.attach(tenant):
            say("%s: FAILED: its state changed while the act ran; its lines are written - run it again" % me)
            return FAILED
    except store.StoreError as exc:
        say("%s: FAILED: %s" % (me, exc))
        return FAILED
    finally:
        s.close()
    say("%s: the customer %s is served again: its store and its key answer the directory's identifiers. A console that "
        "runs takes it at its timer's next pass (within %d seconds); the lines owed to its record are written then. "
        "Its endpoints refused while it was detached send what they kept" % (me, row["suffix"], store.TICK))
    return DONE


# --- the export (decision 8; B-5 e, f, h) -----------------------------------------------------------------------------

def file_digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def _export_path(to):
    """The file of --to sqlite:///FILE, or ValueError in words."""
    if not isinstance(to, str) or not to.startswith("sqlite:///") or "?" in to:
        raise ValueError("--to: sqlite:///FILE - a new SQLite file, whatever the store's own kind")
    path = to[len("sqlite:///"):]
    if not path or path.endswith(os.sep):
        raise ValueError("--to: sqlite:///FILE names no file")
    path = os.path.abspath(path)
    for one in (path, path + MANIFEST_END, path + "-journal", path + "-wal"):
        if os.path.lexists(one):
            raise ValueError("%s is there: an export is never written over a file" % one)
    if not os.path.isdir(os.path.dirname(path)):
        raise ValueError("no folder at %s" % os.path.dirname(path))
    return path


def export(url, suffix, to, say=print, keys=None, batch=store.BATCH):
    me = "raqib2 server store-export"
    try:
        path = _export_path(to)
    except ValueError as exc:
        say("%s: REFUSED: %s; nothing was changed" % (me, exc))
        return REFUSED
    s = _opened(url, keys, me, say)
    if s is None:
        return REFUSED
    made = False
    try:
        row = _row(s, suffix, me, say, (store.SERVING, store.DETACHED))
        if row is None:
            return REFUSED
        tenant, source_url = row["tenant"], s.where(row)
        detached_file = row["state"] == store.DETACHED and store.kind(source_url) == "sqlite"
        source_file = store._url(source_url).database if detached_file else None
        at, who = web.now(), who_at_machine()
        try:   # B-5 (g): its line in its own record first - so that the file holds its own export's line
            own = s.act_store(row)
            try:
                own.record_add(tenant, ACT_WHO, words.record_act_exported(who), at)
            finally:
                own.close()
        except store.StoreError as exc:
            say("%s: REFUSED: its store cannot be read and written: %s; nothing was exported" % (me, exc))
            return REFUSED
        _installation_line(s, words.record_customer_act("export begun", row["suffix"], tenant, who), at)
        before = file_digest(source_file) if detached_file else None
        source = store.open_customer_held(source_url, tenant)
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # never over a file
            os.close(fd)
            made = True
            target = store._customer_made("sqlite:///" + path, tenant, None, None, None, store.MARK, copying=True)
            try:
                counted = {}
                for table in store.SPLIT_ORDER:   # decision 4's walk, one tenant: every row as it is held
                    counted[table], after = 0, None
                    while True:
                        rows = source.copy_rows(tenant, table, after=after, limit=batch)
                        if not rows:
                            break
                        counted[table] += target.copy_put(tenant, table, rows, whole=True)
                        after = copy._after(table, rows[-1])
                        if len(rows) < batch:
                            break
                same = copy._split_same(source, target, tenant, counted, batch)
                rows_ = {table: target.copy_count(tenant, table) for table in store.SPLIT_ORDER}
                heads = target.chain_heads(tenant)
                runs = sorted(({"endpoint_key": k[0], "run_key": k[1], "digest": v["held"]}
                               for k, v in target.copy_heads(tenant).items()),
                              key=lambda r: (r["endpoint_key"], r["run_key"]))
                if same:
                    store._unmarked(target)
            finally:
                target.close()
        finally:
            source.close()
        after_ = file_digest(source_file) if detached_file else None
        if not same:
            _removed(path)
            made = False
            say("%s: FAILED: the file does not agree with the store (rows, a run's head or the record's own check): it "
                "is removed; nothing was handed over" % me)
            _installation_line(s, words.record_customer_act("export not agreed, its file removed", row["suffix"],
                                                            tenant, who), web.now())
            return FAILED
        if before != after_:
            _removed(path)
            made = False
            say("%s: REFUSED: the detached store's own file changed while it was read (SHA-256 before %s, after %s): "
                "the export's file is removed; nothing was handed over" % (me, before, after_))
            _installation_line(s, words.record_customer_act("export refused, the store changed, its file removed",
                                                            row["suffix"], tenant, who), web.now())
            return REFUSED
        digest = file_digest(path)
        manifest = {"product": "raqib2", "version": __version__, "form": store.VERSION,
                    "made": web.now(), "by": who, "customer": {"suffix": row["suffix"], "tenant": tenant},
                    "file": os.path.basename(path), "sha256": digest, "digest": DIGEST_SAID,
                    "source_sha256": {"before": before, "after": after_} if detached_file else None,
                    "source_said": ("the detached store's own file, before the export and after it: equal" if
                                    detached_file else "one read of the store (served, or on a database server): its "
                                                       "own digest is not said"),
                    "rows": rows_, "heads": dict(heads, runs=runs),
                    "kind": ("a logical copy of the customer's store (NIST SP 800-86's term): the rows that are, not "
                             "rows deleted, free pages or slack; not an image - an image of the partition is the "
                             "administrator's act, with tools and a write blocker of their own"),
                    "sealed": ("second-factor keys, the output's token and the single sign-on client secret are "
                               "carried sealed: they are void outside the installation, and the customer's key is not "
                               "handed over; sessions are not carried"),
                    "times": ("made is the time of this file's making (UTC); each line's time lies in its row and is "
                              "carried as it is")}
        text = json.dumps(manifest, indent=1, sort_keys=True, ensure_ascii=True) + "\n"
        fd = os.open(path + MANIFEST_END, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as handle:
            handle.write(text)
        _installation_line(s, words.record_customer_act("exported, SHA-256 %s" % digest, row["suffix"], tenant, who),
                           web.now())
        made = False
    except (store.StoreError, OSError) as exc:
        if made:
            _removed(path)
        say("%s: FAILED: %s; %s" % (me, exc if isinstance(exc, store.StoreError) else type(exc).__name__,
                                    "the export's file is removed" if made else "no file was made"))
        return FAILED
    finally:
        s.close()
    say("%s: the store of %s is copied into %s and compared as a copy is: every row of the small tables whole, the "
        "count of the large ones, each run's head worked out again and the record's own check agree" % (
            me, row["suffix"], path))
    say("%s: its manifest, beside the file as %s - send its SHA-256 by another road:" % (me, os.path.basename(
        path + MANIFEST_END)))
    for line in text.splitlines():
        say(line)
    say("%s: the file's SHA-256: %s; the manifest's SHA-256: %s" % (me, digest, hashlib.sha256(
        text.encode("ascii")).hexdigest()))
    say("%s: not done: the store is not changed nor detached by it (a hand-over is this, then store-detach); what is "
        "sealed stays sealed and its key is not handed over; what becomes of the file after is its holder's own record"
        % me)
    return DONE


def _removed(path):
    for one in (path, path + "-journal", path + "-wal", path + "-shm"):
        if os.path.lexists(one):
            os.unlink(one)


# --- destroy (decision 7; B-5 a to d) --------------------------------------------------------------------------------

def _since(at, now_):
    return web.seconds(now_) - web.seconds(at)


def destroy(url, suffix, undone, say=print, keys=None):
    me = "raqib2 server store-destroy"
    s = _opened(url, keys, me, say)
    if s is None:
        return REFUSED
    try:
        row = _row(s, suffix, me, say, (store.DETACHED,))
        if row is None:
            return REFUSED
        tenant, now_ = row["tenant"], web.now()
        if _since(row["why"], now_) < LET_GO:
            say("%s: REFUSED: it was detached at %s: a console that runs lets go of its store at its timer's next pass, "
                "so it is destroyed %d seconds after its detach at the earliest; nothing was changed" % (
                    me, row["why"], LET_GO))
            return REFUSED
        kept = s.customer_key(tenant)
        if kept is not None and keys is None:
            say("%s: REFUSED: the directory keeps its key's identifier: give --keys DIR, so that its key is deleted "
                "with it; nothing was changed" % me)
            return REFUSED
        where = s.where(row)
        kind = store.kind(where)
        key_path = os.path.join(keys, tenant + web.KEY_SUFFIX) if keys is not None else None
        what = "its store (%s)%s" % ("its folder of the stores" if kind == "sqlite" else "its tables in its database",
                                     " and its key" if key_path and os.path.lexists(key_path) else "")
        if not undone:
            say("%s: it would delete %s of the customer %s; nothing was changed. It cannot be undone: give %s" % (
                me, what, row["suffix"], "--cannot-be-undone"))
            for said in (DELETED, KEY_SAID, WHOLE_SAID):
                say("%s: %s" % (me, said))
            return REFUSED
        at, who = web.now(), who_at_machine()
        _line(s, row, words.record_act_destroyed(who), at, say, me)   # before its store leaves, where it can be
        _installation_line(s, words.record_destroyed(who, at, row["suffix"], tenant, kind, what, __version__), at)
        if kind == "sqlite":
            folder = os.path.dirname(store._url(where).database)
            _removed(os.path.join(folder, store.STORE_FILE))
            try:
                os.rmdir(folder)
            except FileNotFoundError:
                pass
            except OSError:
                say("%s: its folder holds files the product did not write: the folder is left, the store's file is "
                    "deleted" % me)
        else:
            try:
                store.customer_dropped(where, tenant)
            except store.Empty:
                pass
        if key_path is not None and os.path.lexists(key_path):
            os.unlink(key_path)
        if not s.destroyed(tenant, at):
            say("%s: FAILED: its row could not be kept as destroyed (its state changed): run it again" % me)
            return FAILED
    except (store.StoreError, OSError) as exc:
        say("%s: FAILED: %s; what was deleted is said in the installation's record; run it again to finish it" % (
            me, exc if isinstance(exc, store.StoreError) else type(exc).__name__))
        return FAILED
    finally:
        s.close()
    say("%s: the customer %s is destroyed: %s deleted; its row kept as destroyed, with the day %s and no other data - "
        "its name and suffix free again" % (me, row["suffix"], what, at[:10]))
    if kind != "sqlite":
        say("%s: its database itself is dropped at the machine (the console's role holds no right to drop a database: "
            "ADR-0023, ruled B), or its cluster where it was a cluster of its own" % me)
    for said in (DELETED, KEY_SAID, WHOLE_SAID):
        say("%s: %s" % (me, said))
    say("%s: not done: no backup is touched, and every backup made before - of its store, of the key folder, of the "
        "whole state - still holds it" % me)
    return DONE


# --- the key's command (E-5) ------------------------------------------------------------------------------------------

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
    """E-5: the customer's key as held - ("none", None): no file; ("good", its Fernet); ("bad", why) - read, never
    printed."""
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


def customer_key(url, suffix, keys, reseal_from=None, clear=False, undone=False, say=print):
    me = "raqib2 server customer-key"
    if keys is None:
        say("%s: REFUSED: --keys DIR, the installation's key folder; nothing was changed" % me)
        return REFUSED
    if (reseal_from is None) == (not clear):
        say("%s: REFUSED: --reseal-from FILE or --clear, one of them; nothing was changed" % me)
        return REFUSED
    given = None
    if reseal_from is not None:
        try:
            given = Fernet(web.factor_key_read(reseal_from))
        except ValueError as exc:
            say("%s: REFUSED: --reseal-from: %s; nothing was changed" % (me, exc))
            return REFUSED
    s = _opened(url, keys, me, say)
    if s is None:
        return REFUSED
    try:
        row = _row(s, suffix, me, say, (store.SERVING, store.NOT_SERVED, store.DETACHED))
        if row is None:
            return REFUSED
        tenant = row["tenant"]
        if not any(f["tenant"] == tenant and f["kind"] == store.KEY_KIND for f in s.installation_findings(
                limit=store.BATCH_MOST)):
            say("%s: REFUSED: the customer %s has no open finding of its key: nothing is to be mended; nothing was "
                "changed" % (me, row["suffix"]))
            return REFUSED
        state, held = _key_held(s, tenant, keys)
        if state == "bad":
            say("%s: REFUSED: %s - the command never deletes nor writes over a key file: put back the right one, or "
                "move this one aside at the machine; nothing was changed" % (me, held))
            return REFUSED
        try:
            own = s.act_store(row)
        except store.StoreError as exc:
            say("%s: REFUSED: its store cannot be read: %s; nothing was changed" % (me, exc))
            return REFUSED
        try:
            return _key_mended(s, own, row, keys, given, clear, undone, state, held, me, say)
        finally:
            own.close()
    except store.StoreError as exc:
        say("%s: FAILED: %s" % (me, exc))
        return FAILED
    finally:
        s.close()


def _key_mended(s, own, row, keys, given, clear, undone, state, held, me, say):
    tenant, suffix = row["tenant"], row["suffix"]
    mine = held[0] if state == "good" else None
    fields = own.sealed_fields(tenant)
    unopened = [f for f in fields if _opens(mine, f["value"], tenant) is None]
    say("%s: the customer %s holds %d sealed fields; its key %s; not opened by it: %s" % (
        me, suffix, len(fields), "reads well" if mine is not None else "is not there (a new one is made)",
        _kinds(_counted(unopened))))
    if given is not None:
        plains = {id(f): _opens(given, f["value"], tenant) for f in unopened}
        taken = [f for f in unopened if plains[id(f)] is not None]
        if unopened and not taken:
            say("%s: REFUSED: the key given opens none of the %d fields not opened: it is not the key they were sealed "
                "with; nothing was changed" % (me, len(unopened)))
            return REFUSED
    elif not undone:
        say("%s: it would set empty %s - second factors enrolled again, the output's token and the client secret given "
            "again, every session of an account whose factor is cleared ended; nothing was changed. It cannot be "
            "undone: give --cannot-be-undone" % (me, _kinds(_counted(unopened))))
        return REFUSED
    at, who = web.now(), who_at_machine()
    made = mine is None
    if made:   # E-5: a new key made only where none is held; its identifier kept in place of the one before
        path = os.path.join(keys, tenant + web.KEY_SUFFIX)
        if not web.factor_key_make(path):
            say("%s: FAILED: a key file came to be there while the act ran; nothing was changed" % me)
            return FAILED
        data = web.factor_key_read(path)
        mine = Fernet(data)
        s.key_replace(tenant, web.key_id_of(data))
    elif held[2]:   # a key made before the directory kept identifiers: kept from here on
        s.customer_key_set(tenant, held[1])
    way = "resealed from a key given" if given is not None else "cleared"
    _installation_line(s, words.record_customer_act("its key's fields %s%s" % (way, ", a new key made" if made else ""),
                                                    suffix, tenant, who), at)
    if given is not None:
        changes = [{"table": f["table"], "key": f["key"], "field": f["field"], "old": f["value"],
                    "new": mine.encrypt(plains[id(f)]).decode("ascii")} for f in taken]
    else:
        changes = [{"table": f["table"], "key": f["key"], "field": f["field"], "old": f["value"], "new": None}
                   for f in unopened]
    try:
        done = own.sealed_put(tenant, changes, at, (ACT_WHO, words.record_act_key(way, who, _kinds(_counted(
            taken if given is not None else unopened)))))
    except store.BreakGlass as exc:
        say("%s: REFUSED: %s - turn its single sign-on off first (raqib2 server sso-off); the key is %s" % (
            me, exc, "made" if made else "kept"))
        return REFUSED
    after = own.sealed_fields(tenant)
    if given is not None:   # compared as the split compares: each field opened, the new by its own key
        wanted = {(c["table"], c["key"], c["field"]): plains[id(f)] for c, f in zip(changes, taken)}
        got = {(f["table"], f["key"], f["field"]): _opens(mine, f["value"], tenant) for f in after}
        if any(got.get(k) != v for k, v in wanted.items()):
            say("%s: FAILED: a field resealed does not open to what it held; the finding stays open" % me)
            return FAILED
    left = [f for f in after if _opens(mine, f["value"], tenant) is None]
    if left:
        s.finding(store.KEY_KIND, tenant, words.counted_why("key unopened", _counted(left)), web.now())
        say("%s: %d fields changed (%s); still not opened by its key: %s - the finding stays open" % (
            me, done, way, _kinds(_counted(left))))
        return FAILED
    if s.finding_ended(tenant, store.KEY_KIND, web.now()) is not None:
        _installation_line(s, words.record_key_well(suffix), web.now())
    say("%s: %d fields changed (%s); read again, every sealed field of %s opens by its own key: its finding is ended" % (
        me, done, way, suffix))
    say("%s: not done: the key's file is never printed nor read from a page; %s" % (
        me, "second factors cleared are enrolled again at their next sign-in, and the output's token and the client "
            "secret are given again on their pages" if given is None else "nothing was cleared"))
    return DONE


def manifest_of(path):
    """The manifest written beside an export's file, read back (the tests', and an administrator's check)."""
    with open(path + MANIFEST_END, "r", encoding="ascii") as handle:
        return json.load(handle)
