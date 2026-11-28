"""The server's store (ADR-0002): the only code of Raqib 2 that speaks to a database.

Decision 1: SQLAlchemy Core, column types every database has (integers, bounded text, long text, a time as
text in the engine's one written form, 2026-11-28T10:00:00.000Z), no feature of one product and no SQL written
by hand. The database is named by one URL.

Decision 3: every table carries its tenant; every public method that reads or writes takes the tenant first and
has no form without it. The one exception is provider_tenants(), the provider's own list of tenants.

Decision 5: one table holds the schema's version. open() refuses a schema newer than VERSION and moves an older
one forward step by step (STEPS: version -> a function of a connection, written on Core as decision 1 says).

Decision 6: tenants; endpoints; events as the engine wrote them, taken once, with the server's time of receipt
beside the line and never in it (T-21), and a line that does not continue its run's chain kept and marked as a
break (T-4); the administrators' record, chained as events are, added to and never changed.

The chain is the engine's: a run is its host and its run word (watch.host, watch.run) within the endpoint that
sent it; a line continues its run where raqib.event.chains(), given the run's last line held and the line,
finds no problem at the line - its prev is the word "first" on the run's first line, else raqib.event.digest()
of the run's line before it. Times are passed in; no method reads a clock. No message of this module holds a
value of another tenant: a database's own error text (which holds values) is never passed on.
"""

import functools
import json
import os
import re
import secrets

from sqlalchemy import (BigInteger, Column, Index, Integer, MetaData, PrimaryKeyConstraint, String, Table, Text,
                        UniqueConstraint, and_, create_engine, func, insert, inspect, select, update)
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, IntegrityError, NoSuchModuleError, SQLAlchemyError

from raqib import event

VERSION = 1           # decision 5: the schema this store makes and works on
STEPS = {}            # decision 5: {version: step(connection)} moving a schema of that version to the next
BATCH = 500           # decision 4: the rows of one batch, unless the caller bounds it lower
BATCH_MOST = 10000    # no read returns more rows than this at once
SUPPORTED = ("sqlite", "postgresql")                    # decision 2: the whole suite ran green on a real server
WRITTEN_FOR = ("mysql", "mariadb", "mssql", "oracle")   # decision 2: written for and NOT tested
ORDER = ("tenants", "endpoints", "events", "record")    # decision 4: the fixed order of a copy
KEYS = {"tenants": "tenant", "endpoints": "name", "events": "seq", "record": "seq"}   # a table's key in its tenant

TENANT_ID = re.compile(r"[0-9a-f]{32}\Z")   # a tenant's id: random, so it says nothing of how many (T-6)
NAME, WORD, TIME, DIGEST = 200, 64, 24, 64   # the bounds of the bounded texts
BIGGEST = 2 ** 63 - 1
NOT_AN_EVENT = "not an event"   # a break's word for a line that is no event of a run (kept, T-4)

metadata = MetaData()

SCHEMA = Table(
    "raqib2_schema", metadata,
    Column("version", Integer, nullable=False))

TENANTS = Table(
    "raqib2_tenants", metadata,
    Column("tenant", String(32), nullable=False),
    Column("name", String(NAME), nullable=False),
    Column("made", String(TIME), nullable=False),
    PrimaryKeyConstraint("tenant", name="raqib2_tenants_pk"))

ENDPOINTS = Table(
    "raqib2_endpoints", metadata,
    Column("tenant", String(32), nullable=False),
    Column("name", String(NAME), nullable=False),        # the name it gave
    Column("engine", String(WORD), nullable=False),      # the engine's version
    Column("policy", String(WORD), nullable=False),      # the policy's version
    Column("heard", String(TIME), nullable=False),       # when the server last heard it, by the server's clock
    Column("blind", Text, nullable=False),               # what it cannot see: a JSON list of texts
    PrimaryKeyConstraint("tenant", "name", name="raqib2_endpoints_pk"))

EVENTS = Table(
    "raqib2_events", metadata,
    Column("tenant", String(32), nullable=False),
    Column("seq", BigInteger, nullable=False, autoincrement=False),   # the order of receipt, within the tenant
    Column("endpoint", String(NAME), nullable=False),    # the endpoint that brought it, never what it says
    Column("host", String(NAME)),                        # watch.host (None: no event of a run)
    Column("run", String(NAME)),                         # watch.run
    Column("n", BigInteger),                             # its number in the run
    Column("digest", String(DIGEST), nullable=False),    # raqib.event.digest of the line
    Column("prev", String(DIGEST)),                      # the line's own prev, where it is a text that fits
    Column("after", String(DIGEST)),                     # the digest of the run's last line held when it came
    Column("broken", String(WORD)),                      # None: it continues its run; else the break's word
    Column("line", Text, nullable=False),                # the line whole, as the engine wrote it
    Column("received", String(TIME), nullable=False),    # the server's time of receipt, beside the line
    PrimaryKeyConstraint("tenant", "seq", name="raqib2_events_pk"),
    UniqueConstraint("tenant", "endpoint", "digest", name="raqib2_events_once"),
    Index("raqib2_events_run", "tenant", "endpoint", "host", "run", "seq"))

RECORD = Table(
    "raqib2_record", metadata,
    Column("tenant", String(32), nullable=False),
    Column("seq", BigInteger, nullable=False, autoincrement=False),
    Column("at", String(TIME), nullable=False),
    Column("who", String(NAME), nullable=False),
    Column("what", Text, nullable=False),
    Column("prev", String(DIGEST), nullable=False),
    Column("digest", String(DIGEST), nullable=False),
    Column("line", Text, nullable=False),                # the entry's one line, chained as events are
    PrimaryKeyConstraint("tenant", "seq", name="raqib2_record_pk"))

TABLES = {"tenants": TENANTS, "endpoints": ENDPOINTS, "events": EVENTS, "record": RECORD}


class StoreError(Exception):
    """A refusal or a failure of the store, in words that hold no value of another tenant."""


class Unknown(StoreError):
    """What was asked for is not the tenant's own (or is not there): the two are one answer."""


def new_tenant_id():
    """A new tenant's id: 32 random hexadecimal digits, which say nothing of how many tenants there are."""
    return secrets.token_hex(16)


def kind(url):
    """The kind of database a URL names (sqlite, postgresql, ...), or StoreError where it names none."""
    return _url(url).get_backend_name()


# --- opening ---------------------------------------------------------------------------------------------------

def open(url):
    """The store at url: its schema made where the database holds none, moved forward where older (decision 5)."""
    engine = _engine(url)
    try:
        version = _schema(engine, make=True)
    except BaseException:
        engine.dispose()
        raise
    return Store(engine, version)


def open_source(url):
    """The store at url opened to be read (a copy's source, decision 4): it makes nothing, moves nothing forward,
    creates no file, and every method that writes refuses before it reaches the database."""
    parsed = _url(url)
    if parsed.get_backend_name() == "sqlite" and parsed.database not in (None, "", ":memory:") and not (
            os.path.exists(parsed.database)):
        raise StoreError("no database is at the source (a SQLite file that is not there is not made)")
    engine = _engine(url)
    try:
        version = _schema(engine, make=False)
    except BaseException:
        engine.dispose()
        raise
    return Store(engine, version, read_only=True)


def open_empty(url):
    """The store at url, made in a database that holds no table at all (a copy's target, decision 4); it is the
    only store that may put rows as they were (put_rows). A database that holds any table is refused."""
    engine = _engine(url)
    try:
        held = _guard(lambda: inspect(engine).get_table_names())
        if held:
            raise StoreError("the target is not empty: it holds %d table(s); nothing was written" % len(held))
        version = _schema(engine, make=True)
    except BaseException:
        engine.dispose()
        raise
    return Store(engine, version, copying=True)


def drop(url):
    """Drop the store's own tables, and nothing else, from the database at url: how the tests leave a database
    they were given as they found it. The server and the copy never call it."""
    engine = _engine(url)
    try:
        _guard(lambda: metadata.drop_all(engine))
    finally:
        engine.dispose()


def _url(url):
    if not isinstance(url, str) or not url:
        raise StoreError("a database is named by one URL")
    try:
        return make_url(url)
    except ArgumentError:
        raise StoreError("not a database URL") from None


def _engine(url):
    parsed = _url(url)
    try:
        return create_engine(parsed)
    except (NoSuchModuleError, ImportError) as exc:
        raise StoreError("no driver for a database of the kind %s here (%s)" % (
            parsed.get_backend_name(), type(exc).__name__)) from None
    except (ArgumentError, SQLAlchemyError, ValueError, TypeError) as exc:
        raise StoreError("cannot open a database of the kind %s (%s)" % (
            parsed.get_backend_name(), type(exc).__name__)) from None


def _guard(work):
    try:
        return work()
    except IntegrityError:
        raise StoreError("the database refused a row it would hold twice; nothing of it was written") from None
    except SQLAlchemyError as exc:
        raise StoreError("the database failed (%s)" % type(exc).__name__) from None


def _schema(engine, make):
    """Decision 5: the schema's version, made (make) where the database holds none of the store's tables."""
    def work():
        names = set(inspect(engine).get_table_names())
        ours = {table.name for table in metadata.sorted_tables}
        if SCHEMA.name not in names:
            if names & ours:
                raise StoreError("the database holds tables of the store but no schema version")
            if not make:
                raise StoreError("the database holds no store")
            with engine.begin() as c:
                metadata.create_all(c)
                c.execute(insert(SCHEMA).values(version=VERSION))
            return VERSION
        with engine.connect() as c:
            versions = list(c.execute(select(SCHEMA.c.version)).scalars())
        if len(versions) != 1:
            raise StoreError("the schema's version table holds %d rows, not one" % len(versions))
        version = versions[0]
        if version > VERSION:
            raise StoreError("the schema is version %d, newer than this store knows (%d): refused" % (
                version, VERSION))
        if version < VERSION and not make:
            raise StoreError("the schema is version %d, older than this store's (%d); a source is not moved "
                             "forward: open it once with the server first" % (version, VERSION))
        while version < VERSION:
            step = STEPS.get(version)
            if step is None:
                raise StoreError("no step moves a schema of version %d forward" % version)
            with engine.begin() as c:
                step(c)
                c.execute(update(SCHEMA).values(version=version + 1))
            version += 1
        missing = ours - set(inspect(engine).get_table_names())
        if missing:
            raise StoreError("the schema is version %d but %d of the store's tables are not there" % (
                version, len(missing)))
        return version
    return _guard(work)


# --- what is given ---------------------------------------------------------------------------------------------

def _text(value, bound, what):
    if not isinstance(value, str) or not value or len(value) > bound:
        raise StoreError("%s: a text of 1 to %d characters" % (what, bound))
    return value


def _time(value, what):
    if not event.instant(value):
        raise StoreError("%s: a time in the one written form, as 2026-11-28T10:00:00.000Z" % what)
    return value


def _tenant(tenant):
    if not isinstance(tenant, str) or not TENANT_ID.match(tenant):
        raise StoreError("tenant: an id of 32 hexadecimal digits (new_tenant_id)")
    return tenant


def _limit(limit):
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= BATCH_MOST:
        raise StoreError("limit: a number of rows from 1 to %d" % BATCH_MOST)
    return limit


def _raw(line):
    """The line's bytes without its line end (raqib.event.bare), as the engine's digest reads them."""
    if isinstance(line, str):
        line = line.encode("utf-8")
    if not isinstance(line, bytes):
        raise StoreError("line: one line, as text or bytes")
    if line.endswith(b"\n"):
        line = line[:-1]
    return event.bare(line)


def _read_line(raw):
    """(the line as text, its host, run, n, prev, a JSON object or None, why it is no event or None)."""
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError:
        return raw.decode("ascii", "backslashreplace"), None, None, None, None, None, "not ASCII"
    if "\n" in text:
        return text, None, None, None, None, None, "not one line"
    try:
        obj = json.loads(text)
    except (ValueError, RecursionError):
        obj = None
    if not isinstance(obj, dict):
        return text, None, None, None, None, None, "not a JSON object"
    watch = obj.get("watch") if isinstance(obj.get("watch"), dict) else {}
    host, run = watch.get("host"), watch.get("run")
    if not (isinstance(host, str) and 0 < len(host) <= NAME and isinstance(run, str) and 0 < len(run) <= NAME):
        return text, None, None, None, None, obj, "no watch.host and watch.run of 1 to %d characters" % NAME
    n = obj.get("n")
    n = n if isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= BIGGEST else None
    prev = obj.get(event.PREV)
    prev = prev if isinstance(prev, str) and 0 < len(prev) <= DIGEST else None
    return text, host, run, n, prev, obj, None


def _link(head, raw, obj):
    """None where the line continues its run as the store holds it (head: the run's last line held, or None);
    else the break's word: "none" (no prev), "prev" (a prev not of its shape), "names" (it names a line that is
    not the run's last held, or the run's first held line names one before it). The walk is the engine's own,
    raqib.event.chains(), over the last line held and the line."""
    if event.PREV not in obj:
        return "none"
    rows = ([head.encode("ascii")] if head is not None else []) + [raw]
    at = len(rows)
    for got in event.chains(rows):
        for problem in got["problems"]:
            if problem.get("line") == at:
                return problem["why"]
            if problem.get("again") == at:
                return "names"
        if head is None and got["late"] == at:
            return "names"
    return None


def _guarded(method):
    @functools.wraps(method)
    def guarded(self, *args, **kwargs):
        return _guard(lambda: method(self, *args, **kwargs))
    return guarded


# --- the store -------------------------------------------------------------------------------------------------

class Store:
    """The store over one database. Made by open(), open_source() or open_empty(); close() when done."""

    def __init__(self, engine, version, read_only=False, copying=False):
        self._engine = engine
        self.version = version
        self.kind = engine.dialect.name
        self.read_only = read_only
        self.copying = copying

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()

    def close(self):
        """Let go of the database's connections; reads and writes nothing."""
        self._engine.dispose()

    def _write(self):
        if self.read_only:
            raise StoreError("this store was opened to be read (a copy's source): it writes nothing")
        return self._engine.begin()

    def _read(self):
        return self._engine.connect()

    @staticmethod
    def _held_tenant(c, tenant):
        return c.execute(select(TENANTS.c.tenant).where(TENANTS.c.tenant == tenant)).first() is not None

    def _need_tenant(self, c, tenant):
        if not self._held_tenant(c, tenant):
            raise Unknown("no such tenant")

    # the provider's own list: the one method without a tenant (decision 3)

    @_guarded
    def provider_tenants(self):
        """The provider's own list of tenants: their ids, in order; the one method that takes no tenant."""
        with self._read() as c:
            return list(c.execute(select(TENANTS.c.tenant).order_by(TENANTS.c.tenant)).scalars())

    # tenants

    @_guarded
    def tenant_add(self, tenant, name, at):
        """Hold a new tenant under the id given (new_tenant_id()); an id held already is refused, unchanged."""
        _tenant(tenant), _text(name, NAME, "name"), _time(at, "at")
        with self._write() as c:
            if self._held_tenant(c, tenant):
                raise StoreError("a tenant of that id is held already; nothing was changed")
            c.execute(insert(TENANTS).values(tenant=tenant, name=name, made=at))

    @_guarded
    def tenant(self, tenant):
        """The tenant's own row ({tenant, name, made}), or None."""
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(TENANTS).where(TENANTS.c.tenant == tenant)).first()
        return dict(row._mapping) if row is not None else None

    # endpoints

    @_guarded
    def endpoint_heard(self, tenant, name, engine, policy, blind, at):
        """The tenant's endpoint by the name it gave: its engine's and policy's versions, what it cannot see (a
        list of texts) and when the server heard it (at, the server's clock); held, or held anew."""
        _tenant(tenant), _text(name, NAME, "name"), _text(engine, WORD, "engine"), _text(policy, WORD, "policy")
        _time(at, "at")
        if not isinstance(blind, (list, tuple)) or not all(isinstance(x, str) and x for x in blind):
            raise StoreError("blind: a list of texts, what the endpoint cannot see")
        row = {"engine": engine, "policy": policy, "heard": at, "blind": json.dumps(list(blind), ensure_ascii=True)}
        with self._write() as c:
            self._need_tenant(c, tenant)
            where = and_(ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.name == name)
            if c.execute(select(ENDPOINTS.c.name).where(where)).first() is None:
                c.execute(insert(ENDPOINTS).values(tenant=tenant, name=name, **row))
            else:
                c.execute(update(ENDPOINTS).where(where).values(**row))

    @staticmethod
    def _endpoint_row(row):
        out = dict(row._mapping)
        out["blind"] = json.loads(out["blind"])
        return out

    @_guarded
    def endpoint(self, tenant, name):
        """The tenant's endpoint of that name, or None."""
        _tenant(tenant), _text(name, NAME, "name")
        with self._read() as c:
            row = c.execute(select(ENDPOINTS).where(ENDPOINTS.c.tenant == tenant,
                                                    ENDPOINTS.c.name == name)).first()
        return self._endpoint_row(row) if row is not None else None

    @_guarded
    def endpoints(self, tenant):
        """The tenant's endpoints, by name."""
        _tenant(tenant)
        with self._read() as c:
            rows = c.execute(select(ENDPOINTS).where(ENDPOINTS.c.tenant == tenant).order_by(ENDPOINTS.c.name))
            return [self._endpoint_row(row) for row in rows]

    # events

    @_guarded
    def take(self, tenant, endpoint, line, received):
        """Take one line the tenant's endpoint sent, received at the server's time given. A line that endpoint
        sent before, byte for byte, is answered as held and taken once. Any other line is kept whole: where it
        does not continue its run's chain as the store holds it, it is marked a break (T-4), with the run's last
        line held beside it (after). Returns {answer: "taken" or "held", seq, broken, after}."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint"), _time(received, "received")
        raw = _raw(line)
        digest = event.digest(raw)
        text, host, run, n, prev, obj, why = _read_line(raw)
        with self._write() as c:
            if c.execute(select(ENDPOINTS.c.name).where(ENDPOINTS.c.tenant == tenant,
                                                        ENDPOINTS.c.name == endpoint)).first() is None:
                raise Unknown("no endpoint of that name in this tenant")
            held = c.execute(select(EVENTS.c.seq, EVENTS.c.broken, EVENTS.c.after).where(
                EVENTS.c.tenant == tenant, EVENTS.c.endpoint == endpoint, EVENTS.c.digest == digest)).first()
            if held is not None:
                return {"answer": "held", "seq": held.seq, "broken": held.broken, "after": held.after}
            after = None
            if why is not None:
                broken = NOT_AN_EVENT
            else:
                last = c.execute(select(EVENTS.c.line, EVENTS.c.digest).where(
                    EVENTS.c.tenant == tenant, EVENTS.c.endpoint == endpoint, EVENTS.c.host == host,
                    EVENTS.c.run == run).order_by(EVENTS.c.seq.desc()).limit(1)).first()
                after = last.digest if last is not None else None
                broken = _link(last.line if last is not None else None, raw, obj)
            seq = (c.execute(select(func.max(EVENTS.c.seq)).where(EVENTS.c.tenant == tenant)).scalar() or 0) + 1
            c.execute(insert(EVENTS).values(tenant=tenant, seq=seq, endpoint=endpoint, host=host, run=run, n=n,
                                            digest=digest, prev=prev, after=after, broken=broken, line=text,
                                            received=received))
        return {"answer": "taken", "seq": seq, "broken": broken, "after": after}

    @_guarded
    def events(self, tenant, endpoint=None, after=0, limit=BATCH):
        """The tenant's events in the order of receipt, after the seq given, at most limit; of one endpoint where
        it is named."""
        _tenant(tenant), _limit(limit)
        if isinstance(after, bool) or not isinstance(after, int):
            raise StoreError("after: a seq")
        where = [EVENTS.c.tenant == tenant, EVENTS.c.seq > after]
        if endpoint is not None:
            where.append(EVENTS.c.endpoint == _text(endpoint, NAME, "endpoint"))
        with self._read() as c:
            rows = c.execute(select(EVENTS).where(*where).order_by(EVENTS.c.seq).limit(limit))
            return [dict(row._mapping) for row in rows]

    @_guarded
    def heads(self, tenant):
        """Each of the tenant's runs, {(endpoint, host, run): the digest of its last line held}: the run's last
        chain value."""
        _tenant(tenant)
        last = (select(EVENTS.c.endpoint, EVENTS.c.host, EVENTS.c.run, func.max(EVENTS.c.seq).label("seq"))
                .where(EVENTS.c.tenant == tenant, EVENTS.c.run.is_not(None))
                .group_by(EVENTS.c.endpoint, EVENTS.c.host, EVENTS.c.run).subquery())
        query = (select(last.c.endpoint, last.c.host, last.c.run, EVENTS.c.digest)
                 .select_from(last.join(EVENTS, and_(EVENTS.c.tenant == tenant, EVENTS.c.seq == last.c.seq))))
        with self._read() as c:
            return {(row.endpoint, row.host, row.run): row.digest for row in c.execute(query)}

    # the administrators' record

    @_guarded
    def record_add(self, tenant, who, what, at):
        """Add one entry to the tenant's administrators' record, chained as events are: its line holds prev, the
        word first on the first entry, else the digest of the entry's line before it. Nothing changes an entry.
        Returns {seq, prev, digest, line}."""
        _tenant(tenant), _text(who, NAME, "who"), _time(at, "at")
        if not isinstance(what, str) or not what:
            raise StoreError("what: a text")
        with self._write() as c:
            self._need_tenant(c, tenant)
            last = c.execute(select(RECORD.c.seq, RECORD.c.digest).where(RECORD.c.tenant == tenant)
                             .order_by(RECORD.c.seq.desc()).limit(1)).first()
            seq = last.seq + 1 if last is not None else 1
            prev = last.digest if last is not None else event.FIRST
            line = event.line(event.chained({"tenant": tenant, "n": seq, "at": at, "who": who, "what": what}, prev))
            digest = event.digest(line)
            c.execute(insert(RECORD).values(tenant=tenant, seq=seq, at=at, who=who, what=what, prev=prev,
                                            digest=digest, line=line))
        return {"seq": seq, "prev": prev, "digest": digest, "line": line}

    @_guarded
    def record(self, tenant, after=0, limit=BATCH):
        """The tenant's administrators' record, in order, after the seq given, at most limit."""
        _tenant(tenant), _limit(limit)
        if isinstance(after, bool) or not isinstance(after, int):
            raise StoreError("after: a seq")
        with self._read() as c:
            rows = c.execute(select(RECORD).where(RECORD.c.tenant == tenant, RECORD.c.seq > after)
                             .order_by(RECORD.c.seq).limit(limit))
            return [dict(row._mapping) for row in rows]

    @_guarded
    def record_head(self, tenant):
        """The digest of the last entry of the tenant's administrators' record (its last chain value), or None."""
        _tenant(tenant)
        with self._read() as c:
            return c.execute(select(RECORD.c.digest).where(RECORD.c.tenant == tenant)
                             .order_by(RECORD.c.seq.desc()).limit(1)).scalar()

    @_guarded
    def record_check(self, tenant):
        """The problems of the tenant's administrators' record, as texts; [] where it is whole: numbered from 1
        without a gap, each prev the digest of the line before it (first on the first), each digest its line's,
        each line its row's."""
        _tenant(tenant)
        problems, seq, head = [], 0, event.FIRST
        while True:
            rows = self.record(tenant, after=seq, limit=BATCH)
            for row in rows:
                seq += 1
                line = event.line(event.chained({"tenant": tenant, "n": row["seq"], "at": row["at"],
                                                 "who": row["who"], "what": row["what"]}, row["prev"]))
                if row["seq"] != seq:
                    problems.append("entry %d: numbered %d" % (seq, row["seq"]))
                    seq = row["seq"]
                if row["prev"] != head:
                    problems.append("entry %d: its prev is not the digest of the entry before it" % seq)
                if row["line"] != line:
                    problems.append("entry %d: its line is not its row's" % seq)
                if row["digest"] != event.digest(row["line"]):
                    problems.append("entry %d: its digest is not its line's" % seq)
                head = row["digest"]
            if len(rows) < BATCH:
                return problems

    # what a copy reads and puts (decision 4)

    @staticmethod
    def _table(table):
        if table not in TABLES:
            raise StoreError("table: one of %s" % ", ".join(ORDER))
        return TABLES[table]

    @_guarded
    def count(self, tenant, table):
        """The rows the tenant has in one of the store's tables (ORDER)."""
        _tenant(tenant)
        t = self._table(table)
        with self._read() as c:
            return c.execute(select(func.count()).select_from(t).where(t.c.tenant == tenant)).scalar_one()

    @_guarded
    def rows(self, tenant, table, after=None, limit=BATCH):
        """The tenant's rows of one table as they are held, by the table's key (KEYS), after the key given, at
        most limit."""
        _tenant(tenant), _limit(limit)
        t = self._table(table)
        key = t.c[KEYS[table]]
        where = [t.c.tenant == tenant] + ([key > after] if after is not None else [])
        with self._read() as c:
            return [dict(row._mapping) for row in c.execute(select(t).where(*where).order_by(key).limit(limit))]

    @_guarded
    def put_rows(self, tenant, table, rows):
        """Put the tenant's rows of one table as they were held elsewhere (a copy's target only, open_empty):
        each row whole, of this tenant, after what the tenant holds there; the administrators' record only where
        each entry continues its chain. Any row refused: nothing of the batch is put. Returns the rows put."""
        _tenant(tenant)
        t = self._table(table)
        if not self.copying:
            raise StoreError("rows are put as they were only into a store opened empty for a copy")
        columns = set(t.c.keys())
        rows = list(rows)
        for row in rows:
            if not isinstance(row, dict) or set(row) != columns:
                raise StoreError("a row of %s holds the table's columns and no other; nothing was put" % table)
            if row["tenant"] != tenant:
                raise StoreError("a row of another tenant was given; nothing was put")
        with self._write() as c:
            if table == "tenants":
                if len(rows) > 1 or self._held_tenant(c, tenant):
                    raise StoreError("a tenant is put once; nothing was put")
            else:
                self._need_tenant(c, tenant)
            if table in ("events", "record"):
                top = c.execute(select(func.max(t.c.seq)).where(t.c.tenant == tenant)).scalar() or 0
                for row in rows:
                    if isinstance(row["seq"], bool) or not isinstance(row["seq"], int) or row["seq"] <= top:
                        raise StoreError("rows of %s are put after what the tenant holds; nothing was put" % table)
                    top = row["seq"]
            if table == "record":
                last = c.execute(select(RECORD.c.seq, RECORD.c.digest).where(RECORD.c.tenant == tenant)
                                 .order_by(RECORD.c.seq.desc()).limit(1)).first()
                seq, head = (last.seq, last.digest) if last is not None else (0, event.FIRST)
                for row in rows:
                    line = event.line(event.chained({"tenant": tenant, "n": row["seq"], "at": row["at"],
                                                     "who": row["who"], "what": row["what"]}, row["prev"]))
                    if (row["seq"] != seq + 1 or row["prev"] != head or row["line"] != line
                            or row["digest"] != event.digest(line)):
                        raise StoreError("an entry of the record that does not continue its chain; nothing was put")
                    seq, head = row["seq"], row["digest"]
            if rows:
                c.execute(insert(t), rows)
        return len(rows)
