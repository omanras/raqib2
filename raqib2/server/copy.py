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

from raqib2 import verify
from raqib2.server import store, web, words

AGREE, DIFFER, REFUSED = 0, 1, 2
COPY_WHO = "the copy"   # ADR-0021 A-15: who the record says ended a collection in hand


def copy(source_url, target_url, say=print, batch=store.BATCH, untested=False):
    """Copy the store at source_url into the empty database at target_url; returns the exit (AGREE, DIFFER,
    REFUSED). say: where each line is said. untested: copy into a kind outside store.SUPPORTED."""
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
        try:
            target = store.open_empty(target_url)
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
            refused = store.statistics(target_url)
            say("copy: %s" % ("the target was asked to read its statistics" if refused is None else refused))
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
