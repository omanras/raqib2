"""The server's store (ADR-0002): the only code of Raqib 2 that speaks to a database.

Decision 1: SQLAlchemy Core, column types every database has (integers, bounded text, long text, a time as
text in the engine's one written form, 2026-11-28T10:00:00.000Z), no feature of one product and no SQL written
by hand. The database is named by one URL.

Decision 3: every table carries its tenant; every public method that reads or writes takes the tenant first and
has no form without it. The exceptions are one named list, INSTALLATION (ADR-0003 A-2): the methods that ask of
the installation and not of a tenant - the provider's own list of tenants, adding a tenant, finding a tenant by
its name, and whether the first run is still open, with taking its code.

Decision 5: one table holds the schema's version. open() refuses a schema newer than VERSION and moves an older
one forward step by step (STEPS: version -> a function of a connection, written on Core as decision 1 says).

Decision 6: tenants; endpoints; events as the engine wrote them, taken once, with the server's time of receipt
beside the line and never in it (T-21), and a line that does not continue its run's chain kept and marked as a
break (T-4); the administrators' record, chained as events are, added to and never changed.

ADR-0003 and its Amendment A, in schema version 1 (nothing of the store is released yet): the first run's
one-time code, kept as its digest beside the first tenant and void once taken; accounts of one tenant and one
role (ROLES), each with its password's salted digest and never the password; sessions as rows, named by the
digest of a cookie's random value and never the value; failed sign-ins counted by tenant and account; with each
endpoint the beat it last said (BEAT where it never said one); and reads with a bound that can run newest first.
A copy carries accounts with their tenant (ORDER) and not sessions, failures or a first-run code (NOT_COPIED).

The chain is the engine's: a run is its host and its run word (watch.host, watch.run) within the endpoint that
sent it; a line continues its run where raqib.event.chains(), given the run's last line held and the line,
finds no problem at the line - its prev is the word "first" on the run's first line, else raqib.event.digest()
of the run's line before it. Times are passed in; no method reads a clock. No message of this module holds a
value of another tenant: a database's own error text (which holds values) is never passed on.
"""

import functools
import hmac
import json
import math
import os
import re
import secrets

from sqlalchemy import (BigInteger, Column, Index, Integer, MetaData, PrimaryKeyConstraint, String, Table, Text,
                        UniqueConstraint, and_, create_engine, delete, func, insert, inspect, select, update)
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, IntegrityError, NoSuchModuleError, SQLAlchemyError

from raqib import event

VERSION = 1           # decision 5: the schema this store makes and works on
STEPS = {}            # decision 5: {version: step(connection)} moving a schema of that version to the next
BATCH = 500           # decision 4: the rows of one batch, unless the caller bounds it lower
BATCH_MOST = 10000    # no read returns more rows than this at once
SUPPORTED = ("sqlite", "postgresql")                    # decision 2: the whole suite ran green on a real server
WRITTEN_FOR = ("mysql", "mariadb", "mssql", "oracle")   # decision 2: written for and NOT tested
ORDER = ("tenants", "endpoints", "events", "record", "accounts")   # decision 4: the fixed order of a copy
KEYS = {"tenants": "tenant", "endpoints": "name", "events": "seq", "record": "seq", "accounts": "name"}
NOT_COPIED = ("sessions", "sign-in failures", "the first-run code")   # ADR-0003 A-4: what a copy does not carry
INSTALLATION = ("provider_tenants", "tenant_add", "tenant_named", "first_run_open", "first_run_take")   # A-2

TENANT_ID = re.compile(r"[0-9a-f]{32}\Z")   # a tenant's id: random, so it says nothing of how many (T-6)
NAME, WORD, TIME, DIGEST = 200, 64, 24, 64   # the bounds of the bounded texts
BIGGEST = 2 ** 63 - 1
NOT_AN_EVENT = "not an event"   # a break's word for a line that is no event of a run (kept, T-4)
ROLES = ("administrator", "analyst", "auditor")   # ADR-0003 decision 4: an account's one role; the one list of them
BEAT = 60             # ADR-0003 A-5: the beat, in seconds, of an endpoint that never said its own
BEAT_MOST = 7 * 24 * 3600
HEX = re.compile(r"[0-9a-f]{32,64}\Z")   # a salt or a digest, in hexadecimal digits

metadata = MetaData()

SCHEMA = Table(
    "raqib2_schema", metadata,
    Column("version", Integer, nullable=False))

TENANTS = Table(
    "raqib2_tenants", metadata,
    Column("tenant", String(32), nullable=False),
    Column("name", String(NAME), nullable=False),        # one tenant of a name in the installation (A-3)
    Column("made", String(TIME), nullable=False),
    PrimaryKeyConstraint("tenant", name="raqib2_tenants_pk"),
    UniqueConstraint("name", name="raqib2_tenants_name"))

ENDPOINTS = Table(
    "raqib2_endpoints", metadata,
    Column("tenant", String(32), nullable=False),
    Column("name", String(NAME), nullable=False),        # the name it gave
    Column("engine", String(WORD), nullable=False),      # the engine's version
    Column("policy", String(WORD), nullable=False),      # the policy's version
    Column("heard", String(TIME), nullable=False),       # when the server last heard it, by the server's clock
    Column("beat", Integer, nullable=False),             # the beat it last said, in seconds (BEAT: never said)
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
    Column("kind", String(WORD)),                        # the line's kind, where it is an event of a run
    Column("digest", String(DIGEST), nullable=False),    # raqib.event.digest of the line
    Column("prev", String(DIGEST)),                      # the line's own prev, where it is a text that fits
    Column("after", String(DIGEST)),                     # the digest of the run's last line held when it came
    Column("broken", String(WORD)),                      # None: it continues its run; else the break's word
    Column("line", Text, nullable=False),                # the line whole, as the engine wrote it
    Column("received", String(TIME), nullable=False),    # the server's time of receipt, beside the line
    PrimaryKeyConstraint("tenant", "seq", name="raqib2_events_pk"),
    UniqueConstraint("tenant", "endpoint", "digest", name="raqib2_events_once"),
    Index("raqib2_events_run", "tenant", "endpoint", "host", "run", "seq"),
    Index("raqib2_events_kind", "tenant", "kind", "seq"))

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

ACCOUNTS = Table(
    "raqib2_accounts", metadata,
    Column("tenant", String(32), nullable=False),
    Column("name", String(NAME), nullable=False),
    Column("role", String(WORD), nullable=False),        # one of ROLES
    Column("kdf", String(WORD), nullable=False),         # how the digest was made: scrypt and its parameters
    Column("salt", String(DIGEST), nullable=False),      # the account's own random salt
    Column("digest", String(DIGEST), nullable=False),    # the password's salted digest, never the password
    Column("made", String(TIME), nullable=False),
    Column("maker", String(NAME), nullable=False),       # who made it
    PrimaryKeyConstraint("tenant", "name", name="raqib2_accounts_pk"))

SESSIONS = Table(
    "raqib2_sessions", metadata,
    Column("tenant", String(32), nullable=False),
    Column("digest", String(DIGEST), nullable=False),    # the digest of its cookie's random value, never the value
    Column("account", String(NAME), nullable=False),
    Column("form", String(WORD), nullable=False),        # the value every request of it that changes anything carries
    Column("made", String(TIME), nullable=False),
    Column("used", String(TIME), nullable=False),
    PrimaryKeyConstraint("tenant", "digest", name="raqib2_sessions_pk"))

FAILURES = Table(
    "raqib2_failures", metadata,
    Column("tenant", String(32), nullable=False),
    Column("account", String(NAME), nullable=False),     # the name a sign-in gave, an account's or not
    Column("failed", Integer, nullable=False),           # the failures since its count last began
    Column("last", String(TIME), nullable=False),
    PrimaryKeyConstraint("tenant", "account", name="raqib2_failures_pk"))

FIRST_RUN = Table(
    "raqib2_first_run", metadata,
    Column("tenant", String(32), nullable=False),        # the first tenant, named by `raqib2 server init`
    Column("digest", String(DIGEST), nullable=False),    # the one-time code's digest, never the code
    Column("made", String(TIME), nullable=False),
    Column("used", String(TIME)),                        # None while the code is good; once taken it is void
    PrimaryKeyConstraint("tenant", name="raqib2_first_run_pk"))

TABLES = {"tenants": TENANTS, "endpoints": ENDPOINTS, "events": EVENTS, "record": RECORD, "accounts": ACCOUNTS}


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
    return _made_empty(url, copying=True)


def make(url):
    """The store made anew in a database that holds no table at all (`raqib2 server init`, ADR-0003 decision 3);
    a database that holds any table is refused, so that a store is made, and its first-run code kept, once."""
    return _made_empty(url, copying=False)


def _made_empty(url, copying):
    engine = _engine(url)
    try:
        held = _guard(lambda: inspect(engine).get_table_names())
        if held:
            raise StoreError("the target is not empty: it holds %d table(s); nothing was written" % len(held))
        version = _schema(engine, make=True)
    except BaseException:
        engine.dispose()
        raise
    return Store(engine, version, copying=copying)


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


def _hex(value, what):
    if not isinstance(value, str) or not HEX.match(value):
        raise StoreError("%s: 32 to 64 hexadecimal digits" % what)
    return value


def _secret(kdf, salt, digest):
    _text(kdf, WORD, "kdf"), _hex(salt, "salt"), _hex(digest, "digest")


def _entry(entry):
    """The line of the administrators' record given beside an act: (who, what)."""
    if not isinstance(entry, (list, tuple)) or len(entry) != 2:
        raise StoreError("entry: (who, what), the act's line of the administrators' record")
    who, what = entry
    _text(who, NAME, "who")
    if not isinstance(what, str) or not what:
        raise StoreError("what: a text")
    return who, what


def _limit(limit):
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= BATCH_MOST:
        raise StoreError("limit: a number of rows from 1 to %d" % BATCH_MOST)
    return limit


def _seq(value, what):
    if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
        raise StoreError("%s: a seq" % what)
    return value


def _beat(beat):
    if beat is None:
        return None
    if isinstance(beat, bool) or not isinstance(beat, (int, float)) or not 0 < beat <= BEAT_MOST:
        raise StoreError("beat: the endpoint's beat, more than 0 and at most %d seconds" % BEAT_MOST)
    return max(1, int(math.ceil(beat)))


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


def _paged(table, where, after, before, newest, limit):
    """A bounded read of a table by seq: after and before bound it, newest runs it from the newest down."""
    if after:
        where.append(table.c.seq > after)
    if before is not None:
        where.append(table.c.seq < before)
    order = table.c.seq.desc() if newest else table.c.seq
    return select(table).where(*where).order_by(order).limit(limit)


# --- the store -------------------------------------------------------------------------------------------------

class Store:
    """The store over one database. Made by open(), open_source(), open_empty() or make(); close() when done."""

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

    # the installation's own questions (INSTALLATION, ADR-0003 A-2): the only methods that take no tenant first

    @_guarded
    def provider_tenants(self):
        """The provider's own list of tenants: their ids, in order. The web layer never calls it."""
        with self._read() as c:
            return list(c.execute(select(TENANTS.c.tenant).order_by(TENANTS.c.tenant)).scalars())

    @_guarded
    def tenant_add(self, tenant, name, at, code=None):
        """Hold a new tenant under the id given (new_tenant_id()) and a name no other tenant holds; an id or a
        name held already is refused, unchanged. code: the digest of the installation's first-run code, kept
        beside this tenant (`raqib2 server init`); refused where a first-run code is kept already."""
        _tenant(tenant), _text(name, NAME, "name"), _time(at, "at")
        if code is not None:
            _hex(code, "code")
        with self._write() as c:
            if self._held_tenant(c, tenant):
                raise StoreError("a tenant of that id is held already; nothing was changed")
            if c.execute(select(TENANTS.c.tenant).where(TENANTS.c.name == name)).first() is not None:
                raise StoreError("a tenant of that name is held already; nothing was changed")
            if code is not None and c.execute(select(FIRST_RUN.c.tenant).limit(1)).first() is not None:
                raise StoreError("the installation's first-run code is kept already; nothing was changed")
            c.execute(insert(TENANTS).values(tenant=tenant, name=name, made=at))
            if code is not None:
                c.execute(insert(FIRST_RUN).values(tenant=tenant, digest=code, made=at, used=None))

    @_guarded
    def tenant_named(self, name):
        """The id of the tenant of that name, or None: how a sign-in finds the organisation it names (A-3)."""
        if not isinstance(name, str) or not name or len(name) > NAME:
            return None
        with self._read() as c:
            return c.execute(select(TENANTS.c.tenant).where(TENANTS.c.name == name)).scalar()

    @_guarded
    def first_run_open(self):
        """Whether the installation's first run is still open: a first-run code is kept and was never taken."""
        with self._read() as c:
            return c.execute(select(FIRST_RUN.c.tenant).where(FIRST_RUN.c.used.is_(None)).limit(1)).first() is not None

    @_guarded
    def first_run_take(self, code, admin, kdf, salt, digest, at, entry):
        """The first run, once: where the first-run code is not taken and its digest is code, make the first
        tenant's first administrator (admin: its password's kdf, salt and digest), void the code and add entry
        (who, what) to that tenant's administrators' record - all of it or nothing. Returns {tenant, name}, the
        first tenant's; any other case is one refusal, which says nothing of why."""
        _hex(code, "code"), _text(admin, NAME, "admin"), _secret(kdf, salt, digest), _time(at, "at")
        who, what = _entry(entry)
        refused = StoreError("no first run is open with that code; nothing was changed")
        with self._write() as c:
            row = c.execute(select(FIRST_RUN).where(FIRST_RUN.c.used.is_(None)).limit(1)).first()
            if row is None or not hmac.compare_digest(row.digest.encode("ascii"), code.encode("ascii")):
                raise refused
            done = c.execute(update(FIRST_RUN).where(FIRST_RUN.c.tenant == row.tenant, FIRST_RUN.c.used.is_(None))
                             .values(used=at))
            if done.rowcount != 1:
                raise refused
            name = c.execute(select(TENANTS.c.name).where(TENANTS.c.tenant == row.tenant)).scalar()
            if name is None:
                raise refused
            c.execute(insert(ACCOUNTS).values(tenant=row.tenant, name=admin, role=ROLES[0], kdf=kdf, salt=salt,
                                              digest=digest, made=at, maker=who))
            self._record_entry(c, row.tenant, who, what, at)
        return {"tenant": row.tenant, "name": name}

    # tenants

    @_guarded
    def tenant(self, tenant):
        """The tenant's own row ({tenant, name, made}), or None."""
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(TENANTS).where(TENANTS.c.tenant == tenant)).first()
        return dict(row._mapping) if row is not None else None

    # endpoints

    @_guarded
    def endpoint_heard(self, tenant, name, engine, policy, blind, at, beat=None):
        """The tenant's endpoint by the name it gave: its engine's and policy's versions, what it cannot see (a
        list of texts), when the server heard it (at, the server's clock) and the beat it said, in seconds (None:
        it said none now - the beat it said last is kept, BEAT where it never said one); held, or held anew."""
        _tenant(tenant), _text(name, NAME, "name"), _text(engine, WORD, "engine"), _text(policy, WORD, "policy")
        _time(at, "at")
        beat = _beat(beat)
        if not isinstance(blind, (list, tuple)) or not all(isinstance(x, str) and x for x in blind):
            raise StoreError("blind: a list of texts, what the endpoint cannot see")
        row = {"engine": engine, "policy": policy, "heard": at, "blind": json.dumps(list(blind), ensure_ascii=True)}
        if beat is not None:
            row["beat"] = beat
        with self._write() as c:
            self._need_tenant(c, tenant)
            where = and_(ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.name == name)
            if c.execute(select(ENDPOINTS.c.name).where(where)).first() is None:
                c.execute(insert(ENDPOINTS).values(tenant=tenant, name=name, **dict({"beat": BEAT}, **row)))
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
    def endpoints(self, tenant, after=None, limit=BATCH):
        """The tenant's endpoints by name, after the name given, at most limit."""
        _tenant(tenant), _limit(limit)
        where = [ENDPOINTS.c.tenant == tenant]
        if after is not None:
            where.append(ENDPOINTS.c.name > _text(after, NAME, "after"))
        with self._read() as c:
            rows = c.execute(select(ENDPOINTS).where(*where).order_by(ENDPOINTS.c.name).limit(limit))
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
        kind_ = obj.get("kind") if why is None else None
        kind_ = kind_ if isinstance(kind_, str) and 0 < len(kind_) <= WORD else None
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
                                            kind=kind_, digest=digest, prev=prev, after=after, broken=broken,
                                            line=text, received=received))
        return {"answer": "taken", "seq": seq, "broken": broken, "after": after}

    @_guarded
    def events(self, tenant, endpoint=None, after=0, limit=BATCH, newest=False, before=None, kinds=None):
        """The tenant's events in the order of receipt, at most limit: after the seq given and before the seq
        given (None: no bound); newest first where newest; of one endpoint where it is named; of the kinds named
        where kinds is a list of them."""
        _tenant(tenant), _limit(limit), _seq(after, "after"), _seq(before, "before")
        if after is None:
            raise StoreError("after: a seq")
        where = [EVENTS.c.tenant == tenant]
        if endpoint is not None:
            where.append(EVENTS.c.endpoint == _text(endpoint, NAME, "endpoint"))
        if kinds is not None:
            if not isinstance(kinds, (list, tuple)) or not kinds or not all(isinstance(k, str) for k in kinds):
                raise StoreError("kinds: a list of the kinds asked for")
            where.append(EVENTS.c.kind.in_(list(kinds)))
        with self._read() as c:
            rows = c.execute(_paged(EVENTS, where, after, before, newest, limit))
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
            return self._record_entry(c, tenant, who, what, at)

    @staticmethod
    def _record_entry(c, tenant, who, what, at):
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
    def record(self, tenant, after=0, limit=BATCH, newest=False, before=None):
        """The tenant's administrators' record, in order, after the seq given and before the seq given (None: no
        bound), at most limit; newest first where newest."""
        _tenant(tenant), _limit(limit), _seq(after, "after"), _seq(before, "before")
        if after is None:
            raise StoreError("after: a seq")
        with self._read() as c:
            rows = c.execute(_paged(RECORD, [RECORD.c.tenant == tenant], after, before, newest, limit))
            return [dict(row._mapping) for row in rows]

    @_guarded
    def record_head(self, tenant):
        """The digest of the last entry of the tenant's administrators' record (its last chain value), or None."""
        _tenant(tenant)
        with self._read() as c:
            return c.execute(select(RECORD.c.digest).where(RECORD.c.tenant == tenant)
                             .order_by(RECORD.c.seq.desc()).limit(1)).scalar()

    @_guarded
    def record_check(self, tenant, after=0, limit=None):
        """The problems of the tenant's administrators' record, as texts; [] where it is whole: numbered from 1
        without a gap, each prev the digest of the line before it (first on the first), each digest its line's,
        each line its row's. after and limit bound it: the entries after the seq given, at most limit (None: to
        the end), the first of them held to the digest of the entry after names."""
        _tenant(tenant), _seq(after, "after")
        if after is None or after < 0:
            raise StoreError("after: a seq")
        if limit is not None:
            _limit(limit)
        problems, seq, head, left = [], after, event.FIRST, limit
        if after:
            head = self._record_digest(tenant, after)
            if head is None:
                return ["entry %d: not there" % after]
        while left is None or left > 0:
            rows = self.record(tenant, after=seq, limit=BATCH if left is None else min(BATCH, left))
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
            if left is not None:
                left -= len(rows)
            if len(rows) < BATCH:
                return problems
        return problems

    def _record_digest(self, tenant, seq):
        with self._read() as c:
            return c.execute(select(RECORD.c.digest).where(RECORD.c.tenant == tenant, RECORD.c.seq == seq)).scalar()

    # accounts (ADR-0003 decision 4)

    @_guarded
    def account_add(self, tenant, name, role, kdf, salt, digest, at, entry):
        """A new account of the tenant: its name, its one role (ROLES), its password's kdf, salt and digest (never
        the password); entry (who, what) is added to the tenant's administrators' record with it, all or nothing.
        A name the tenant holds already is refused, unchanged."""
        _tenant(tenant), _text(name, NAME, "name"), _secret(kdf, salt, digest), _time(at, "at")
        if role not in ROLES:
            raise StoreError("role: one of %s" % ", ".join(ROLES))
        who, what = _entry(entry)
        with self._write() as c:
            self._need_tenant(c, tenant)
            if c.execute(select(ACCOUNTS.c.name).where(ACCOUNTS.c.tenant == tenant,
                                                       ACCOUNTS.c.name == name)).first() is not None:
                raise StoreError("an account of that name is held in this tenant already; nothing was changed")
            c.execute(insert(ACCOUNTS).values(tenant=tenant, name=name, role=role, kdf=kdf, salt=salt,
                                              digest=digest, made=at, maker=who))
            self._record_entry(c, tenant, who, what, at)

    @_guarded
    def account(self, tenant, name):
        """The tenant's account of that name, with its kdf, salt and digest (what a sign-in checks), or None."""
        _tenant(tenant), _text(name, NAME, "name")
        with self._read() as c:
            row = c.execute(select(ACCOUNTS).where(ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.name == name)).first()
        return dict(row._mapping) if row is not None else None

    @_guarded
    def accounts(self, tenant, after=None, limit=BATCH):
        """The tenant's accounts by name, {name, role, made, maker}, after the name given, at most limit: no salt
        and no digest."""
        _tenant(tenant), _limit(limit)
        where = [ACCOUNTS.c.tenant == tenant]
        if after is not None:
            where.append(ACCOUNTS.c.name > _text(after, NAME, "after"))
        with self._read() as c:
            rows = c.execute(select(ACCOUNTS.c.name, ACCOUNTS.c.role, ACCOUNTS.c.made, ACCOUNTS.c.maker)
                             .where(*where).order_by(ACCOUNTS.c.name).limit(limit))
            return [dict(row._mapping) for row in rows]

    # sessions (ADR-0003 decision 4): rows, named by the digest of a cookie's random value

    @_guarded
    def session_add(self, tenant, digest, account, form, at):
        """A session of the tenant's account, named by the digest of its cookie's value (never the value), with
        the value every request of it that changes anything carries (form); made and used at the time given."""
        _tenant(tenant), _hex(digest, "digest"), _text(account, NAME, "account"), _text(form, WORD, "form")
        _time(at, "at")
        with self._write() as c:
            if c.execute(select(ACCOUNTS.c.name).where(ACCOUNTS.c.tenant == tenant,
                                                       ACCOUNTS.c.name == account)).first() is None:
                raise Unknown("no account of that name in this tenant")
            c.execute(insert(SESSIONS).values(tenant=tenant, digest=digest, account=account, form=form, made=at,
                                              used=at))

    @_guarded
    def session(self, tenant, digest):
        """The tenant's session of that digest, {account, role, form, made, used} with its account's role now; None
        where there is none, or its account is not there."""
        _tenant(tenant), _hex(digest, "digest")
        query = (select(SESSIONS.c.account, ACCOUNTS.c.role, SESSIONS.c.form, SESSIONS.c.made, SESSIONS.c.used)
                 .select_from(SESSIONS.join(ACCOUNTS, and_(ACCOUNTS.c.tenant == SESSIONS.c.tenant,
                                                           ACCOUNTS.c.name == SESSIONS.c.account)))
                 .where(SESSIONS.c.tenant == tenant, SESSIONS.c.digest == digest))
        with self._read() as c:
            row = c.execute(query).first()
        return dict(row._mapping) if row is not None else None

    @_guarded
    def session_used(self, tenant, digest, at):
        """Mark the tenant's session of that digest used at the time given; Unknown where there is none."""
        _tenant(tenant), _hex(digest, "digest"), _time(at, "at")
        with self._write() as c:
            done = c.execute(update(SESSIONS).where(SESSIONS.c.tenant == tenant, SESSIONS.c.digest == digest)
                             .values(used=at))
            if done.rowcount != 1:
                raise Unknown("no such session in this tenant")

    @_guarded
    def session_end(self, tenant, digest):
        """End the tenant's session of that digest; returns how many ended (0 or 1)."""
        _tenant(tenant), _hex(digest, "digest")
        with self._write() as c:
            return c.execute(delete(SESSIONS).where(SESSIONS.c.tenant == tenant,
                                                    SESSIONS.c.digest == digest)).rowcount

    # failed sign-ins (ADR-0003 A-3): counted by tenant and account; by source, the process counts

    @_guarded
    def failures(self, tenant, account):
        """The tenant's failed sign-ins under that account's name, {failed, last}, or None."""
        _tenant(tenant), _text(account, NAME, "account")
        with self._read() as c:
            row = c.execute(select(FAILURES.c.failed, FAILURES.c.last).where(
                FAILURES.c.tenant == tenant, FAILURES.c.account == account)).first()
        return dict(row._mapping) if row is not None else None

    @_guarded
    def failure_add(self, tenant, account, at, since):
        """Count one failed sign-in of the tenant under that account's name (an account's or not); a count whose
        last failure is before since begins again at one. Returns the count."""
        _tenant(tenant), _text(account, NAME, "account"), _time(at, "at"), _time(since, "since")
        where = and_(FAILURES.c.tenant == tenant, FAILURES.c.account == account)
        with self._write() as c:
            self._need_tenant(c, tenant)
            row = c.execute(select(FAILURES.c.failed, FAILURES.c.last).where(where)).first()
            if row is None:
                c.execute(insert(FAILURES).values(tenant=tenant, account=account, failed=1, last=at))
                return 1
            failed = 1 if row.last < since else min(row.failed + 1, 2 ** 31 - 1)
            c.execute(update(FAILURES).where(where).values(failed=failed, last=at))
            return failed

    @_guarded
    def failures_clear(self, tenant, account):
        """Forget the tenant's failed sign-ins under that account's name (after it signed in); returns how many
        counts were forgotten (0 or 1)."""
        _tenant(tenant), _text(account, NAME, "account")
        with self._write() as c:
            return c.execute(delete(FAILURES).where(FAILURES.c.tenant == tenant,
                                                    FAILURES.c.account == account)).rowcount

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
