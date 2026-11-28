"""raqib2 db copy --from URL --to URL (ADR-0002, decision 4).

It copies an installation's store into an empty database of any supported kind: table by table in a fixed order
(store.ORDER: accounts with their tenant; not sessions, sign-in failures or a first-run code, and it says so in
a line - ADR-0003 A-4), in bounded batches; it never writes to the source (store.open_source) and refuses a target that
is not empty (store.open_empty). At the end it reads both and says, table by table, the rows copied and whether
each run's last chain value and each administrators' record's are the same in both. It ends 0 only where every
count and every chain agree; 1 where one does not; 2 where it was refused or failed.

It serves the provider, not a tenant: what it says is counts and the words same or not, never a tenant's data
(rule 11), and never a URL (which may hold a password): only the kinds of the two databases.
"""

from raqib2.server import store

AGREE, DIFFER, REFUSED = 0, 1, 2


def copy(source_url, target_url, say=print, batch=store.BATCH):
    """Copy the store at source_url into the empty database at target_url; returns the exit (AGREE, DIFFER,
    REFUSED). say: where each line is said."""
    if isinstance(batch, bool) or not isinstance(batch, int) or not 1 <= batch <= store.BATCH_MOST:
        say("copy: REFUSED: a batch is 1 to %d rows" % store.BATCH_MOST)
        return REFUSED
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
            return _copy(source, target, say, batch)
        finally:
            target.close()
    finally:
        source.close()


def _copy(source, target, say, batch):
    say("copy: from a database of the kind %s to one of the kind %s; tables in this order: %s; batches of at "
        "most %d rows" % (source.kind, target.kind, ", ".join(store.ORDER), batch))
    say("copy: not copied: %s (ADR-0003 A-4): the copy's people sign in anew, and no first run is open in it"
        % ", ".join(store.NOT_COPIED))
    tenants = source.provider_tenants()
    copied = {}
    table = None
    try:
        for table in store.ORDER:
            copied[table] = 0
            key = store.KEYS[table]
            for tenant in tenants:
                after = None
                while True:
                    rows = source.rows(tenant, table, after=after, limit=batch)
                    if not rows:
                        break
                    copied[table] += target.put_rows(tenant, table, rows)
                    after = rows[-1][key]
                    if len(rows) < batch:
                        break
    except store.StoreError as exc:
        say("copy: FAILED at the table %s: %s; the target holds what was put before it and is not empty now"
            % (table, exc))
        return REFUSED
    return _compare(source, target, tenants, copied, say)


def _compare(source, target, tenants, copied, say):
    agree = True
    try:
        theirs = target.provider_tenants()
        if theirs != tenants:
            agree = False
            say("tenants: the source holds %d, the target %d: NOT THE SAME LIST" % (len(tenants), len(theirs)))
        for table in store.ORDER:
            held = sum(source.count(tenant, table) for tenant in tenants)
            put = sum(target.count(tenant, table) for tenant in theirs)
            same = held == put == copied[table]
            agree = agree and same
            say("%s: %d rows copied; the source holds %d, the target %d: %s" % (
                table, copied[table], held, put, "the same" if same else "NOT THE SAME"))
        runs = alike = 0
        for tenant in tenants:
            mine, other = source.heads(tenant), target.heads(tenant)
            for run in set(mine) | set(other):
                runs += 1
                alike += mine.get(run) is not None and mine.get(run) == other.get(run)
        agree = agree and alike == runs
        say("chains: %d runs; the last chain value the same in both: %d; not the same: %d" % (
            runs, alike, runs - alike))
        records = sum(source.record_head(tenant) == target.record_head(tenant) for tenant in tenants)
        agree = agree and records == len(tenants)
        say("the administrators' record: %d tenants; its last chain value the same in both: %d; not the same: %d"
            % (len(tenants), records, len(tenants) - records))
    except store.StoreError as exc:
        say("copy: FAILED while reading both: %s" % exc)
        return REFUSED
    if agree:
        say("copy: every count and every chain agree (exit %d)" % AGREE)
        return AGREE
    say("copy: NOT EVERY COUNT AND CHAIN AGREE (exit %d)" % DIFFER)
    return DIFFER
