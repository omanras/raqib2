"""raqib2 db copy --from URL --to URL [--untested] (ADR-0002, decision 4, with Amendment A-4).

It copies an installation's store into an empty database: table by table in a fixed order (store.ORDER: accounts
with their tenant; the counts of the agents' runs, their chain values and the heads of the engine's runs, so that
an agent is answered its true count and nothing counted is counted again - ADR-0009 C-1; the five things read from
each kept line, as held, compared by count as the lines are - ADR-0016 decision 1; not sessions, sign-in
attempts or a first-run code, and it says so in a line - ADR-0003 A-4), in bounded batches. The source must be still, and the copy says so at its start; it never writes to the source
(store.open_source). The target is marked as being copied into from its making (store.open_empty), so that no
other opening takes it, and the mark is taken away only at an end that agrees (store.copied).

At its end it reads the source's tenants again and, tenant by tenant, compares every row of the small tables
(store.SMALL) whole, the count of the large one, each run's head worked out again from the bytes the target
holds, and the record's own check run on the target; "agree" means those, and is said as those. A target of a
kind outside store.SUPPORTED is copied into only when asked for by --untested, and is then said as written for
and NOT tested. It ends 0 where all agree; 1 where one does not; 2 where it was refused or failed, wherever the
failure fell, with what the target then holds.

It serves the provider, not a tenant: what it says is counts and words, never a tenant's data (rule 11), and
never a URL (which may hold a password): only the kinds of the two databases.
"""

import json
import os
import secrets

from cryptography.fernet import Fernet, InvalidToken

from raqib2 import verify
from raqib2.server import store, web, words

AGREE, DIFFER, REFUSED = 0, 1, 2
COPY_WHO = "the copy"   # ADR-0021 A-15: who the record says ended a collection in hand


def copy(source_url, target_url, say=print, batch=store.BATCH, untested=False, places=None):
    """Copy the installation at source_url into the empty database at target_url; returns the exit (AGREE, DIFFER,
    REFUSED). say: where each line is said. untested: copy into a kind outside store.SUPPORTED. ADR-0023: the
    directory and each customer's store - on SQLite each made beside the target's directory; else each in the empty
    database places names for its suffix (made beforehand at the machine, ruled B)."""
    if isinstance(batch, bool) or not isinstance(batch, int) or not 1 <= batch <= store.BATCH_MOST:
        say("copy: REFUSED: a batch is 1 to %d rows" % store.BATCH_MOST)
        return REFUSED
    say("copy: the source must be still: nothing may write to it from the copy's start to its end")
    try:
        kind = store.kind(target_url)
    except store.StoreError as exc:
        say("copy: REFUSED: the target: %s" % exc)
        return REFUSED
    if kind not in store.SUPPORTED:
        if not untested:
            say("copy: REFUSED: the target is a database of the kind %s, which is written for and NOT tested; it is "
                "copied into only with --untested" % kind)
            return REFUSED
        say("copy: the target is a database of the kind %s: written for and NOT tested" % kind)
    try:
        source = store.open_source(source_url)
    except store.StoreError as exc:
        say("copy: REFUSED: the source: %s" % exc)
        return REFUSED
    try:
        removed = source.removed() if hasattr(source, "removed") else {}
        if store.DETACHED in removed.values():   # ADR-0023 decision 7: a detached store is not read through the router
            say("copy: REFUSED: %d customers are detached: each is attached again, or exported and destroyed, before "
                "a copy (nothing of one is carried half); nothing was written" % sum(
                    1 for v in removed.values() if v == store.DETACHED))
            return REFUSED
        if removed:
            say("copy: %d customers destroyed: their rows, the day alone, are not carried" % len(removed))
        try:
            target = store.open_empty(target_url, made=(lambda tenant, suffix: (places or {}).get(suffix)) if places
                                      else None)
        except store.StoreError as exc:
            say("copy: REFUSED: the target: %s" % exc)
            return REFUSED
        try:
            entered = source.copy_entered()   # C-4: who was in which customer when the copy was taken
            got = _copy(source, target, say, batch)
        except Exception as exc:
            words = str(exc) if isinstance(exc, store.StoreError) else "a fault of the kind %s" % type(exc).__name__
            say("copy: FAILED: %s; the target holds what was put before it and stays marked as being copied: no "
                "opening takes it (exit %d)" % (words, REFUSED))
            return REFUSED
        finally:
            target.close()
        if got == AGREE and entered:
            _leavings(target_url, entered, say)
        if got == AGREE:   # ADR-0020 A-11 (Q-13): the putting-in ends by asking the target to read its statistics
            refused = [r for r in (store.statistics(url) for url in [target_url] + [
                r["url"] for r in store.directory_stores(target_url)]) if r is not None]   # ADR-0023: each store's
            for said in refused or ["the target was asked to read its statistics"]:
                say("copy: %s" % said)
        return got
    finally:
        source.close()


def _leavings(target_url, entered, say):
    """ADR-0008 C-4: arriving, the copy writes the leaving of each session entered when it was taken in that
    customer's own record, saying that the store was copied while the operator was entered."""
    at = web.now()
    with store.open(target_url) as arrived:
        for e in entered:
            arrived.record_add(e["tenant"], words.operator_who(e["operator"]),
                               words.record_left_copied(e["operator"], e["role"]), at)
    say("copy: %d sessions of the provider's operators were entered in a customer when the copy was taken; each one's "
        "leaving is written in that customer's record on the target (ADR-0008 C-4)" % len(entered))


def _copy(source, target, say, batch):
    say("copy: from a database of the kind %s to one of the kind %s; tables in this order: %s; batches of at "
        "most %d rows" % (source.kind, target.kind, ", ".join(store.ORDER), batch))
    say("copy: not copied: %s (ADR-0003 A-4): the copy's people sign in anew, and no first run is open in it. "
        "Copied with each endpoint: the counts of its agent's runs, their chain values and the heads of its engine's "
        "runs (ADR-0009 C-1): each agent is answered its true count, and no line counted is counted again"
        % ", ".join(store.NOT_COPIED))
    say("copy: every reading token is carried ended and without its digest (ADR-0020 decision 19): no token opens "
        "the copy, its name and id kept so that the record's lines still name it; a token is made anew there")
    say("copy: collections, their lines and the marks of runs' folds are carried whole; a collection still in hand "
        "arrives ended by the copy, not answered, so that two stores never take one answer (ADR-0021 decision 16)")
    say("copy: single sign-on - each organisation's setting with its secret sealed, its role table, the provider's "
        "allowance and the accounts' ways and bindings - is carried and arrives off, its addresses to be confirmed "
        "anew (the copy's console may stand at another address than the one registered at the provider); a "
        "break-glass administrator turns it on again. Its pending starts, fresh marks and keys are not carried "
        "(ADR-0022 decision 21)")
    at = web.now()
    tenants = source.provider_tenants()
    copied, ended = {}, []
    for table in store.ORDER:
        copied[table] = 0
        for tenant in tenants:
            after = None
            while True:
                rows = source.copy_rows(tenant, table, after=after, limit=batch)
                if not rows:
                    break
                put = [_ended(table, row, at) for row in rows]
                ended += [(tenant, new) for row, new in zip(rows, put) if table == "collections" and row is not new]
                copied[table] += target.copy_put(tenant, table, put)
                after = _after(table, rows[-1])
                if len(rows) < batch:
                    break
    for table in store.OWN:   # ADR-0008: the installation's own tables (its provider, its operators), once
        copied[table], after = 0, None
        while True:
            rows = source.copy_own_rows(table, after=after, limit=batch)
            if not rows:
                break
            copied[table] += target.copy_own_put(table, [_carried(table, row) for row in rows])
            after = rows[-1][store.OWN_TABLES[table][1]]
            if len(rows) < batch:
                break
    if hasattr(source, "customer_key"):   # ADR-0023 A-9: each customer's key's identifier carried with its row
        for tenant in tenants:
            kept = source.customer_key(tenant)
            if kept is not None:
                target.customer_key_set(tenant, kept)
    return _compare(source, target, tenants, copied, say, batch, ended, at)


def _carried(table, row):
    """ADR-0008 A-9: the provider's first operator's code is not carried while it is open - a first-run code is in
    no copy (ADR-0003 A-4): the row arrives with its code void."""
    if table == "provider" and row["used"] is None:
        return dict(row, digest="0" * 64, used=row["made"])
    return row


def _ended(table, row, at):
    """ADR-0020 decision 19: a reading token arrives ended - at the copy's start where it was not - and without its
    digest; no token opens a copy. ADR-0021 decision 16: a collection in hand arrives ended by the copy, not answered,
    so that two stores never take one answer."""
    if table == "collections" and row["state"] in store.COLLECT_OPEN:
        said = json.loads(row["said"]) + [{"word": "copy"}, {"word": "alarms unchecked", "why": ["stopped"]}]
        proof = verify.proof_word([w.get("word") for w in said if isinstance(w, dict)], row["given_from"], 0,
                                  row["place_to"], None, None)   # ADR-0022 A-20 (G-9): the one rule of proof
        return dict(row, state=store.COLLECT_PART if row["lines"] or row["backlog_lines"] else store.COLLECT_NONE,
                    said=json.dumps(said, sort_keys=True), proof=proof, ended=at)
    if table != "read_tokens":
        return row
    if row["ended"] is not None:
        return dict(row, digest=None)
    return dict(row, digest=None, ended=at, ender=None, end_how=store.READ_BY_COPY)


def _own_rows(s, table, batch):
    """Every row of one of the installation's own tables, read in batches (as the copy carries them)."""
    rows, after = [], None
    while True:
        got = [_carried(table, row) for row in s.copy_own_rows(table, after=after, limit=batch)]
        rows += got
        if len(got) < batch:
            return rows
        after = got[-1][store.OWN_TABLES[table][1]]


def _after(table, row):
    """The key of a row of one of store.ORDER's tables (store.KEYS), as copy_rows() takes it back as after."""
    key = store.KEYS[table]
    return tuple(row[k] for k in key) if isinstance(key, tuple) else row[key]


def _code_open(code):
    return code is not None and code["used"] is None and code["withdrawn"] is None


def _arrived(table, rows):
    """ADR-0011 A-7: an output arrives off, its marks at the copy's now: compared but for those. ADR-0019: its form's
    row too - the record's mark at the copy's now, and no change waiting to be told."""
    if table == "output_form":
        return [{k: v for k, v in row.items() if k not in ("record_mark", "told", "told_seq")} for row in rows]
    if table == "read_tokens":   # ADR-0020 decision 19: ended, without its digest
        return [{k: v for k, v in row.items() if k not in ("digest", "ended", "ender", "end_how")} for row in rows]
    if table == "collections":   # ADR-0021 decision 16: one in hand arrives ended by the copy
        return [{k: v for k, v in row.items() if k not in ("state", "said", "proof", "ended")} for row in rows]
    if table == "sso":   # ADR-0022 decision 21: single sign-on arrives off, its addresses to be confirmed anew
        return [{k: v for k, v in row.items() if k not in ("enabled", "confirmed")} for row in rows]
    if table != "outputs":
        return rows
    return [{k: v for k, v in row.items() if k not in store.OUTPUT_ARRIVES and not k.endswith("_mark")}
            for row in rows]


def _same_rows(source, target, tenant, table, batch):
    """Every row of one small table of one tenant, read in batches from both and compared whole (an output but for
    what arrives off: ADR-0011 A-7)."""
    after = None
    while True:
        mine = source.copy_rows(tenant, table, after=after, limit=batch)
        theirs = target.copy_rows(tenant, table, after=after, limit=batch)
        if _arrived(table, mine) != _arrived(table, theirs) or any(r.get("enabled") for r in (
                theirs if table == "outputs" else [])) or any(r["digest"] is not None or r["ended"] is None for r in (
                theirs if table == "read_tokens" else [])) or any(r["state"] in store.COLLECT_OPEN for r in (
                theirs if table == "collections" else [])) or any(r["enabled"] or r["confirmed"] is not None for r in (
                theirs if table == "sso" else [])):
            return False
        if len(mine) < batch:
            return True
        after = _after(table, mine[-1])


def _compare(source, target, tenants, copied, say, batch, ended=(), at=None):
    agree = True
    again = source.provider_tenants()
    theirs = target.provider_tenants()
    if again != tenants or theirs != tenants:
        agree = False
        say("tenants: the source held %d at the start and holds %d now, the target %d: NOT THE SAME LIST - the source "
            "was not still" % (len(tenants), len(again), len(theirs)))
    for table in store.ORDER:
        held = sum(source.copy_count(tenant, table) for tenant in again)
        put = sum(target.copy_count(tenant, table) for tenant in theirs)
        if table in store.SMALL:
            whole = all(_same_rows(source, target, tenant, table, batch) for tenant in again)
            same = whole and held == put == copied[table]
            say("%s: %d rows copied; the source holds %d, the target %d; every row compared whole: %s" % (
                table, copied[table], held, put, "the same" if same else "NOT THE SAME"))
        else:
            same = held == put == copied[table]
            say("%s: %d rows copied; the source holds %d, the target %d; compared by count: %s" % (
                table, copied[table], held, put, "the same" if same else "NOT THE SAME"))
        agree = agree and same
    for table in store.OWN:
        mine, theirs_ = _own_rows(source, table, batch), _own_rows(target, table, batch)
        same = mine == theirs_ and len(mine) == copied[table]
        say("%s (the installation's own): %d rows copied; the source holds %d, the target %d; every row compared "
            "whole: %s" % (table, copied[table], len(mine), len(theirs_), "the same" if same else "NOT THE SAME"))
        agree = agree and same
    say("outputs: each arrives off, its marks at the copy's now - its record's too, and no change waits to be told - "
        "two consoles never send the same events; it is turned on again on the console that is to send (ADR-0011 "
        "A-7, ADR-0019)")
    runs = alike = 0
    for tenant in again:
        mine, other = source.copy_heads(tenant), target.copy_heads(tenant)
        for run in set(mine) | set(other):
            runs += 1
            alike += (run in mine and run in other and mine[run]["held"] == other[run]["worked"]
                      == other[run]["held"])
    agree = agree and alike == runs
    say("heads: %d runs; each run's head worked out again from the bytes the target holds is the source's: %d; "
        "not: %d" % (runs, alike, runs - alike))
    held = [r for r in source.copy_own_rows("provider")]
    if held and held[0]["used"] is None:
        say("the provider's first operator's code: open in the source, not carried; `raqib2 server operator-code` "
            "makes another on the target")
    waiting = [source.tenant(t)["suffix"] for t in again if _code_open(source.customer_code(t))]
    say("customers whose first administrator's code was open in the source arrive without it: %d%s" % (
        len(waiting), (" (%s); an operator makes each another on the master page" % ", ".join(waiting)) if waiting
        else ""))
    say("the server's own key that seals second factors is in no copy: the target's console is given the same "
        "file (raqib2 server run --factor-key), kept with the organisation's backups")
    own_whole = target.installation_record_check() == []
    agree = agree and own_whole
    say("the installation's own record: its own check run on the target finds it %s" % (
        "whole" if own_whole else "NOT WHOLE"))
    whole = sum(target.record_check(tenant) == [] for tenant in again)
    agree = agree and whole == len(again)
    say("the administrators' record: %d tenants; its own check run on the target finds it whole: %d; not whole: %d"
        % (len(again), whole, len(again) - whole))
    if agree:
        for tenant, row in ended:   # ADR-0021 A-15: a collection ended by the copy has its line in the record put in
            name = target.case(tenant, row["case_number"])["name"]
            target.record_add(tenant, COPY_WHO, words.record_collection("collection ended", name, dict(
                row, said=json.loads(row["said"]))), at)
        if ended:
            say("collections in hand ended by the copy, each its line in its organisation's record here: %d" % len(
                ended))
        store.copied(target)
        say("copy: every row of the small tables, the count of the large one, each run's head and each record's own "
            "check agree; the target's mark is taken away (exit %d)" % AGREE)
        return AGREE
    say("copy: NOT ALL AGREE; the target stays marked as being copied: no opening takes it (exit %d)" % DIFFER)
    return DIFFER


# --- ADR-0023 decisions 4 and 9: the split - every organisation of a store held before into a store of its own ------

SPLIT_NEW = store.SPLIT_SUFFIX    # on SQLite: the directory being made, beside the old store, until it agrees
BEFORE_SPLIT = ".before-split"     # and the old store's name once the directory takes its place
SPLIT_WHO = "the split"            # who a customer's record says wrote an entered operator's leaving


SEALED = {"accounts": ("factor_key", "factor_pending"), "outputs": ("token",), "sso": ("secret",)}   # A-10


class Sealers:
    """ADR-0023 A-10: the split's seals - the installation's factor key, which sealed every customer's fields before,
    and the installation's key folder, where each customer's own key is made (or read, where an earlier run made it)
    and its identifier kept in the new directory (A-9)."""

    def __init__(self, factor_key, keys):
        self.factor, self.keys = Fernet(factor_key), keys
        self.mine = {}   # tenant -> (its Fernet, its key's identifier)
        self.sealed, self.unopened = 0, 0

    def of(self, tenant):
        if tenant not in self.mine:
            data = web.key_in(self.keys, tenant + web.KEY_SUFFIX)
            self.mine[tenant] = (Fernet(data), web.key_id_of(data))
        return self.mine[tenant]

    def again(self, tenant, sealed):
        """The field sealed again under the customer's own key - the same words sealed, its owner its own; as it was
        where the factor key does not open it, or it is not of this customer (counted, said)."""
        try:
            plain = self.factor.decrypt(sealed.encode("ascii"))
            owner = json.loads(plain.decode("utf-8"))[0]
        except (InvalidToken, ValueError, UnicodeError, TypeError, IndexError, KeyError):
            owner = None
        if not isinstance(owner, list) or not owner or owner[0] != tenant:
            self.unopened += 1
            return sealed
        self.sealed += 1
        return self.of(tenant)[0].encrypt(plain).decode("ascii")

    def opened(self, tenant, sealed, mine):
        """A-10: what a field holds, opened - by the customer's own key (mine) or by the factor key - to be compared."""
        try:
            return (self.of(tenant)[0] if mine else self.factor).decrypt(sealed.encode("ascii")).decode("utf-8")
        except (InvalidToken, ValueError, UnicodeError):
            return ["not opened", sealed]


def _resealed(table, rows, tenant, sealers):
    if sealers is None or table not in SEALED:
        return rows
    return [dict(row, **{k: sealers.again(tenant, row[k]) for k in SEALED[table] if row.get(k)}) for row in rows]


def _opened(table, rows, tenant, sealers, mine):
    if sealers is None or table not in SEALED:
        return rows
    return [dict(row, **{k: sealers.opened(tenant, row[k], mine) for k in SEALED[table] if row.get(k)})
            for row in rows]


def _sealed_held(source, tenants, batch, factor_key=None):
    """A-10: how many of the customers' fields the store held before holds sealed; C-8: and how many the factor key
    given opens (None where none is given), and which customers hold fields it does not open, by table."""
    held, opened, unopened = 0, 0, {}
    sealer = Fernet(factor_key) if factor_key is not None else None
    for tenant in tenants:
        for table, names in SEALED.items():
            after = None
            while True:
                rows = source.copy_rows(tenant, table, after=after, limit=batch)
                for row in rows:
                    for k in names:
                        if not row.get(k):
                            continue
                        held += 1
                        if sealer is None:
                            continue
                        try:
                            sealer.decrypt(row[k].encode("ascii"))
                            opened += 1
                        except (InvalidToken, ValueError, UnicodeError):
                            unopened.setdefault(tenant, {}).setdefault(table, 0)
                            unopened[tenant][table] += 1
                if len(rows) < batch:
                    break
                after = _after(table, rows[-1])
    return held, (opened if sealer is not None else None), unopened


def split(url, say=print, undone=False, places=None, batch=store.BATCH, factor_key=None, keys=None):
    """Decision 4: with the console stopped, each organisation of the store held before at url moved into a store of
    its own - made empty and marked, its rows put as they were held (copy_put whole: ruled C), and compared as a copy is
    - one tenant at a time; the directory made last from the old store's own tables; the marks taken off only when all
    agree. The old store is not written or changed: on SQLite it is renamed BEFORE_SPLIT and the directory takes its
    name; on a database server it stays as it is, and the directory and each organisation's store are in the empty
    databases places names (directory, and each suffix). Any failure leaves the old store untouched and what was made
    marked, so that no opening takes it; run again, it removes what it marked and begins again. Returns AGREE, DIFFER
    or REFUSED. A-10: factor_key (the installation's factor key) and keys (its key folder): each customer's sealed
    fields sealed again under its own key, made there, and compared opened; where fields are sealed and either is not
    given, it is refused before anything is made. ADR-0028 decision 4: where the database fails, its own words are
    said beside the failure's (store.told): say is the terminal of the one who runs it, and what it is given is kept
    nowhere."""
    places = places or {}
    try:
        kind = store.kind(url)
    except store.StoreError as exc:
        say("REFUSED: %s" % exc)
        return REFUSED
    sqlite = kind == "sqlite"
    path = store._url(url).database if sqlite else None
    target_url = "sqlite:///" + path + SPLIT_NEW if sqlite else places.get("directory")
    if target_url is None:
        say("REFUSED: on a database server the directory's empty database is named on a line 'directory URL' of "
            "--stores-file, made beforehand at the machine (ADR-0023, ruled B); nothing was changed")
        return REFUSED
    if not undone:   # A-12: asked before anything is done - a finish among them
        say("nothing was changed. The split cannot be undone: raqib2 of the number before opens none of the new "
            "stores. The old store is kept as it is%s until ended by --end-before. To split it - or to finish a split "
            "that agreed - give --cannot-be-undone" % (" (renamed %s)" % (os.path.basename(path) + BEFORE_SPLIT)
                                                       if sqlite else ""))
        return REFUSED
    try:
        done = _split_finished(url, path, target_url, say)
        if done is not None:
            return done
        source = store.open_single(url)
    except store.StoreError as exc:
        say("REFUSED: %s; nothing was changed" % store.told(exc))
        return REFUSED
    try:
        try:
            tenants = source.provider_tenants()
            held = {t: source.tenant(t) for t in tenants}
            sealed, opened, unopened = _sealed_held(source, tenants, batch, factor_key)
        except store.StoreError as exc:   # ADR-0028 decision 4: a first read that failed is said, never a trace
            say("REFUSED: the store held before could not be read: %s; nothing was changed" % store.told(exc))
            return REFUSED
        if sealed and opened == 0:   # ADR-0023 C-8: a factor key that opens none of them - refused, nothing made
            say("REFUSED: the factor key given opens none of the %d sealed fields the store holds: it is not the key "
                "they were sealed with (ADR-0023 C-8); nothing was changed" % sealed)
            return REFUSED
        if sealed and (factor_key is None or keys is None):
            say("REFUSED: the store holds %d of its customers' fields sealed by the installation's factor key (second "
                "factors, outputs' tokens, single sign-on's secrets): the split seals each again under its customer's "
                "own key (ADR-0023 A-10) - give --factor-key FILE and --keys DIR, as the console's unit names them; "
                "nothing was changed" % sealed)
            return REFUSED
        sealers = Sealers(factor_key, keys) if sealed else None
        for tenant in sorted(unopened):   # C-8: the fields the factor key does not open, counted by kind
            say("%s: %s sealed by a key the factor key does not open: carried as they were, read as not set" % (
                held[tenant]["suffix"], ", ".join("%d of %s" % (n, t) for t, n in sorted(unopened[tenant].items()))))
        if not sqlite:
            missing = [held[t]["suffix"] for t in tenants if held[t]["suffix"] not in places]
            if missing:
                say("REFUSED: no database is named for %s on --stores-file (a line 'SUFFIX URL' each, made beforehand "
                    "at the machine); nothing was changed" % ", ".join(missing))
                return REFUSED
        say("the console must be stopped: nothing may write to the store from the split's start to its end")
        say("%d organisations, each moved into a store of its own: %s" % (len(tenants), ", ".join(
            held[t]["suffix"] for t in tenants) or "none"))
        try:
            _split_leftovers(path, target_url, [] if sqlite else [places[held[t]["suffix"]] for t in tenants],
                             say, tenants)
            target = store.open_empty(target_url, made=(lambda tenant, suffix: places.get(suffix)) if not sqlite
                                      else None, mark=store.SPLIT_MARK)
        except (store.StoreError, OSError) as exc:
            say("REFUSED: %s; the old store is untouched" % (
                store.told(exc) if isinstance(exc, store.StoreError) else type(exc).__name__))
            return REFUSED
        try:
            got = _split_walk(source, target, tenants, held, say, batch, sealers, unopened)
            if got == AGREE and not store.still(source):   # A-11: read again before it agrees
                say("the store held before is not still (a journal beside it, or another session on it): nothing "
                    "agrees")
                got = DIFFER
            if got == AGREE:
                store.split_agreed(target)
        except Exception as exc:
            words_ = store.told(exc) if isinstance(exc, store.StoreError) else "a fault of the kind %s" % (
                type(exc).__name__)
            say("FAILED: %s; the old store is untouched, and what was made stays marked: no opening takes it - run "
                "again, it is removed by its mark and the split begins again (exit %d)" % (words_, REFUSED))
            return REFUSED
        finally:
            target.close()
    finally:
        source.close()
    if got != AGREE:
        say("NOT ALL AGREE; the old store is untouched, and what was made stays marked: no opening takes it (exit %d)"
            % DIFFER)
        return DIFFER
    return _split_finish_said(url, path, target_url, say)


NOT_YET = "%s holds no byte: a run stopped before its first write was kept, and it is made anew (ADR-0028 B-4)"
UNFINISHED = 5   # A-12: the split agreed and its finish did not end: run again (with its flag), it is finished


def _split_finish_said(url, path, target_url, say, renamed=False):
    """A-12: the finish, any fault of it caught and said in words, with the command's own ending."""
    try:
        return _split_finish(url, path, target_url, say, renamed=renamed)
    except (store.StoreError, OSError) as exc:
        say("the split agreed, and its finish did not end (%s): run it again, with its flag, to finish it; the old store "
            "is kept (exit %d)" % (store.told(exc) if isinstance(exc, store.StoreError) else type(exc).__name__,
                                   UNFINISHED))
        return UNFINISHED


def _split_finished(url, path, target_url, say):
    """A run again of a split that agreed and did not end its last acts: they are ended now. None where there is
    none."""
    if path is not None and store.directory_mark(url) == store.SPLIT_DONE:
        return _split_finish_said(url, path, url, say, renamed=True)
    place = store.named(target_url) if path is None else os.path.basename(path + SPLIT_NEW)
    if store._naming(place, lambda: store.directory_mark(target_url)) == store.SPLIT_DONE:   # B-4: named
        say("an earlier run agreed and did not end: its last acts are ended now")
        return _split_finish_said(url, path, target_url, say)
    return None


def _left_of(url, place):
    """ADR-0028 B-4: what a split's run left at url (store.split_leftover), a refusal naming the file or the
    database (place)."""
    return store._naming(place, lambda: store.split_leftover(url))


def _split_leftovers(path, target_url, store_urls, say, tenants=()):
    """What an earlier run of the split left, removed by its own mark (store.SPLIT_MARK) - on SQLite its files and
    folders, on a database server the tables of its own in each database named; anything else is refused, and
    named (ADR-0028 B-4), before anything is made. A file of no byte at a place the split takes is one not yet
    made - never a link, never a file that holds a byte - and it is said."""
    removed, untouched = 0, "%s is there and is no split's: not touched"
    if path is not None:
        before = path + BEFORE_SPLIT
        if os.path.lexists(before):
            if os.path.exists(path) and os.path.samefile(before, path):
                os.unlink(before)   # the second name the split gave the old store, and nothing else
                removed += 1
            else:
                raise store.StoreError("an old store is kept already beside it (%s): a split ended before; end it by "
                                       "--end-before first" % os.path.basename(before))
        new, made = path + SPLIT_NEW, os.path.basename(path + SPLIT_NEW)
        if os.path.islink(new):
            raise store.StoreError(untouched % made)
        if _left_of(target_url, made) == "directory":
            _removed_files(new)
            removed += 1
        elif store._no_byte(new):
            os.unlink(new)
            say(NOT_YET % made)
        elif os.path.lexists(new):
            raise store.StoreError(untouched % made)
        base = store.stores_folder(path)
        for name in sorted(os.listdir(base))[:store.BATCH_MOST] if os.path.isdir(base) else []:
            folder = os.path.join(base, name)
            file_ = os.path.join(folder, store.STORE_FILE)
            place = "%s/%s/%s" % (os.path.basename(base), name, store.STORE_FILE)
            if not store.TENANT_ID.match(name):
                continue
            if name in tenants and os.path.islink(file_):
                raise store.StoreError(untouched % place)
            if _left_of("sqlite:///" + file_, place) == "store":
                _removed_files(file_)
                if not os.listdir(folder):
                    os.rmdir(folder)
                removed += 1
            elif name in tenants and store._no_byte(file_):
                os.unlink(file_)
                say(NOT_YET % place)
            elif name in tenants and os.path.lexists(file_):
                raise store.StoreError(untouched % place)
    else:
        for url in [target_url] + store_urls:
            if _left_of(url, store.named(url)) is not None:
                store.split_leftover_dropped(url)
                removed += 1
    if removed:
        say("what an earlier run of the split left, by its own mark, is removed: %d" % removed)


def _removed_files(file_):
    for name in (file_, file_ + "-journal"):
        if os.path.lexists(name):
            os.unlink(name)


def _split_walk(source, target, tenants, held, say, batch, sealers=None, unopened=None):
    """Decision 4: one tenant at a time - its store made, every row put as held (A-10: its sealed fields sealed again
    under its own key), then compared as a copy compares (the sealed fields opened); then the directory's own tables;
    the entered sessions' leavings."""
    agree = True
    for tenant in tenants:
        counted = {}
        for table in store.SPLIT_ORDER:
            counted[table], after = 0, None
            while True:
                rows = source.copy_rows(tenant, table, after=after, limit=batch)
                if not rows:
                    break
                counted[table] += target.copy_put(tenant, table, _resealed(table, rows, tenant, sealers), whole=True)
                after = _after(table, rows[-1])
                if len(rows) < batch:
                    break
        if sealers is not None and tenant in sealers.mine:   # A-9: its key's identifier, kept from its making
            target.customer_key_set(tenant, sealers.mine[tenant][1])
        if unopened and tenant in unopened:   # C-8: a finding of the installation for each such customer
            target.finding(store.KEY_KIND, tenant, words.counted_why("sealed unopened", {   # D-5: counted by kind
                {"accounts": "f", "outputs": "o", "sso": "s"}[t]: n for t, n in unopened[tenant].items()}), web.now())
        same = _split_same(source, target, tenant, counted, batch, sealers)
        say("%s: %s" % (held[tenant]["suffix"], "every row of the small tables compared whole, the count of the large "
                        "ones, each run's head and the record's own check: the same" if same else "NOT THE SAME"))
        agree = agree and same
    at = web.now()
    code = None
    for table in store.SPLIT_OWN:
        after, put = None, []
        while True:
            rows = source.copy_own_rows(table, after=after, limit=batch)
            put += rows
            if len(rows) < batch:
                break
            after = rows[-1][store.OWN_TABLES[table][1]]
        if table == "first_run":
            put, code = _codes_carried(put, at)
        for i in range(0, len(put), batch):
            target.copy_own_put(table, put[i:i + batch])
        same = _own_all(target, table, batch) == put
        say("%s (the installation's own): %d rows; compared whole: %s" % (table, len(put), "the same" if same else
                                                                         "NOT THE SAME"))
        agree = agree and same
    whole = target.installation_record_check() == []
    say("the installation's own record: its own check run on the new directory finds it %s" % (
        "whole" if whole else "NOT WHOLE"))
    agree = agree and whole and target.provider_tenants() == tenants
    if not agree:
        return DIFFER
    entered = source.copy_entered()
    for e in entered:   # ADR-0008 C-4: sessions are not carried; an operator entered is written as left
        target.record_add(e["tenant"], words.operator_who(e["operator"]), words.record_left_copied(e["operator"],
                                                                                                e["role"]), at)
    say("sessions are not carried: every person signs in again; %d operators entered in a customer have their leaving "
        "written in its record" % len(entered))
    say("carried live, in the same installation under the same keys: reading tokens, enrolment tokens, waiting "
        "collections, the outputs and single sign-on as they were (ADR-0023, ruled C)")
    if sealers is not None:
        say("%d of the customers' sealed fields sealed again, each under its own customer's key in the key folder, and "
            "compared opened (ADR-0023 A-10): the factor key opens none of them now; %d the factor key did not open "
            "are carried as they were and read as not set" % (sealers.sealed, sealers.unopened))
    if code is not None:
        say("the installation's own first-run code was open: it is not carried (its form names no organisation); the "
            "split prints the installation's new first-run code, which takes its place, shown once:")
        say(code)
    return AGREE


def _codes_carried(rows, at):
    """Decision 2: the first administrators' codes - taken and withdrawn ones carried as they were; an open one of a
    customer arrives withdrawn (an operator makes another, TENANT.CODE); the installation's own open one is made anew
    (its words returned, to be said once)."""
    out, said = [], None
    for row in rows:
        if row["used"] is not None or row["withdrawn"] is not None:
            out.append(row)
        elif row["first"]:
            secret = secrets.token_urlsafe(24)
            out.append(dict(row, digest=store.digest_of(secret), made=at))
            said = row["tenant"] + "." + secret
        else:
            out.append(dict(row, withdrawn=at))
    return out, said


def _own_all(s, table, batch):
    rows, after = [], None
    while True:
        got = s.copy_own_rows(table, after=after, limit=batch)
        rows += got
        if len(got) < batch:
            return rows
        after = got[-1][store.OWN_TABLES[table][1]]


def _split_same(source, target, tenant, counted, batch, sealers=None):
    """Decision 4: one tenant compared as a copy compares - the small tables whole (A-10: the sealed fields opened, the
    old by the factor key, the new by the customer's own), the large ones by count, each run's head worked out again
    from the bytes put, and the record's own check."""
    for table in store.SPLIT_ORDER:
        held, put = source.copy_count(tenant, table), target.copy_count(tenant, table)
        if not held == put == counted[table]:
            return False
        if table in store.SMALL or table in store.CARRIED or table in SEALED:
            after = None
            while True:
                mine = source.copy_rows(tenant, table, after=after, limit=batch)
                if _opened(table, mine, tenant, sealers, False) != _opened(table, target.copy_rows(
                        tenant, table, after=after, limit=batch), tenant, sealers, True):
                    return False
                if len(mine) < batch:
                    break
                after = _after(table, mine[-1])
    mine, other = source.copy_heads(tenant), target.copy_heads(tenant)
    if set(mine) != set(other) or any(mine[r]["held"] != other[r]["worked"] or other[r]["held"] != other[r]["worked"]
                                      for r in mine):
        return False
    return target.record_check(tenant) == []


def _split_finish(url, path, target_url, say, renamed=False):
    """Decision 4: the last acts, after all agree - on SQLite the old store given a second name (BEFORE_SPLIT) and the
    directory put in its place in one rename; then every mark taken off, each store's and the directory's."""
    if path is not None and not renamed:
        before = path + BEFORE_SPLIT
        if any(os.path.lexists(path + end) for end in ("-journal", "-wal")):
            say("REFUSED: the old store has a journal beside it: it is not still (is the console stopped?); what was "
                "made agrees and stays marked - run again once it is still")
            return REFUSED
        if not os.path.lexists(before):
            os.link(path, before)   # a second name of the old store's bytes, then the directory takes the first
        os.replace(path + SPLIT_NEW, path)
        target_url = url
    count = store.split_ended(target_url)
    say("every one agrees: %d stores and the directory, their marks taken away" % count)
    if path is not None:
        say("the old store is kept as it was, renamed %s, as the split's own backup, until it is ended by raqib2 server "
            "split-store --end-before --cannot-be-undone. Until then its bytes hold every organisation" % (
                os.path.basename(path) + BEFORE_SPLIT))
    else:
        say("the old store is left as it is, in the database given; the console is given the directory's URL "
            "(RAQIB2_DB). Until it is dropped at the machine its bytes hold every organisation")
    say("the console may start (exit %d)" % AGREE)
    return AGREE


def end_before(url, say=print, undone=False):
    """Decision 4: the old store the split kept, ended - on SQLite deleted, saying that the bytes of a deleted file stay
    on the device and in every backup made before until the device is sanitised; on a database server it is the
    administrator's to drop, and the words say so."""
    try:
        kind = store.kind(url)
    except store.StoreError as exc:
        say("REFUSED: %s" % exc)
        return REFUSED
    if kind != "sqlite":
        say("on a database server the old store is a database of its own; the console's role holds no right to drop a "
            "database (ADR-0023, ruled B): it is dropped at the machine. Its bytes stay on the device and in every "
            "backup made before, holding every organisation, until the device is sanitised; nothing was changed")
        return REFUSED
    path = store._url(url).database
    before = path + BEFORE_SPLIT
    try:
        store.held_form(url)
        if store.directory_mark(url) is not None or store.held_form(url)[0] != "directory":
            raise store.StoreError("the store at the URL is not a directory whose split ended")
        if not os.path.isfile(before) or os.path.islink(before) or store.held_form("sqlite:///" + before)[0] != "single":
            raise store.StoreError("no old store kept by a split is beside it")
    except store.StoreError as exc:   # ADR-0028 B-6: the database's words, as the rest of the command says them
        say("REFUSED: %s; nothing was changed" % store.told(exc))
        return REFUSED
    if not undone:
        say("it would delete %s, the old store the split kept; nothing was changed. To end it, give "
            "--cannot-be-undone" % os.path.basename(before))
        return REFUSED
    _removed_files(before)
    say("deleted: %s, the old store the split kept. The bytes of a deleted file stay on the device, and in every "
        "backup made before, holding every organisation, until the device is sanitised" % os.path.basename(before))
    return AGREE
