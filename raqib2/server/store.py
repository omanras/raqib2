"""The server's store (ADR-0002 with its Amendment A, and ADR-0003): the only code of Raqib 2 that speaks to a
database.

Decision 1: SQLAlchemy Core, column types every database has (integers, bounded Unicode text, long Unicode
text, bytes, a time as text in the engine's one written form, 2026-11-28T10:00:00.000Z), no feature of one
product and no SQL written by hand. The database is named by one URL.

Decision 3: every table but the schema's and the installation's count of sign-in attempts carries its tenant,
first in its key; every public method that reads or writes takes the tenant first and has no form without it.
The exceptions are one named list, INSTALLATION (ADR-0003 A-2 and B-1): the methods that ask of the installation
and not of a tenant. The methods the copy alone uses are named as the copy's (COPY, A-5).

Decision 5: one table holds the schema's version, in one row under its own key. open() refuses a schema newer
than VERSION, and (ADR-0017 A-1) an older one too: move() alone moves a store forward, step by step (STEPS), by its
own command (MOVE_COMMAND), which says each step; form_of() reads the form and changes nothing. Version 2 (ADR-0009) adds two tables and changes
nothing held: a run's lines held whole and its chain value (RUN_VALUES), and a run's chain at each run of the
engine (CHAINS); a run begun before it has neither, and is said as not kept. Version 3 (ADR-0011) adds one table
and changes nothing held: a tenant's one output to a collector (OUTPUTS) - its settings, its token sealed, the marks
of how far it was sent and the state of its failures. Version 4 (ADR-0012) adds four tables and changes nothing held:
a tenant's groups (GROUPS: the group `all` is every tenant's from its making, ALL, and has no row), an endpoint's
group (MEMBERS: an endpoint with no row is in `all`), each group's policies, never changed (POLICIES: a change is the
group's next one; the one of the highest number is in force; none: the word `none`), and what an endpoint last said of
its policy (POLICY_SAID). Version 5 (ADR-0014 E-4) adds one table and changes nothing held: what an endpoint last
said of its protected places, by their labels (PLACES_SAID). Version 6 (ADR-0015 decision 7, P4.5) adds one table and
changes nothing held: what an endpoint last said it told the person at the machine - counts alone, since its
service's start (NOTICES_SAID); an endpoint that never said it has no row, and is shown as not having said. Version 7
(ADR-0016 decisions 1 and 7, P5.1) adds one table and four indexes and changes nothing held: the five things read from
each kept line by the engine's own form (EVENT_FIELDS, taken()) - written in the act that keeps the line, and for the
lines held before filled at the step, tenant by tenant, in bounded batches - and the indexes the timeline and the
search read by (SEVENTH_INDEXES). Version 8 (ADR-0017 decision 1, P5.2) adds four tables and changes nothing held: a
tenant's cases (CASES), the items each holds by their keys in the tenant (CASE_ITEMS), its notes (CASE_NOTES) and its
acts, each by its line of the record (CASE_ACTS); a case is never deleted. Version 9 (ADR-0018 decisions 9 and 11, P6.1)
adds two tables and four indexes and changes nothing held: each organisation's own time - its zone, by its name in the
common list, and the day its week begins (TENANT_TIME: no row is UTC and Monday) - and the provider's own (PROVIDER_TIME,
the installation's), and the indexes by time the reports read by (NINTH_INDEXES). Version 10 (ADR-0019 decision 11,
P6.2) adds one table and changes nothing held: beside each output, its form, its kind of destination, a receiver's path,
the administrators' record's own mark, the destination before a change while it waits to be told, and the counts of
what was not read, cut or replaced (OUTPUT_FORM); an output held before keeps the present form. Version 12 (ADR-0021
decision 15, P8.1) adds four tables and changes nothing held: the marks of runs' folds (RUN_MARKS, from the move on),
what an endpoint said of collections (COLLECTS_SAID), collections (COLLECTIONS) and their lines (COLLECTED) - never in
EVENTS, read by their case's page and export alone. Version 13 (ADR-0022 decision 20, P9.1) adds six tables and
changes nothing held: an organisation's single sign-on (SSO: its setting, its secret sealed, the addresses confirmed),
its role table (SSO_ROLES), the provider's allowance of a private network for it (SSO_PRIVATE), the accounts' ways
(ACCOUNT_WAYS: no row is local, as every account held before), the starts waiting for their return (SSO_PENDING) and
the fresh marks of guarded acts (SSO_FRESH). What is kept stays in the server's
one time (T-21): the zone decides only where a report's day, week and month begin. Each act on a group, a policy or an endpoint's group is a
line in the tenant's record and a finding of the server's own (POLICY; an alarm where a rule goes off or away, A-4), so that it leaves by the output
where the output is on (decision 5). Amendment A: group names one whatever their case (group_key); one endpoint's group
read alone (endpoint_policy); a group not kept said by a finding (GROUP_LOST), never `all`'s; a judging ended at its
bound a finding (JUDGING). ADR-0011 C-1: a finding that speaks of the output is never sent by it (OUTPUT_KINDS).

ADR-0009 (D-12): take_run() keeps whole only a line that carries an alarm - the agent's one list, digest_entry() -
and a line that breaks its run's chain; every other line, sent whole by an older agent or as its digest, is checked
against the chain as a whole line is, moves the run's count and its chain value, and is not stored. The chain is
checked run by run of the agent, at each run of the engine (CHAINS): a line follows the last line counted of its
run of the engine in this run of the agent; the first such line follows the run's start (FIRST), or the last line
another run of the agent counted of it (a file replaced, or sent again), or the last line held before this
version. A line dropped, added, doubled or changed on the way is a break, kept as a row (a line that came as its
digest alone is kept as its digest, its bytes on the endpoint). chain_value() and proof.py prove a file collected.

A-1 (one writer of a tenant at a time): every write of one tenant is made in one transaction whose first
statement writes that tenant's own row, changing nothing (_lock): a row lock on every product, and on SQLite
the write lock itself, which lets one writer in at a time. What a write reads - a line's number, its run's head
- is read after it, inside the transaction. A write the database did not take now ends as Conflict: nothing was
written, ask again - or, where it failed at the commit itself, not known, and where to look (ADR-0024 C-5); the word
"twice" is said of a held line alone.

A-2 (a database the store cannot use): whatever fails at the first connection is said in the store's words - the
kind, and what failed - and the store asks a product that can say its encoding which it is, refusing any but
UTF-8 (ENCODING); the connection options a product needs for that are CONNECT, by kind.

A-3 (the line kept as its bytes): a line is kept whole in a column of bytes and its digest is of those bytes; a
line that is no event, or does not continue its run, is kept with its reason beside it, in the engine's own word
where it has one. A name a person or an endpoint chose is unique on a digest of the name (name_key), never on a
product's own comparing of text; bounds are counted in bytes of UTF-8.

A-4 (the copy): a database being copied into is marked; every opening but the copy's own refuses it, and only
copied() takes the mark away.

ADR-0004: enrolment tokens (kept as digests) and the endpoints' credentials (an id and a digest); the count held of
each agent's run of sending (take_run, one write with each line); the server's own findings - a silence, heard
again, a gap the agent said - in a table of their own, chained as the record is, apart from every endpoint's chain.
timer_tenants is the installation's walk over tenants, for the server's timer alone.

ADR-0004 Amendment A: a credential is a row of its own, by its own id (A-3), so a withdrawn one stays answerable;
a line is taken only under a credential not withdrawn in the same write. The findings an endpoint causes are
bounded (FINDINGS_AN_HOUR), and past the bound one line says how many more were not written; its new runs too
(RUNS_A_DAY) (A-5). Each tenant keeps the time of the timer's last whole pass; a pass that finds silence was not
judged for longer than two ticks writes the server's own absence and judges no silence for HOLD after (A-6). A run
under a second endpoint of the tenant is a finding (A-7). The API's attempts are counted apart from sign-in's (A-1).

ADR-0008 Amendment A: an operator's session bound to a customer is never swept, capped nor ended here - it is left
first, its leaving written in the customer's record by the caller, and moved by a write that names the customer it
expects (operator_enter); a second factor's key is kept sealed by the console (never in plain) and a key not
confirmed in ten minutes is cleared; a customer's first administrator's code ends after seven days and is withdrawn
or made anew; a new operator is made by a code of its own; the installation keeps a chained record of its own.

"Empty" (make, open_empty) is no table in the database's default schema, as the library lists them: tables in
another schema, views and sequences are not seen. Times are passed in; no method reads a clock. No message of
this module holds a value of any tenant: a database's own error text (which holds values) is never passed on.
"""

import base64
import binascii
import collections
import contextlib
import functools
import hashlib
import hmac
import json
import logging
import math
import os
import re
import secrets
import shutil
import threading
import zoneinfo

from raqib2 import agent as wire
from raqib2 import verify
from raqib2.server import apart

from sqlalchemy import (BigInteger, Column, Index, Integer, LargeBinary, MetaData, PrimaryKeyConstraint, Table,
                        Unicode, UnicodeText, UniqueConstraint, and_, case, create_engine, delete, exists, func,
                        insert, inspect, or_, select, update)
from sqlalchemy import event as sa_event
from sqlalchemy.dialects import mysql
from sqlalchemy.engine import Connection, make_url
from sqlalchemy.exc import (ArgumentError, DBAPIError, IntegrityError, NoSuchModuleError, OperationalError,
                            SQLAlchemyError)
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.pool import NullPool, StaticPool

from raqib import event

LOG = logging.getLogger("raqib2.server.store")
LOG_UNCLOSED = ("an engine of a customer's store could not be closed (%s): counted as not closed (ADR-0023 M-5); no "
                "let-go mark is written for its customer until the console is started again (N-3)")
#              M-5, M-9: the journal's line names no customer - the error's kind alone
UNCLOSED_SAID = ("a console whose close of an engine of the store failed (its journal says an engine was not closed) "
                 "writes no such word while it runs: the console is to be started again (ADR-0023 N-3)")

VERSION = 13          # decision 5: the schema this store makes and works on (2: ADR-0009; 3: ADR-0011; 4: ADR-0012;
#                       5: ADR-0014 E-4, what an endpoint said of its protected places; 6: ADR-0015 decision 7, what
#                       it said it told the person at the machine, in counts; 7: ADR-0016 decisions 1 and 7, the five
#                       things read from each kept line, and the indexes of the timeline and the search; 8: ADR-0017
#                       decision 1, cases - their items, notes and acts; 9: ADR-0018 decisions 9 and 11, the indexes
#                       of the reports by time, and each organisation's own time and the provider's; 10: ADR-0019
#                       decision 11, the output's form, its kind of destination, its path and the record's mark;
#                       11: ADR-0020 decision 19, the reading tokens and their hours' counts; 12: ADR-0021 decision
#                       15, collections, collected lines, the marks of runs' folds and what an endpoint said of them;
#                       13: ADR-0022 decision 20, single sign-on - the setting, its role table, the provider's
#                       allowance, the accounts' ways, the pending starts and the fresh marks)
STEPS = {}            # decision 5: {version: step(connection)} moving a schema of that version to the next
MOVE_COMMAND = "raqib2 server upgrade-store"   # ADR-0017 A-1: the one command that moves a store forward (move())
# ADR-0017 A-1: what each step makes, in the words the move says
STEP_SAID = {1: "the tables of the runs' values and chains (ADR-0009)", 2: "the tables of the output (ADR-0011)",
             3: "the tables of groups and policies (ADR-0012)",
             4: "the table of what an endpoint said of its protected places (ADR-0014)",
             5: "the table of what an endpoint said it told its person (ADR-0015)",
             6: "the table of the five things read from each kept line, filled, and the indexes of the timeline and "
                "the search (ADR-0016)",
             7: "the tables of cases, their items, notes and acts (ADR-0017)",
             8: "the indexes of the reports by time, and the tables of each organisation's own time and the "
                "provider's (ADR-0018)",
             9: "the table of the output's form, its kind of destination, its path and the record's mark, an output "
                "held before keeping the present form, its record sent from now (ADR-0019)",
             10: "the tables of the reading tokens and their hours' counts, a store held before holding none (ADR-0020)",
             11: "the tables of collections and their lines, of the marks of runs' folds and of what an endpoint said of "
                 "collections; marks begin at the move, and what was counted before has none (ADR-0021)",
             12: "the tables of single sign-on - the setting, its role table, the provider's allowance, the accounts' "
                 "ways, the pending starts and the fresh marks; every account held before signs in as before, and no "
                 "organisation's single sign-on is on (ADR-0022)"}
BATCH = 500           # decision 4: the rows of one batch, unless the caller bounds it lower
BATCH_MOST = 10000    # the most a read that takes a limit returns at once
ENROLLED_MOST = 20    # ADR-0029 J-1: the most enrolled_since returns
ENDPOINTS_FIRST = ("silent", "broken", "rest")    # ADR-0029 L-3: the order of endpoints(at=...)
ENDPOINTS_ONLY = ("silent", "broken", "behind", "not_policy")   # L-3, AR-3: the same read's filters, one at a time
ALARMS_ONLY = ("alarms", "high", "medium", "low", "holes")   # ADR-0029 O-5: the filters of events(only=...)
SUPPORTED = ("sqlite", "postgresql")                    # decision 2: the whole suite ran green on a real server
WRITTEN_FOR = ("mysql", "mariadb", "mssql", "oracle")   # decision 2: written for and NOT tested
# decision 4: a copy's order; ADR-0009 C-1: the runs' counts, their values and the heads of the engine's runs too
ORDER = ("tenants", "endpoints", "events", "record", "accounts", "credentials", "findings", "runs", "run_values",
         "chains", "outputs", "output_private",   # ADR-0011: the output (arrives off, A-7), its address's allowance
         "groups", "members", "policies", "policy_said",   # ADR-0012: groups, an endpoint's, policies, what it said
         "places_said",   # ADR-0014 E-4: what an endpoint said of its protected places
         "notices_said",   # ADR-0015 decision 7: what it said it told its person, in counts
         "event_fields",   # ADR-0016 decision 1: the five things read from each kept line, as held
         "cases", "case_items", "case_notes", "case_acts",   # ADR-0017 decision 1: cases, their items, notes and acts
         "tenant_time",   # ADR-0018 decision 11: each organisation's own time
         "output_form",   # ADR-0019 decision 11: the output's form, kind, path and the record's mark (arrives as A-7)
         "read_tokens", "read_hours",   # ADR-0020 decision 19: every reading token arrives ended, with no digest
         "run_marks", "collects_said",   # ADR-0021 decisions 6, 16: the marks of runs' folds, what an endpoint said
         "collections", "collected",   # and collections with their lines, whole (one waiting arrives ended)
         "event_places", "run_last",   # A-4, A-11: a kept line's run and place; a run's last mark
         "sso", "sso_roles", "sso_private", "account_ways")   # ADR-0022 decision 21: single sign-on (arrives off)
KEYS = {"tenants": "tenant", "endpoints": "key", "events": "seq", "event_fields": "seq", "record": "seq",
        "accounts": "key", "credentials": "id", "findings": "seq", "runs": ("endpoint_key", "run"),
        "run_values": ("endpoint_key", "run"), "chains": ("endpoint_key", "run_key"), "outputs": "tenant",
        "output_private": "tenant", "groups": "id", "members": "endpoint_key", "policies": ("group_id", "number"),
        "policy_said": "endpoint_key", "places_said": "endpoint_key",
        "notices_said": "endpoint_key", "cases": "number", "case_items": ("case_number", "kind", "ref"),
        "case_notes": ("case_number", "n"), "case_acts": ("case_number", "n"),
        "tenant_time": "tenant", "output_form": "tenant",
        "read_tokens": "id", "read_hours": ("id", "hour"),
        "run_marks": ("endpoint_key", "run", "count"), "collects_said": "endpoint_key",
        "collections": ("case_number", "number"), "collected": ("case_number", "collection", "place"),
        "event_places": "seq", "run_last": ("endpoint_key", "run"),
        "sso": "tenant", "sso_roles": "key", "sso_private": "tenant", "account_ways": "account_key"}   # a tuple:
#                                                                                       paged by its columns
SMALL = ("tenants", "endpoints", "record", "accounts", "credentials", "findings", "runs", "run_values",
         "chains", "outputs", "output_private", "groups", "members", "policies",
         "policy_said", "places_said", "notices_said",
         "cases", "case_items", "case_notes", "case_acts",
         "tenant_time", "output_form", "read_tokens", "read_hours",
         "run_marks", "collects_said", "collections", "run_last",
         "sso", "sso_roles", "sso_private", "account_ways")   # A-4: row by row; events (and what was read from each, ADR-0016)
#                                                         and collected lines (ADR-0021) by count
NOT_COPIED = ("sessions", "sign-in attempts", "the first-run code",
              "enrolment tokens",   # ADR-0003 A-4 and ADR-0004: what a copy does not carry
              "single sign-on's pending starts and fresh marks")   # ADR-0022 decision 21 (and keys: in no store)
INSTALLATION = ("provider_tenants", "tenant_add", "tenant_named", "first_run_open", "first_run_take", "attempt",
                "attempt_passed", "timer_tenants",   # ADR-0003 A-2, B-1; ADR-0004 decision 5: no tenant first
                # ADR-0008, added by name: the sign-in's finding of its tenant (decisions 1, 2), the directory the
                # master page reads customer by customer (decision 4), and the provider's operators, who belong to
                # no organisation (decisions 3, 5, 6)
                "tenant_signing", "customer_add", "directory", "provider", "provider_add", "provider_take",
                "operator", "operator_add", "operators", "operator_session_add", "operator_session",
                "operator_session_used", "operator_session_end", "operator_enter", "operator_factor_begin",
                "operator_factor_confirm", "operator_factor_use",
                # ADR-0008 Amendment A, added by name: an entry always has its leaving (A-1), what was turned on is
                # turned off and an operator removed (A-2), operators made by codes of their own, and the
                # installation's own record (A-7)
                "operator_entries", "operator_sessions_lapsed", "operator_remove", "operator_factor_off",
                "operator_factor_pending_clear", "operator_code_add", "operator_code_open", "operator_code_take",
                "installation_record_add", "installation_record", "installation_record_check",
                # ADR-0008 Amendment B (B-5), added by name: the new operators' codes listed and withdrawn
                "operator_codes", "operator_code_withdraw",
                # ADR-0008 Amendment C (C-2), added by name: a leaving and an entry, each one write
                "operator_leave", "operator_enter_one",
                # ADR-0018 decisions 6 and 11, added by name: the provider's own time, read and set
                "provider_time", "provider_time_set",
                # ADR-0018 A-6, added by name: an operator's reading of the provider's report, under the hour's bound
                "installation_record_reading")
COPY = ("copy_count", "copy_rows", "copy_put", "copy_heads",   # A-5: the methods the copy alone uses
        "copy_own_rows", "copy_own_put",   # ADR-0008: the installation's own tables the copy follows (OWN)
        "copy_entered")   # ADR-0008 C-4: the sessions entered when the copy was taken   # ADR-0008: the installation's own tables the copy follows (OWN)
OWN = ("provider", "operators", "installation_record",   # ADR-0008: the installation's own tables a copy carries
       "provider_time")   # ADR-0018 decision 6: the provider's own time
SUFFIX = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?\Z")   # ADR-0008 decision 1: an organisation's suffix
PROVIDER_SUFFIX = "provider"   # decision 3: the operators' suffix, which no organisation can take
SPARE_CODES = 10               # decision 6: the codes for one use each, for a lost device
SEALED_MOST = 600              # A-5: a sealed key, as the console's sealing writes it (base64 of a token)
SEALED = re.compile(r"[A-Za-z0-9_=-]{40,600}\Z")
PENDING_MOST = 10 * 60         # A-5: seconds a key made and not confirmed is kept
CODE_DAYS = 7                  # A-6: the days a customer's or an operator's one-time code is good for
CONNECT = {"postgresql": {"client_encoding": "UTF8", "connect_timeout": 2},   # ADR-0023 A-2: a deadline to connect
           "mysql": {"charset": "utf8mb4"},
           "mariadb": {"charset": "utf8mb4"}}   # A-2: what a product needs to give and take Unicode as it is
ENCODING = {"postgresql": ("server_encoding", ("UTF8",))}   # A-2: the encodings a product may say, by kind
MARK = "being copied"   # A-4: the mark of a database a copy is writing
# ADR-0023 (D-10): the installation's directory and a store of each customer's own
MADE_MARK = "being made"   # decision 5: a customer's store made, before the directory names it
#   ADR-0028 C-6: written with when it was begun, after a space, by the database's own clock (_marked_first)
MAKING_SECONDS = 120   # C-6: a making begun less than this ago may still be running: nothing of it is removed
SPLIT_MARK = "being split"   # decision 4: a store or a directory the split is writing, until every one agrees
DIRECTORY_VERSION = 2   # decision 2: the directory's own form (a store of its own, its own steps); 2: A-9's key_id
DIRECTORY_STEPS = {}    # {version: step(connection)}, as STEPS
STORES_FOLDER = "stores"   # decision 1: on SQLite, each customer's store in stores/<tenant id>/ beside the directory
#                            (beside a directory of another file's name than STORE_FILE, in <its name>.stores/)
STORE_FILE = "raqib2.db"   # and its one file there
SERVING, BEING_MADE = "serving", "being made"   # decision 2: a customer's state in the directory (others: P10.2)
DETACHED, DESTROYED = "detached", "destroyed"   # decision 7: set by the acts at the machine alone (store-detach,
#                                               store-destroy); the row's why holds the detach's time, or the day
REMOVED = (DETACHED, DESTROYED)   # decision 7: a customer the console answers as one the directory does not name
LET_GO_SAID = " let go "   # F-5: a detached row's why - "<the detach's time>", then "<it> let go <the console's time>"
EXPORT_MARK = "exported"   # F-8: an export's file carries this mark for good: no opening serves it
CUSTOMER_STATES = (SERVING, BEING_MADE, "not served")   # A-3: the state kept, with its reason (why)
NOT_SERVED = "not served"   # decision 4, E: a customer whose store is missing, older, marked or unreadable (in memory)
POOL, POOL_MORE, POOL_WAIT = 2, 8, 2   # decision 5, Amendment A-2, A-4: a customer's engine on SQLite keeps 2 and opens 8
#                                        more (ten: what the API admits of one customer at once, and two), a connection
#                                        waited for 2 seconds at most (its deadline), then busy
POOL_MOST = POOL + POOL_MORE   # A-4: the connections of one customer's store at once, on every kind
DIRECTORY_POOL = 5      # A-2: the directory's own pool, apart from the customers' bound (README: the server allows more)
UNREACHABLE_PASSES = 2  # A-2: a store not reached at this many timer's passes in a row is not served (unreachable)
OWED_PASS = 50          # A-15: the owed lines of one customer a timer's pass writes at most
NOT_SERVED_KIND = "store not served"   # A-3: the kind of a finding of the installation
KEY_KIND = "customer key"   # A-9: a finding of the installation - a customer's key missing, unreadable or another
PASS_KIND = "customer not passed"   # decision 6: the timer's pass of a customer late or failing
KEY_ID = 16   # A-9: a customer's key known by the first 8 bytes of its SHA-256, in hexadecimal, kept in the directory
OPEN_MOST = 64          # decision 5: customers' engines open at once; the least used closed first
STRANGERS_MOST = 1024   # A-6: tenants named by no directory kept as asked (answered by the store of no tenant, no read)
IDLE_MOST = 10 * 60     # decision 5: seconds an engine unused is kept open (swept by the timer's passes)
CONNECTIONS_MOST = 60   # decision 5: every customer's connection at once on a server of the database's own (not SQLite)
BUSY_SAID = ("busy: no connection of the store came within its wait (ADR-0023 decision 5); nothing was read or "
             "written - ask again")
COUNT_KEY_BYTES = 32    # ruled, D: the key the sign-in counts' digests of names are made with (HMAC-SHA-256)
TESTS_MADE = None       # the tests' own, never the product's (ruled, B): a function (tenant, suffix) -> the URL of an
#                         empty database made for that customer, where the directory is not SQLite and none is named

TENANT_ID = re.compile(r"[0-9a-f]{32}\Z")   # a tenant's id: random, so it says nothing of how many (T-6)
NO_TENANT = "0" * 32  # an id no tenant is given: what a sign-in reads under where its organisation is not known
NAME, WORD, TIME, DIGEST, REASON = 200, 64, 24, 64, 1000   # bounds, in bytes of UTF-8
BIGGEST = 2 ** 63 - 1
CHAIN_FIRST = "first"   # ADR-0009 decision 3: a run's chain value before its first line
DIGEST_ONLY = "only its digest came: the line is on the endpoint"   # ADR-0009 decision 2: a break not sent whole
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
NOT_AN_EVENT = "not an event"   # a break's word for a line that is no event of a run (kept, T-4)
ROLES = ("administrator", "analyst", "auditor")   # ADR-0003 decision 4: an account's one role; the one list of them
BEAT = 60             # ADR-0003 A-5: the beat, in seconds, of an endpoint that never said its own
BEAT_MOST = 7 * 24 * 3600
SILENT_BEATS = 3      # ADR-0003 A-5: silent when last heard more than three of its own beats ago
SESSIONS_MOST = 10    # ADR-0003 B-10: the sessions one account holds; the oldest is ended first
HEX = re.compile(r"[0-9a-f]{32,64}\Z")   # a salt or a digest, in hexadecimal digits
TOKEN_HOURS_MOST = 30 * 24   # ADR-0004 decision 2: a token ends 30 days after its making at most
TOKEN_USES_MOST = 1000       # ADR-0004 decision 2: and is good for 1000 enrolments at most
RUN_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")   # ADR-0004 decision 3: the id of an agent's run of sending
SILENT, HEARD_AGAIN, GAP = "silent", "heard again", "gap"   # ADR-0004 decisions 4 and 5: the server's findings
FILE, ABSENT, ELSEWHERE, UNWRITTEN, BOUNDED = "file", "absent", "run elsewhere", "not written", "bounded"   # A
OTHER_MACHINE, IDENTITY_CHANGED = "another machine", "identity changed"   # ADR-0007 decision 3
IDENTITY_LEFT = "identity left out"   # ADR-0007 A-4: a part of what it said of itself, not of its form, left out
OUTPUT_FAILING, OUTPUT_WELL = "output failing", "output well"   # ADR-0011 decision 5: the output's own, of no endpoint
OUTPUT_ASIDE, OUTPUT_OFF = "output set aside", "output off while failing"   # ADR-0011 A-1, A-7
OUTPUT_KINDS = (OUTPUT_FAILING, OUTPUT_WELL, OUTPUT_ASIDE, OUTPUT_OFF)   # ADR-0011 C-1: of the output: never sent by it
FINDING_KINDS = (SILENT, HEARD_AGAIN, GAP, FILE, ABSENT, ELSEWHERE, UNWRITTEN, BOUNDED, OTHER_MACHINE, IDENTITY_CHANGED,
                 IDENTITY_LEFT, OUTPUT_FAILING, OUTPUT_WELL, OUTPUT_ASIDE, OUTPUT_OFF,
                 "policy", "judging ended", "group not kept",   # ADR-0012 decision 5, A-1, A-6
                 "rules changed by another", "console settings",   # ADR-0013 decision 9; decisions 5, 7
                 "console certificate ending",   # ADR-0013 A-4
                 "rules not the policy's",   # ADR-0014 B-0 (P4.4)
                 "sign-in provider changed", "signed in without the provider",   # ADR-0022 decisions 2, 4, 11
                 "provider's sign-in refused",   # ADR-0022 decision 12
                 "administrator bound to the provider",   # ADR-0022 A-8
                 "sign-in provider silent")   # ADR-0022 B-2 (Q-9): its daily fetch failed in a row - a kind of its own
ANOTHER = "rules changed by another"   # ADR-0013 decision 9: an endpoint says its engine's rules were changed by another
CONSOLE = "console settings"           # ADR-0013 decisions 5, 7: a start of the console that fell back (an alarm)
CONSOLE_ENDING = "console certificate ending"   # A-4: the pair in force has ended, or ends within thirty days
SSO_CHANGED = "sign-in provider changed"   # ADR-0022 decisions 2, 4: turned on, its issuer changed, its addresses moved
SSO_LOCAL = "signed in without the provider"   # decision 11: a break-glass administrator's password while it is on
SSO_REFUSED = "provider's sign-in refused"     # decision 12: a name bound to another sub (an alarm)
SSO_BOUND = "administrator bound to the provider"   # Amendment A-8: an administrator's account's first binding
SSO_SILENT = "sign-in provider silent"   # Amendment B-2 (Q-9): the provider's silence, never "changed" (an alarm)
WAYS = ("local", "break-glass", "provider")    # decisions 11, 12: an account's way (no row: local)
BREAK_GLASS_MOST = 3                           # decision 11: at least one while single sign-on is on, at most three
SSO_PURPOSES = ("sign-in", "fresh")            # decisions 6, 15: what a start is for
SSO_AUTHS = ("client_secret_basic", "client_secret_post")   # decision 3, open choice E: a shared secret alone
SSO_PENDING_MOST = 500                         # decision 19: the live starts of one organisation at most
SSO_PENDING_SECONDS = 10 * 60                  # and the seconds after which a start is swept
SSO_FRESH_SECONDS = 5 * 60                     # decision 15: a fresh mark's life
SUB_MOST = 255                                 # Amendment A-9: the one bound of a sub, the reader's and the store's
SSO_CHECK_ALARM = 2                            # A-11: the daily fetches failed in a row that are a finding, once
SSO_CHECK_WHO = "the server's daily fetch"     # A-11: who the record says fetched the provider's addresses
CHECK_TAKEN = "taken: the addresses confirmed are those the provider names"
CHECK_AGAIN = "single sign-on: the provider's discovery fetched again after %d failure(s) in a row"
# ADR-0013 decision 9: the words in which an endpoint says it (raqib2/service.py: to_catalog, check_placed), read in
# what it says of a refusal; a test holds them to the agent's own
CATALOG_SAID = "brought to the catalog as it comes: "
ANOTHER_SAID = ": changed by another ("
# ADR-0014 B-0 (P4.4; ADR-0012 F-1): an endpoint says that the rules in force are not its policy's - its engine's
# folder not its service's own, or open to others - in words of its own (raqib2/service.py NOT_POLICY, the beat's
# not_policy), which open truly; an agent of 0.20.0 said it in the words of rules changed by another, opening
# NOT_POLICY_BEFORE (service.FOLDER_ANOTHER), and is read as saying the same. A test holds both to the agent's own.
NOT_POLICY = "rules not the policy's"
SAYING_CUT = 200   # ADR-0014 I-8 (F-13): a saying is one whether or not a beat cut it (agent.fitted cuts to 200)
NOT_POLICY_SAID = "the rules in force are not the policy's: "
NOT_POLICY_BEFORE = "brought to the catalog as it comes: NOT, for the engine's folder is not this service's own"
ENDPOINT_CAUSED = (GAP, FILE, ELSEWHERE, BOUNDED, ANOTHER, NOT_POLICY)
IDENTITY_KINDS = (OTHER_MACHINE, IDENTITY_CHANGED, IDENTITY_LEFT)   # A-5: a bound of their own, apart from the gaps'
IDENTITY_AN_HOUR = 10       # A-5: of them, one endpoint's in an hour; and a change at most once an hour
HARDWARE_MOST = 64          # A-5: the hardware addresses, not locally administered, an endpoint was known by
IDENTITY_MOST = 64 * 1024   # ADR-0007: the bytes of what an endpoint says of itself, as the store keeps it
FETCHES_MOST = 5            # A-7: the fetches of a token for one machine (its script and its bundle)   # A-5: the findings an endpoint's own sending causes, bounded
FINDINGS_AN_HOUR = 100   # A-5: of them, one endpoint's in an hour
BEGUN_AGAIN = "(a run begun again)"   # A-1: the run of a head whose agent's run began again: no run's own now
RUNS_A_DAY = 1000        # A-5: the new runs of one endpoint in a day
TICK = 30                # ADR-0004 decision 5: the server's timer, in seconds
STALE = 2 * TICK         # A-6: a last whole pass older than this is said, and a gap longer than it is an absence
HOLD = 6 * 60            # A-6: after an absence no silence is judged for this long: past an agent's longest wait
HOUR, DAY = 3600 * 1000, 24 * 3600 * 1000
NO_POLICY = "none"    # the policy of an endpoint that never said one
# ADR-0011 decision 6: a collector's address as the store keeps it - https, a host name or an address, a port; the
# collector's own path is the sender's, never the caller's
OUTPUT_ADDRESS = re.compile(r"https://(\[[0-9A-Fa-f:.]{2,45}\]|[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?):"
                            r"([1-9][0-9]{0,4})\Z")
OUTPUT_FIELD = 64            # decision 1: the bytes of an index, a source or a source type: a short plain text
OUTPUT_FIELD_TEXT = re.compile(r"[A-Za-z0-9_.:/-]{1,64}\Z")
TRUST_MOST = 48 * 1024       # decision 1: the bytes of a certificate file's text given as the trust
TRUST_BEGIN = "-----BEGIN CERTIFICATE-----"
OUTPUT_WAITS = (60, 120, 300, 900)   # decision 5: seconds before the next try after 1, 2, 3, 4 and more failures
OUTPUT_FAILING_AFTER = 15 * 60       # decision 5: failing this long, in seconds, is a finding of the server's own
OUTPUT_ARRIVES = {"enabled": 0, "failures": 0, "failing_since": None, "said": 0, "next_try": 0, "trial_asked": None,
                  "trial_by": None}   # A-7: how a copy's output arrives (and its marks at the copy's now)
# ADR-0019: the output's form (decision 1: the present one, OCSF as JSON, CEF as text; an output that exists keeps the
# present one), its kind of destination (decision 7: today's collector, or a receiver of an HTTPS POST), a receiver's
# path of plain characters (no query, name-and-password or fragment), and the record's own mark (decision 6)
FORM_PRESENT, FORM_OCSF, FORM_CEF = "raqib2", "ocsf", "cef"
OUTPUT_FORMS = (FORM_PRESENT, FORM_OCSF, FORM_CEF)
KIND_COLLECTOR, KIND_RECEIVER = "collector", "receiver"
DESTINATION_KINDS = (KIND_COLLECTOR, KIND_RECEIVER)
OUTPUT_PATH = re.compile(r"(?:/[A-Za-z0-9_~-][A-Za-z0-9._~-]{0,63}){1,16}\Z")   # each part plain, never . or ..
OUTPUT_UNTOLD = "output change not told"   # decision 6: the destination before did not take the change's line - an
#                                            alarm that leaves by the new (not one of OUTPUT_KINDS)
FINDING_KINDS += (OUTPUT_UNTOLD,)
TOLD = ("address", "kind", "form", "path", "token", "trust", "index", "source", "sourcetype")   # decision 6: what is
#                                            kept of the destination before until it is told (its secret sealed)
OUTPUT_COUNTS = ("unread", "cut", "replaced", "based")   # decision 9: counts of what was sent - lines with a key not
#                       read, values cut, characters replaced, lines sent as a Base Event for what the class lacked
# ADR-0012: groups and policies
ALL = "0" * 32         # decision 1: the id of the group `all`, every tenant's from its making (no row; never removed)
ALL_NAME = "all"       # its name, which no other group of the tenant can take
GROUPS_MOST = 200      # the groups of one tenant, `all` among them: one page shows them all
POLICY_MOST = 1024 * 1024   # decision 2: the bytes of a policy's document
POLICY_WORD = re.compile(r"p([1-9][0-9]{0,17})-([0-9a-f]{12})\Z")   # decision 3: p<number>-<12 hex digits>
POLICY_KINDS = ("change", "back", "copy")   # decision 3: a change; a way back; a policy copied from another group
SAID_OFF_MOST = 128    # A-3: the rules an endpoint's engine reported off or refused, as one beat says them, kept
# ADR-0014 E-4: the protected places an endpoint says, by their labels, kept at most (the engine's own bound for one
# machine), a label's bytes at most (80 characters of the engine's, each four bytes at most), and their two states
PLACES_SAID_MOST, PLACE_LABEL_MOST = 64, 320
PLACE_STATES = ("watched", "not protected")
SAID_WHY_MOST = NAME   # A-3: the bytes of the reason of one of them, kept; past it cut and marked cut
POLICY = "policy"      # decision 5, A-4: a finding of the server's own for each act (an alarm where a rule goes off)
JUDGING = "judging ended"   # A-1: a judging of the tenant's policy ended at its bound (no alarm)
GROUP_LOST = "group not kept"   # A-6: an endpoint in a group the store does not keep (an alarm)
CUT = " [cut here: the record holds the whole line]"   # A-4: where an act's finding is cut, it says so
# ADR-0016: investigation. Decision 1: the five things read from a kept line, by the engine's own form (taken()); a
# thing not read is kept as None and said as not read, never as empty. The rule's form is the engine's own
# (raqib.rules.engine.RULE_ID, raqib.ruleform.ID_MAX), a level one of the engine's (event.SEVERITIES, info, hole), the
# techniques the engine's ids (event.ATTACK_ID) kept between commas as declared ("," where it declared none). A test
# holds each to the engine's.
FIELDS = ("rule", "level", "techniques", "time", "program")   # their names, in the page's and the record's words
RULE_FORM = re.compile(r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+\Z")
RULE_MOST = 48
LEVELS = ("high", "medium", "low", "info", "hole")
TECHNIQUE = re.compile(r"T[0-9]{4}(?:\.[0-9]{3})?\Z")
DECLARED_NONE = ","   # the techniques of a line whose engine declared none (a rule added from the console)
FILL_BATCH = BATCH    # decision 1: the lines held before, filled at the seventh form's step, this many at a time
FILL_TENANTS = BATCH  # and the tenants walked, this many a read
# decision 2: an endpoint's timeline - a span of at most seven days, at most a thousand rows of each source
TIMELINE_DAYS, TIMELINE_MOST = 7, 1000
# decision 3: the search - a span of at most 31 days, the database asked for at most 10000 rows, a page of 200, the
# words of a summary at most 200 bytes
SEARCH_DAYS, SEARCH_ASKED, SEARCH_PAGE, SEARCH_WORDS = 31, 10000, 200, 200
LINE_KINDS = event.KINDS   # decision 3: the kinds of a kept line searched (a line of no event has none)
# A-2: the one written form of a time, in ASCII digits alone (event.TIME's \d takes the digits of every script): a
# span's ends and an engine's own time are taken only in it
TIME_FORM = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z\Z")
# ADR-0017: a case and its export. Decision 1: a named set of one tenant's kept lines, server's findings and runs, with
# notes; open, or closed and never opened again; never deleted. Decision 2: its bounds, and the most one adding names
# of a kind - never more than a page's bounded sources gave (TIMELINE_MOST of each)
CASE_OPEN, CASE_CLOSED = "open", "closed"
CASE_LINES_MOST, CASE_FINDINGS_MOST, CASE_RUNS_MOST = 2000, 2000, 500
CASE_BYTES_MOST = 48 * 1024 * 1024
CASE_ADD_MOST = 2 * TIMELINE_MOST   # a timeline's findings and absences, a thousand of each, in one field
CASE_KINDS = ("line", "finding", "run")
NOTE_MOST = 4000         # decision 1: the bytes of a note, of UTF-8
CASE_NOTES_MOST = 200    # A-4 (F-8): a case's notes at most
# A-6 (F-10): what a case's name and a note refuse beside the controls below 32 - the controls from 127 to 159, and the
# characters that reorder what is read
REORDERING = frozenset("\u061c\u200e\u200f" + "".join(chr(c) for c in range(0x202A, 0x202F)) +
                       "".join(chr(c) for c in range(0x2066, 0x206A)))
# the kinds of a case's acts, each one line of the record written in the act's own transaction
CASE_ACT_KINDS = ("made", "added", "noted", "closed", "made from", "made anew", "exported", "refused")
CASE_EXPORTED = "case exported"   # decision 3: the finding of the server's own that says an export's manifest's digest
FINDING_KINDS += (CASE_EXPORTED,)
FINDINGS_RANGE_MOST = BATCH_MOST   # decision 5: the links of the findings' chain over a case's range an archive holds
IN_MOST = 500                 # the values of one IN of a bounded read
CASE_PARTS = ("lines", "findings", "runs", "notes", "acts", "record")   # what case_part() reads of a case
# ADR-0018 decision 11 (D-21): an organisation's own time - a zone by its name in the common list of zones (the
# standard library's zoneinfo, from the system's own data: a zone the server does not know is refused), and the day its
# week begins (0 Monday to 6 Sunday); UTC and Monday where none was given
ZONE_UTC, WEEK_MONDAY = "UTC", 0
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
ZONE_FORM = re.compile(r"[A-Za-z][A-Za-z0-9_+-]{0,31}(?:/[A-Za-z0-9][A-Za-z0-9_+-]{0,31}){0,2}\Z")
# decision 3: the reads of a report, each bounded - the endpoints and the credentials read of a tenant, the groups of
# a grouped read (past it the table is refused, never cut), the rows of one batch of the record's words
REPORT_ENDPOINTS_MOST = 10000
REPORT_GROUPS_MOST = 100000
REPORT_SIGHT_MOST = 200000    # the rows of one of sight's reads (silences in the span, absences)
REPORT_MEASURE_MOST = 10000000   # A-3: a measure stops at its bound and one more; no bound passes this
REPORT_PARTS = ("alarms", "lines", "breaks", "digests", "holes", "reaches", "gaps", "unwritten", "record", "acts")
REPORT_GROUPED = ("rule", "level", "techniques", "program", "endpoint", "reach_endpoint", "reach_rule", "act_kind")
PLACE_RULES = ("PROTECTED-PATH", "PROTECTED-PATH-UNPLACED")   # ADR-0014 decision 6: the engine's two rules of a reach
SILENCE_KINDS = (SILENT, HEARD_AGAIN)
# ADR-0020 (P7.1): a program reads the console. Decision 3: a reading token is of one tenant and one role (reader); its
# name of plain characters, 1 to 64, one among the tenant's live tokens; its end READ_DAYS after its making by default,
# READ_DAYS_MOST at the longest, never none; the fixed kinds it may read (decision 6); at most READ_TOKENS_MOST live a
# tenant. Decision 15: its longest quiet in hours (at most READ_QUIET_MOST), or the stated choice that no reader is
# expected at set times; past READ_FAILURES_MOST failures of one id in a clock hour, a finding with an alarm
# (READ_FAILED); a quiet passed, a finding with an alarm (READER_QUIET). Decision 5: how a token ended (READ_ENDS), and
# the ended of the last READ_LISTED_DAYS days listed.
READ_KINDS = ("alarms", "findings", "endpoints", "timeline", "cases", "reports")
READ_ID = re.compile(r"[0-9a-f]{32}\Z")
READ_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9 ._-]{0,62}[A-Za-z0-9._-])?\Z")
READ_DAYS, READ_DAYS_MOST = 90, 366
READ_TOKENS_MOST = 20
READ_QUIET_MOST = 24 * 366
READ_FAILURES_MOST = 20
READ_LISTED_DAYS = 90
READ_LATE_STEP, READ_LATE_MOST = 1, 1000   # ADR-0021 A-17 (G-4): a late count's row, a millisecond after its hour
READ_UNUSED_DAYS = 30
READ_ENDED, READ_BY_DATE, READ_BY_COPY = "ended", "its end date", "a copy"   # READ_ENDS: by a person, by its date, by
READ_ENDS = (READ_ENDED, READ_BY_DATE, READ_BY_COPY)                       # a copy (which carries every one ended)
READ_FAILED, READER_QUIET = "reading token tried", "reader stopped reading"
PLACE_SAID = ' in the protected place "'   # the engine's summary's own words before a place's label (T-15)
FINDING_KINDS += (READ_FAILED, READER_QUIET)
# ADR-0021 (P8.1): the collection on request. Decision 6: a mark of a run's fold at every MARK_EVERY-th line it counts
# and at the first line it counts in each clock hour. Decision 5: the bounds, chosen and not measured, each named once
# here (collect.BOUNDS lists them, and README's table is held to that list by a test).
MARK_EVERY = 4096
COLLECT_SPAN_HOURS = 24          # a span: at most this long,
COLLECT_BACK_DAYS = 30           # beginning no earlier than this many days before the asking, ending no later than it
COLLECT_LINES_MOST = 20000       # one collection: its lines,
COLLECT_BYTES_MOST = 8 * 1024 * 1024   # the bytes of its lines,
COLLECT_DIGESTS_MOST = 100000    # and the digests after them for its proof (decision 7)
COLLECTIONS_MOST = 20            # a case's collections
COLLECT_ENDPOINT_MOST = 2        # waiting per endpoint: one in hand and one more
COLLECT_TENANT_MOST = 20         # waiting per tenant
COLLECT_A_DAY = 50               # asked per tenant in any 24 hours by the server's clock
COLLECT_BEGIN_HOURS = 72         # an endpoint that has not begun to answer within this is ended as not answered
COLLECT_GIVE_HOURS = 1           # one that began has this long from its first part to its last
COLLECT_PART_LINES = 500         # a part: its lines,
COLLECT_PART_BYTES = 1024 * 1024   # its body's bytes,
COLLECT_PART_DIGESTS = 10000     # and the digests one part carries
COLLECT_REASON_LEAST, COLLECT_REASON_MOST = 8, 500   # decision 3: a reason's characters
COLLECT_STRAY_AN_HOUR = 100      # decision 12: an endpoint's answers to no request of it written in an hour
COLLECT_WAITING, COLLECT_GIVING = "waiting", "being given"   # a collection's states while it is in hand,
COLLECT_WHOLE, COLLECT_PART, COLLECT_NONE = "given whole", "given in part", "not given"   # and its one end
COLLECT_STATES = (COLLECT_WAITING, COLLECT_GIVING, COLLECT_WHOLE, COLLECT_PART, COLLECT_NONE)
COLLECT_OPEN = (COLLECT_WAITING, COLLECT_GIVING)
PROVED, NOT_AGREE, NOT_PROVED = "proved", "does not agree", "not proved"   # decision 7: a proof's three words
COLLECT_STRAY = "collection answer to no request"   # decision 12: a finding of the server's own for that endpoint
FINDING_KINDS += (COLLECT_STRAY,)
COLLECT_ACT_KINDS = ("collection asked", "collection answered", "collection ended", "collection withdrawn")
CASE_ACT_KINDS += COLLECT_ACT_KINDS
COLLECT_STOP_HOURS = 24   # A-12: an endpoint that said collects and has not said it for this long ends what waits
PROOF_ROW = 128           # A-14: the bytes at most of a row of a collection's proof in an archive (a line's, a digest's)
# decision 5: the one named list of the bounds of a collection - README's table is held to it whole by a test
COLLECT_BOUNDS = (
    ("COLLECT_SPAN_HOURS", COLLECT_SPAN_HOURS, "a span's hours at most"),
    ("COLLECT_BACK_DAYS", COLLECT_BACK_DAYS, "the days before the asking a span may begin, at most"),
    ("COLLECT_LINES_MOST", COLLECT_LINES_MOST, "a collection's lines"),
    ("COLLECT_BYTES_MOST", COLLECT_BYTES_MOST, "a collection's bytes of lines"),
    ("COLLECT_DIGESTS_MOST", COLLECT_DIGESTS_MOST, "the digests after a collection's lines, for its proof"),
    ("COLLECTIONS_MOST", COLLECTIONS_MOST, "a case's collections"),
    ("CASE_BYTES_MOST", CASE_BYTES_MOST, "a case's bytes, of kept and collected lines together"),
    ("COLLECT_ENDPOINT_MOST", COLLECT_ENDPOINT_MOST, "collections waiting of one endpoint: one in hand, one more"),
    ("COLLECT_TENANT_MOST", COLLECT_TENANT_MOST, "collections waiting of one organisation"),
    ("COLLECT_A_DAY", COLLECT_A_DAY, "collections asked by one organisation in any 24 hours"),
    ("COLLECT_BEGIN_HOURS", COLLECT_BEGIN_HOURS, "the hours an endpoint has to begin to answer"),
    ("COLLECT_GIVE_HOURS", COLLECT_GIVE_HOURS, "the hours from a collection's first part to its last"),
    ("COLLECT_PART_LINES", COLLECT_PART_LINES, "a part's lines"),
    ("COLLECT_PART_BYTES", COLLECT_PART_BYTES, "a part's bytes of lines"),
    ("COLLECT_PART_DIGESTS", COLLECT_PART_DIGESTS, "a part's digests"),
    ("COLLECT_REASON_LEAST", COLLECT_REASON_LEAST, "a reason's characters at least"),
    ("COLLECT_REASON_MOST", COLLECT_REASON_MOST, "a reason's characters at most"),
    ("COLLECT_STRAY_AN_HOUR", COLLECT_STRAY_AN_HOUR, "an endpoint's answers to no request written in an hour"),
    ("MARK_EVERY", MARK_EVERY, "the lines of a run between two of its marks, at most (and one each clock hour)"),
    ("COLLECT_STOP_HOURS", COLLECT_STOP_HOURS, "the hours an endpoint that said collects may not say it before what waits is ended"),
    ("PROOF_ROW", PROOF_ROW, "the bytes at most of a row of a collection's proof, counted at the asking"))
# decision 13: the words of what was not given, each a value of its own (words.collect_said says each); those that stop
# a collection short make it given in part, or not given
COLLECT_SAID = ("older", "gaps", "holes", "silence", "prev", "fold", "cut", "backlog", "clock", "run", "file",
                "refused", "withdrawn", "closed", "unanswered", "not taking", "no run", "empty", "digests",
                "alarm missing", "alarms unchecked", "copy", "before", "places", "nothing", "stopped taking",
                "long", "fault")   # ADR-0023 C-12: the agent's own work failed, by its kind
COLLECT_STOPPED = verify.PROOF_STOPS + ("cut",)   # A-10: those the one rule of proof stops on, and a cut

LONG_BYTES = LargeBinary().with_variant(mysql.LONGBLOB(), "mysql", "mariadb")
LONG_TEXT = UnicodeText().with_variant(mysql.LONGTEXT(), "mysql", "mariadb")

metadata = MetaData()             # a customer's store (ADR-0023 decision 1): the tables of one tenant
directory_metadata = MetaData()   # ADR-0023 decision 2: the installation's directory, a store of its own

SCHEMA = Table(
    "raqib2_schema", metadata,
    Column("one", Integer, nullable=False),              # always 1: the table's key, so it holds one row
    Column("version", Integer, nullable=False),
    Column("copying", Unicode(WORD)),                    # None, or MARK while a copy writes this database
    PrimaryKeyConstraint("one", name="raqib2_schema_pk"))

TENANTS = Table(
    "raqib2_tenants", metadata,
    Column("tenant", Unicode(32), nullable=False),
    Column("key", Unicode(DIGEST), nullable=False),      # name_key(name): one tenant of a name, compared exactly
    Column("name", Unicode(NAME), nullable=False),
    Column("made", Unicode(TIME), nullable=False),
    Column("passed", Unicode(TIME)),                     # A-6: the server's timer's last whole pass of the tenant
    Column("hold", BigInteger),                          # A-6: no silence is judged before this millisecond
    Column("suffix", Unicode(WORD), nullable=False),     # ADR-0008 decision 1: its sign-in suffix (SUFFIX)
    Column("factor", Integer, nullable=False, default=0),   # decision 6: 1 - every account must have a second factor
    PrimaryKeyConstraint("tenant", name="raqib2_tenants_pk"),
    UniqueConstraint("key", name="raqib2_tenants_name"),
    UniqueConstraint("suffix", name="raqib2_tenants_suffix"))


def _factor_columns():
    """ADR-0008 decision 6: an account's or an operator's second factor: its key (base32, None: off), a key shown
    and not yet confirmed, the last time step a code was taken at (never twice), and the digests of its spare
    codes (a JSON list)."""
    return [Column("factor_key", Unicode(SEALED_MOST)), Column("factor_pending", Unicode(SEALED_MOST)),
            Column("factor_pending_at", Unicode(TIME)),   # A-5: when the key waiting was made
            Column("factor_step", BigInteger), Column("factor_spare", LONG_TEXT)]

ENDPOINTS = Table(
    "raqib2_endpoints", metadata,
    Column("tenant", Unicode(32), nullable=False),
    Column("key", Unicode(DIGEST), nullable=False),      # name_key(name)
    Column("name", Unicode(NAME), nullable=False),       # the name it gave
    Column("engine", Unicode(WORD), nullable=False),     # the engine's version
    Column("policy", Unicode(WORD), nullable=False),     # the policy's version
    Column("heard", Unicode(TIME), nullable=False),      # when the server last heard it, by the server's clock
    Column("beat", Integer, nullable=False),             # the beat it last said, in seconds (BEAT: never said)
    Column("quiet", BigInteger, nullable=False),         # the millisecond after which it is silent (A-5)
    Column("breaks", Integer, nullable=False),           # the breaks of a chain among its lines held (B-4)
    Column("blind", LONG_TEXT, nullable=False),          # what it cannot see: a JSON list of texts
    Column("silent", Integer, nullable=False, default=0),      # 1: the line of its silence is written (ADR-0004)
    Column("waiting", BigInteger, nullable=False, default=0),  # the lines its agent said wait, at its last beat
    Column("more", Integer, nullable=False, default=0),        # 1: more than waiting (A-7: the count is bounded)
    Column("file", Unicode(REASON)),                           # A-2: what its agent says of the engine's file
    Column("unwritten", BigInteger, nullable=False, default=0),   # A-5: its findings past the bound, not written
    # ADR-0007 decision 2: the last it said of itself, with its time; apart, where the console heard it from
    Column("identity", LONG_TEXT),                       # what it said of itself: JSON (None: never said)
    Column("identity_at", Unicode(TIME)),                # when, by the server's clock
    Column("host", Unicode(NAME)),                       # its host name, as it said (the Fleet's column)
    Column("address", Unicode(WORD)),                    # A-5: the address it reaches the console from, by its
                                                         # own socket's word (the Fleet's column; None: not known)
    Column("identity_digest", Unicode(DIGEST)),          # A-4: the digest of the identity as it last sent it whole
    Column("hardware", LONG_TEXT),                       # A-5: its hardware addresses not locally administered
    Column("identity_unwritten", BigInteger, nullable=False, default=0),   # A-5: identity findings past their bound
    Column("os", Unicode(WORD)),                         # its system, as it said (the Fleet's column)
    Column("origin", Unicode(NAME)),                     # the address the console last heard it from
    Column("origin_at", Unicode(TIME)),                  # when, by the server's clock
    Column("said", LONG_TEXT),                           # what Fleet's search reads: the above, lower case
    PrimaryKeyConstraint("tenant", "key", name="raqib2_endpoints_pk"))

EVENTS = Table(
    "raqib2_events", metadata,
    Column("tenant", Unicode(32), nullable=False),
    Column("seq", BigInteger, nullable=False, autoincrement=False),   # the order of receipt, within the tenant
    Column("endpoint_key", Unicode(DIGEST), nullable=False),   # the endpoint that brought it, never what it says
    Column("endpoint", Unicode(NAME), nullable=False),
    Column("run_key", Unicode(DIGEST)),                  # name_key of [watch.host, watch.run] (None: no event)
    Column("host", Unicode(NAME)),
    Column("run", Unicode(NAME)),
    Column("n", BigInteger),                             # its number in the run
    Column("kind", Unicode(WORD)),                       # the line's kind, where it is an event of a run
    Column("alarm", Integer),                            # 1 where the line says alarm: true (ADR-0003 B-5)
    Column("digest", Unicode(DIGEST), nullable=False),   # raqib.event.digest of the line's bytes
    Column("prev", Unicode(DIGEST)),                     # the line's own prev, where it is a text that fits
    Column("after", Unicode(DIGEST)),                    # the digest of the run's last line held when it came
    Column("broken", Unicode(WORD)),                     # None: it continues its run; else the break's word
    Column("reason", Unicode(REASON)),                   # why, in the engine's own word where it has one
    Column("line", LONG_BYTES, nullable=False),          # the line whole: its bytes, as the engine wrote them
    Column("received", Unicode(TIME), nullable=False),   # the server's time of receipt, beside the line
    PrimaryKeyConstraint("tenant", "seq", name="raqib2_events_pk"),
    UniqueConstraint("tenant", "endpoint_key", "digest", name="raqib2_events_once"),
    Index("raqib2_events_run", "tenant", "endpoint_key", "run_key", "seq"),
    Index("raqib2_events_alarm", "tenant", "alarm", "seq"),
    Index("raqib2_events_runs", "tenant", "run_key"))

RECORD = Table(
    "raqib2_record", metadata,
    Column("tenant", Unicode(32), nullable=False),
    Column("seq", BigInteger, nullable=False, autoincrement=False),
    Column("at", Unicode(TIME), nullable=False),
    Column("who", Unicode(NAME), nullable=False),
    Column("what", LONG_TEXT, nullable=False),
    Column("prev", Unicode(DIGEST), nullable=False),
    Column("digest", Unicode(DIGEST), nullable=False),
    Column("line", LONG_TEXT, nullable=False),           # the entry's one line (ASCII JSON), chained as events are
    PrimaryKeyConstraint("tenant", "seq", name="raqib2_record_pk"))

ACCOUNTS = Table(
    "raqib2_accounts", metadata,
    Column("tenant", Unicode(32), nullable=False),
    Column("key", Unicode(DIGEST), nullable=False),      # name_key(name)
    Column("name", Unicode(NAME), nullable=False),
    Column("role", Unicode(WORD), nullable=False),       # one of ROLES
    Column("kdf", Unicode(WORD), nullable=False),        # how the digest was made: scrypt and its parameters
    Column("salt", Unicode(DIGEST), nullable=False),     # the account's own random salt
    Column("digest", Unicode(DIGEST), nullable=False),   # the password's salted digest, never the password
    Column("made", Unicode(TIME), nullable=False),
    Column("maker", Unicode(NAME), nullable=False),      # who made it
    *_factor_columns(),
    PrimaryKeyConstraint("tenant", "key", name="raqib2_accounts_pk"))

SESSIONS = Table(
    "raqib2_sessions", metadata,
    Column("tenant", Unicode(32), nullable=False),
    Column("digest", Unicode(DIGEST), nullable=False),   # the digest of its cookie's random value, never the value
    Column("account_key", Unicode(DIGEST), nullable=False),
    Column("account", Unicode(NAME), nullable=False),
    Column("form", Unicode(WORD), nullable=False),       # the value every request of it that changes anything carries
    Column("made", Unicode(TIME), nullable=False),
    Column("used", Unicode(TIME), nullable=False),
    Column("pending", Integer, nullable=False, default=0),   # ADR-0008: 1 - the password was right, no code yet
    PrimaryKeyConstraint("tenant", "digest", name="raqib2_sessions_pk"),
    Index("raqib2_sessions_account", "tenant", "account_key", "made"))

OPERATORS = Table(
    "raqib2_operators", directory_metadata, # ADR-0008 decision 3: the installation's own directory
    Column("key", Unicode(DIGEST), nullable=False),      # name_key(name)
    Column("name", Unicode(NAME), nullable=False),
    Column("kdf", Unicode(WORD), nullable=False),
    Column("salt", Unicode(DIGEST), nullable=False),
    Column("digest", Unicode(DIGEST), nullable=False),
    Column("made", Unicode(TIME), nullable=False),
    Column("maker", Unicode(NAME), nullable=False),
    *_factor_columns(),
    PrimaryKeyConstraint("key", name="raqib2_operators_pk"))

OPERATOR_SESSIONS = Table(
    "raqib2_operator_sessions", directory_metadata, # decision 5: bound to no customer, or to one, by one role
    Column("digest", Unicode(DIGEST), nullable=False),
    Column("operator_key", Unicode(DIGEST), nullable=False),
    Column("operator", Unicode(NAME), nullable=False),
    Column("form", Unicode(WORD), nullable=False),
    Column("made", Unicode(TIME), nullable=False),
    Column("used", Unicode(TIME), nullable=False),
    Column("pending", Integer, nullable=False, default=0),
    Column("tenant", Unicode(32)),                       # the customer entered (None: none)
    Column("role", Unicode(WORD)),                       # the role it entered by (None: none)
    Column("reason", Unicode(REASON)),                   # the reason given in words (None: none)
    PrimaryKeyConstraint("digest", name="raqib2_operator_sessions_pk"),
    Index("raqib2_operator_sessions_operator", "operator_key", "made"))

PROVIDER = Table(
    "raqib2_provider", directory_metadata, # decision 3: held only by `server init --provider`
    Column("one", Integer, nullable=False),
    Column("digest", Unicode(DIGEST), nullable=False),   # the first operator's one-time code's digest
    Column("made", Unicode(TIME), nullable=False),
    Column("used", Unicode(TIME)),
    PrimaryKeyConstraint("one", name="raqib2_provider_pk"))

ATTEMPTS = Table(
    "raqib2_attempts", directory_metadata, # ADR-0003 B-1: the installation's, digests alone
    Column("key", Unicode(DIGEST), nullable=False),      # the digest of a source's address, or of the names typed
    Column("failed", Integer, nullable=False),           # the attempts counted since its count began
    Column("last", Unicode(TIME), nullable=False),
    PrimaryKeyConstraint("key", name="raqib2_attempts_pk"))

FIRST_RUN = Table(
    "raqib2_first_run", directory_metadata,
    Column("tenant", Unicode(32), nullable=False),       # the first tenant, named by `raqib2 server init`
    Column("digest", Unicode(DIGEST), nullable=False),   # the one-time code's digest, never the code
    Column("made", Unicode(TIME), nullable=False),
    Column("used", Unicode(TIME)),                       # None while the code is good; once taken it is void
    Column("first", Integer, nullable=False, default=1),   # 1: the installation's own (init); 0: a customer's
    Column("ends", Unicode(TIME)),                       # A-6: a customer's code ends (None: the installation's own)
    Column("withdrawn", Unicode(TIME)),                  # A-6: withdrawn by an operator. ADR-0024 E-1: with used, both
    #                                                      of one time: closed by the console, since an account stood
    PrimaryKeyConstraint("tenant", name="raqib2_first_run_pk"))

OPERATOR_CODES = Table(
    "raqib2_operator_codes", directory_metadata, # A-2: a new operator's one-time code, kept as its digest
    Column("digest", Unicode(DIGEST), nullable=False),
    Column("made", Unicode(TIME), nullable=False),
    Column("ends", Unicode(TIME), nullable=False),
    Column("maker", Unicode(NAME), nullable=False),
    Column("used", Unicode(TIME)),
    Column("taker", Unicode(NAME)),
    PrimaryKeyConstraint("digest", name="raqib2_operator_codes_pk"))

INSTALLATION_RECORD = Table(
    "raqib2_installation_record", directory_metadata, # A-7: the installation's own record, chained as a tenant's
    Column("seq", BigInteger, nullable=False, autoincrement=False),
    Column("at", Unicode(TIME), nullable=False),
    Column("who", Unicode(NAME), nullable=False),
    Column("what", LONG_TEXT, nullable=False),
    Column("prev", Unicode(DIGEST), nullable=False),
    Column("digest", Unicode(DIGEST), nullable=False),
    Column("line", LONG_TEXT, nullable=False),
    PrimaryKeyConstraint("seq", name="raqib2_installation_record_pk"))

# ADR-0023 decision 2: the directory's own tables beside the installation's above - its form, its customers, and the
# lines owed to a customer's record by an act across two stores (decision 5). Nothing of a customer's data.
DIRECTORY = Table(
    "raqib2_directory", directory_metadata,
    Column("one", Integer, nullable=False),              # always 1: the table's key, so it holds one row
    Column("version", Integer, nullable=False),          # DIRECTORY_VERSION
    Column("mark", Unicode(WORD)),                       # None, or MARK / SPLIT_MARK while a copy or a split writes it
    PrimaryKeyConstraint("one", name="raqib2_directory_pk"))

CUSTOMERS = Table(
    "raqib2_customers", directory_metadata,              # decision 2: how the installation knows and finds a customer
    Column("tenant", Unicode(32), nullable=False),
    Column("key", Unicode(DIGEST), nullable=False),      # name_key(name): one customer of a name, compared exactly
    Column("name", Unicode(NAME), nullable=False),
    Column("suffix", Unicode(WORD), nullable=False),     # its sign-in suffix (ADR-0008 decision 1)
    Column("store", LONG_TEXT, nullable=False),          # where its store is: a URL, or on SQLite a path under the
                                                         # directory's own folder (stores/<tenant>/raqib2.db)
    Column("form", Integer),                             # its store's form as last read (None: not read)
    Column("state", Unicode(WORD), nullable=False),      # CUSTOMER_STATES
    Column("why", Unicode(WORD)),                        # A-3: a store not served, why (a word of WHY)
    Column("made", Unicode(TIME), nullable=False),
    PrimaryKeyConstraint("tenant", name="raqib2_customers_pk"),
    UniqueConstraint("key", name="raqib2_customers_name"),
    UniqueConstraint("suffix", name="raqib2_customers_suffix"))

CUSTOMER_KEYS = Table(
    "raqib2_customer_keys", directory_metadata,          # A-9 (the directory's form 2): each customer's key, by its
    Column("tenant", Unicode(32), nullable=False),       # identifier alone, from its making - never the key
    Column("key_id", Unicode(KEY_ID), nullable=False),
    PrimaryKeyConstraint("tenant", name="raqib2_customer_keys_pk"))

INSTALLATION_FINDINGS = Table(
    "raqib2_installation_findings", directory_metadata,  # Amendment A-3: the installation's own findings, each an alarm
    Column("n", BigInteger, nullable=False, autoincrement=False),
    Column("kind", Unicode(WORD), nullable=False),       # NOT_SERVED_KIND, ...
    Column("tenant", Unicode(32), nullable=False),       # the customer it is of
    Column("why", Unicode(WORD), nullable=False),        # its reason, by its kind (a word of WHY)
    Column("first", Unicode(TIME), nullable=False),      # first seen
    Column("last", Unicode(TIME), nullable=False),       # last seen
    Column("ended", Unicode(TIME)),                      # None while open: one open row for a customer and a kind
    PrimaryKeyConstraint("n", name="raqib2_installation_findings_pk"),
    Index("raqib2_installation_findings_open", "tenant", "kind", "ended"))

OWED = Table(
    "raqib2_owed", directory_metadata,                   # decision 5: a line a customer's record is owed, until written
    Column("n", BigInteger, nullable=False, autoincrement=False),
    Column("tenant", Unicode(32), nullable=False),
    Column("at", Unicode(TIME), nullable=False),
    Column("who", Unicode(NAME), nullable=False),
    Column("what", LONG_TEXT, nullable=False),
    PrimaryKeyConstraint("n", name="raqib2_owed_pk"))

TOKENS = Table(
    "raqib2_tokens", metadata,                           # ADR-0004 decision 2: the enrolment tokens
    Column("tenant", Unicode(32), nullable=False),
    Column("digest", Unicode(DIGEST), nullable=False),   # the digest of its random part, never the token
    Column("made", Unicode(TIME), nullable=False),
    Column("maker", Unicode(NAME), nullable=False),
    Column("ends", Unicode(TIME), nullable=False),
    Column("uses", Integer, nullable=False),             # the enrolments it was made for
    Column("used", Integer, nullable=False),             # the enrolments made with it
    Column("withdrawn", Unicode(TIME)),                  # None while it is not withdrawn
    Column("address", Unicode(NAME)),                    # ADR-0007 A-1: a token for one machine: the address chosen
    Column("fetch", Unicode(DIGEST)),                    # A-6: the digest of its script's address's random part
    Column("fetched", Integer, nullable=False, default=0),   # A-7: its script's and its bundle's fetches
    PrimaryKeyConstraint("tenant", "digest", name="raqib2_tokens_pk"))

CREDENTIALS = Table(
    "raqib2_credentials", metadata,                      # ADR-0004 decision 2: one endpoint's credential
    Column("tenant", Unicode(32), nullable=False),
    Column("endpoint_key", Unicode(DIGEST), nullable=False),   # name_key of the endpoint's name
    Column("endpoint", Unicode(NAME), nullable=False),
    Column("id", Unicode(32), nullable=False),           # the credential's id, random, after the tenant's in it
    Column("digest", Unicode(DIGEST), nullable=False),   # the digest of its random part, never the credential
    Column("system", Unicode(WORD), nullable=False),     # the system the endpoint said at its enrolment
    Column("made", Unicode(TIME), nullable=False),
    Column("token", Unicode(DIGEST), nullable=False),    # the digest of the token it was enrolled by
    Column("withdrawn", Unicode(TIME)),                  # None while it is good
    PrimaryKeyConstraint("tenant", "id", name="raqib2_credentials_pk"),   # A-3: a row of its own, by its own id
    Index("raqib2_credentials_endpoint", "tenant", "endpoint_key"))

RUNS = Table(
    "raqib2_runs", metadata,                             # ADR-0004 decision 3: the count held of an agent's run
    Column("tenant", Unicode(32), nullable=False),
    Column("endpoint_key", Unicode(DIGEST), nullable=False),
    Column("run", Unicode(WORD), nullable=False),        # the run's id, as the agent gave it (RUN_ID)
    Column("count", BigInteger, nullable=False),         # the lines of it the server holds, in order from its first
    Column("made", BigInteger, nullable=False),          # A-5: the millisecond it was begun, by the server's clock
    PrimaryKeyConstraint("tenant", "endpoint_key", "run", name="raqib2_runs_pk"))

RUN_VALUES = Table(
    "raqib2_run_values", metadata,                       # ADR-0009 decisions 3, 4: of a run begun at version 2
    Column("tenant", Unicode(32), nullable=False),
    Column("endpoint_key", Unicode(DIGEST), nullable=False),
    Column("run", Unicode(WORD), nullable=False),
    Column("whole", BigInteger, nullable=False),         # of its count, the lines the server holds whole
    Column("chain", Unicode(DIGEST)),                    # chain_value() after its count (None: a gap not proven)
    PrimaryKeyConstraint("tenant", "endpoint_key", "run", name="raqib2_run_values_pk"))

CHAINS = Table(
    "raqib2_chains", metadata,                           # ADR-0009 A-1: the head of a run of the engine
    Column("tenant", Unicode(32), nullable=False),
    Column("endpoint_key", Unicode(DIGEST), nullable=False),
    Column("run_key", Unicode(DIGEST), nullable=False),  # run_key() of the engine's run: one head for the endpoint
    Column("last", Unicode(DIGEST), nullable=False),     # A-1: the digest of the last line of it counted
    Column("run", Unicode(NAME), nullable=False),        # the agent's run that counted it (BEGUN_AGAIN: none now)
    PrimaryKeyConstraint("tenant", "endpoint_key", "run_key", name="raqib2_chains_pk"),
    Index("raqib2_chains_engine", "tenant", "run_key"))

FINDINGS = Table(
    "raqib2_findings", metadata,                         # ADR-0004 decision 5: the server's own findings
    Column("tenant", Unicode(32), nullable=False),
    Column("seq", BigInteger, nullable=False, autoincrement=False),
    Column("at", Unicode(TIME), nullable=False),         # by the server's clock
    Column("kind", Unicode(WORD), nullable=False),       # one of FINDING_KINDS
    Column("endpoint_key", Unicode(DIGEST)),             # None: a finding of the server's own (an absence)
    Column("endpoint", Unicode(NAME)),
    Column("moment", BigInteger, nullable=False),        # millis(at): what the bound of A-5 counts by
    Column("heard", Unicode(TIME)),                      # when it was last heard before (a silence, heard again)
    Column("beat", Integer),                             # its beat then
    Column("detail", Unicode(REASON)),                   # a gap: what the agent said of it
    Column("alarm", Integer, nullable=False),            # 1 but for "heard again"
    Column("prev", Unicode(DIGEST), nullable=False),
    Column("digest", Unicode(DIGEST), nullable=False),
    Column("line", LONG_TEXT, nullable=False),           # the finding's one line (ASCII JSON), chained as events are
    PrimaryKeyConstraint("tenant", "seq", name="raqib2_findings_pk"),
    Index("raqib2_findings_endpoint", "tenant", "endpoint_key", "seq"))

OUTPUTS = Table(
    "raqib2_outputs", metadata,                          # ADR-0011: a tenant's one output to a collector (version 3)
    Column("tenant", Unicode(32), nullable=False),
    Column("address", Unicode(NAME), nullable=False),    # decision 6: OUTPUT_ADDRESS, judged when set
    Column("token", Unicode(SEALED_MOST), nullable=False),   # decision 2: sealed by the server's key, never in plain
    Column("token_at", Unicode(TIME), nullable=False),   # when the token was set
    Column("target_index", Unicode(OUTPUT_FIELD)),       # decision 1: the index, the source and the source type
    Column("source", Unicode(OUTPUT_FIELD)),             # (None: not given)
    Column("sourcetype", Unicode(OUTPUT_FIELD)),
    Column("trust", LONG_TEXT),                          # None: the system's store; else PEM CERTIFICATE blocks
    Column("enabled", Integer, nullable=False),          # 1: on
    Column("set_at", Unicode(TIME), nullable=False),
    Column("set_by", Unicode(NAME), nullable=False),
    Column("events_mark", BigInteger, nullable=False),   # decision 4: the last event's seq sent, by the collector's
    Column("findings_mark", BigInteger, nullable=False),   # word of success; and the last finding's
    Column("failures", Integer, nullable=False),         # decision 5: the failures in a row
    Column("failing_since", Unicode(TIME)),              # the first of them
    Column("failed_at", Unicode(TIME)),                  # the last failure, and its words (bounded, plain text)
    Column("failure", Unicode(REASON)),
    Column("next_try", BigInteger, nullable=False),      # the millisecond before which it is not tried again
    Column("said", Integer, nullable=False),             # 1: the finding of its failing is written
    Column("sent_at", Unicode(TIME)),                    # the collector's last word of success
    Column("settings", Integer, nullable=False),         # A-7: counted up at every setting: a batch read under
                                                         # older settings moves no mark
    Column("trial_asked", Unicode(TIME)),                # A-2: a trial asked on the page, for the timer to send
    Column("trial_by", Unicode(NAME)),                   # who asked it
    Column("trial_at", Unicode(TIME)),                   # the last trial's answer, and when it came
    Column("trial_answer", Unicode(REASON)),
    PrimaryKeyConstraint("tenant", name="raqib2_outputs_pk"))

OUTPUT_PRIVATE = Table(
    "raqib2_output_private", metadata,                   # ADR-0011 A-4: in a provider's installation, whether a
    Column("tenant", Unicode(32), nullable=False),       # private network's address is taken for this customer
    Column("allowed", Integer, nullable=False),          # 1: taken (set by the provider's operator; off until set)
    Column("at", Unicode(TIME), nullable=False),
    Column("by", Unicode(NAME), nullable=False),
    PrimaryKeyConstraint("tenant", name="raqib2_output_private_pk"))

OUTPUT_FORM = Table(
    "raqib2_output_form", metadata,                      # ADR-0019 decision 11 (version 10): beside each output's
    Column("tenant", Unicode(32), nullable=False),       # row, one of its form, its kind and the record's mark
    Column("form", Unicode(WORD), nullable=False),       # decision 1: one of OUTPUT_FORMS
    Column("kind", Unicode(WORD), nullable=False),       # decision 7: one of DESTINATION_KINDS
    Column("path", Unicode(NAME)),                       # a receiver's path (OUTPUT_PATH); None for a collector
    Column("record_mark", BigInteger, nullable=False),   # decision 6: the last line of the record sent
    Column("told", LONG_TEXT),                           # decision 6: the destination before (TOLD, as JSON, its
                                                         # secret sealed), kept until the timer's pass tells it
    Column("told_seq", BigInteger),                      # the record's line of the change that waits to be told
    Column("told_at", Unicode(TIME)),                    # the last telling, and what came of it (plain words)
    Column("told_answer", Unicode(REASON)),
    Column("unread", BigInteger, nullable=False),        # decision 9: OUTPUT_COUNTS, of what was sent with success
    Column("cut", BigInteger, nullable=False),
    Column("replaced", BigInteger, nullable=False),
    Column("based", BigInteger, nullable=False),
    Column("counted_since", Unicode(TIME)),              # A-8: when the counts began (turned on, or the form changed;
    PrimaryKeyConstraint("tenant", name="raqib2_output_form_pk"))   # None: since the tenth form's step)

READ_TOKENS = Table(
    "raqib2_read_tokens", metadata,                      # ADR-0020 decision 19 (version 11): the reading tokens
    Column("tenant", Unicode(32), nullable=False),
    Column("id", Unicode(32), nullable=False),           # random; never given again (decision 5)
    Column("digest", Unicode(DIGEST)),                   # the SHA-256 of its secret, never the token; None in a copy
    Column("name", Unicode(WORD), nullable=False),       # READ_NAME
    Column("maker", Unicode(NAME), nullable=False),
    Column("made", Unicode(TIME), nullable=False),
    Column("ends", Unicode(TIME), nullable=False),
    Column("kinds", Unicode(NAME), nullable=False),      # of READ_KINDS, in their order, joined by commas
    Column("quiet", Integer),                            # its longest quiet in hours; None: no reader at set times
    Column("ended", Unicode(TIME)),                      # None while it is not ended
    Column("ender", Unicode(NAME)),                      # who ended it (None: its date, or a copy)
    Column("end_how", Unicode(WORD)),                    # one of READ_ENDS
    Column("used", Unicode(TIME)),                       # when it last read (the time alone: never from where)
    Column("failures", Integer, nullable=False),         # its secret not right, in the clock hour failed_hour
    Column("failed_hour", Unicode(TIME)),
    Column("failed_said", Unicode(TIME)),                # the hour whose failures' finding was written
    Column("quiet_said", Unicode(TIME)),                 # when its quiet's finding was written; None once it reads
    PrimaryKeyConstraint("tenant", "id", name="raqib2_read_tokens_pk"))

READ_HOURS = Table(
    "raqib2_read_hours", metadata,                       # ADR-0020 decision 16 (version 11): a token's clock hours
    Column("tenant", Unicode(32), nullable=False),
    Column("id", Unicode(32), nullable=False),
    Column("hour", Unicode(TIME), nullable=False),       # the hour's first instant
    Column("kind", Unicode(WORD), nullable=False),       # the kind first read in it
    Column("requests", BigInteger, nullable=False),
    Column("rows", BigInteger, nullable=False),
    Column("refusals", BigInteger, nullable=False),
    Column("said", Integer, nullable=False),             # A-6: 1 once its counts are in the record
    PrimaryKeyConstraint("tenant", "id", "hour", name="raqib2_read_hours_pk"))

GROUPS = Table(
    "raqib2_groups", metadata,                           # ADR-0012 decision 1 (version 4): a tenant's group but `all`
    Column("tenant", Unicode(32), nullable=False),
    Column("id", Unicode(32), nullable=False),           # random, 32 hexadecimal digits; never ALL
    Column("key", Unicode(DIGEST), nullable=False),      # group_key(name): one group of a name, whatever its case
    Column("name", Unicode(NAME), nullable=False),
    Column("made", Unicode(TIME), nullable=False),
    Column("maker", Unicode(NAME), nullable=False),
    PrimaryKeyConstraint("tenant", "id", name="raqib2_groups_pk"),
    UniqueConstraint("tenant", "key", name="raqib2_groups_name"))

MEMBERS = Table(
    "raqib2_members", metadata,                          # decision 1: the group an endpoint was moved to (no row:
    Column("tenant", Unicode(32), nullable=False),       # `all`, where it is until an administrator moves it)
    Column("endpoint_key", Unicode(DIGEST), nullable=False),
    Column("group_id", Unicode(32), nullable=False),     # a group's id, or ALL
    Column("moved", Unicode(TIME), nullable=False),      # when it was moved there
    Column("mover", Unicode(NAME), nullable=False),
    PrimaryKeyConstraint("tenant", "endpoint_key", name="raqib2_members_pk"),
    Index("raqib2_members_group", "tenant", "group_id"))

POLICIES = Table(
    "raqib2_policies", metadata,                         # decisions 2, 3: a group's policy, never changed
    Column("tenant", Unicode(32), nullable=False),
    Column("group_id", Unicode(32), nullable=False),     # its group's id, or ALL
    Column("number", BigInteger, nullable=False, autoincrement=False),   # 1, 2, ... in its group
    Column("word", Unicode(WORD), nullable=False),       # p<number>-<the first 12 hex digits of its document's digest>
    Column("document", LONG_TEXT, nullable=False),       # its document: the fixed bytes, as ASCII text
    Column("digest", Unicode(DIGEST), nullable=False),   # the SHA-256 of those bytes
    Column("made", Unicode(TIME), nullable=False),
    Column("maker", Unicode(NAME), nullable=False),
    Column("reason", Unicode(REASON)),                   # decision 5: the reason given in words (None: none given)
    Column("offs", LONG_TEXT, nullable=False),           # decision 6: {rule: the reason it was turned off} (JSON)
    Column("kind", Unicode(WORD), nullable=False),       # one of POLICY_KINDS
    Column("from_word", Unicode(WORD)),                  # a way back's or a copy's: the word of the policy it holds
    PrimaryKeyConstraint("tenant", "group_id", "number", name="raqib2_policies_pk"),
    Index("raqib2_policies_word", "tenant", "word"))   # A-6: the policy of the word an endpoint holds

POLICY_SAID = Table(
    "raqib2_policy_said", metadata,                      # decision 6: what an endpoint last said of its policy
    Column("tenant", Unicode(32), nullable=False),
    Column("endpoint_key", Unicode(DIGEST), nullable=False),
    Column("takes", Integer, nullable=False),            # 1: its agent said it takes policies (0: it says so no more)
    Column("word", Unicode(WORD), nullable=False),       # the word of the policy it said it holds
    Column("since", Unicode(TIME), nullable=False),      # since when it says that word, by the server's clock
    Column("at", Unicode(TIME), nullable=False),         # its last beat that said it
    Column("off", LONG_TEXT),                            # the rules its engine reported off or refused: a JSON list of
                                                         # {rule, why, cut} (A-3; None: it said no list)
    Column("more", Integer, nullable=False, default=0),  # A-3: rules it said past the bound, or not of their form
    Column("refused_word", Unicode(WORD)),               # the word of a policy its engine refused, as it said (None)
    Column("refused", Unicode(REASON)),                  # its engine's reason
    Column("refused_cut", Integer, nullable=False, default=0),   # A-3: 1 - that reason was cut at REASON bytes
    PrimaryKeyConstraint("tenant", "endpoint_key", name="raqib2_policy_said_pk"))

PLACES_SAID = Table(
    "raqib2_places_said", metadata,                      # ADR-0014 E-4 (version 5): what an endpoint last said of its
    Column("tenant", Unicode(32), nullable=False),       # protected places, beside what it said of its policy
    Column("endpoint_key", Unicode(DIGEST), nullable=False),
    Column("places", LONG_TEXT),                         # a JSON list of {label, state, why, cut} (at most
                                                         # PLACES_SAID_MOST; None: its last beat said no list)
    Column("more", Integer, nullable=False, default=0),  # places it said past the bound, or not of their form
    Column("other", Integer, nullable=False, default=0),   # places of another system it passed over, as it said
    Column("at", Unicode(TIME), nullable=False),         # its last beat
    PrimaryKeyConstraint("tenant", "endpoint_key", name="raqib2_places_said_pk"))

ROAD_COUNTS = ("answered", "refused", "busy", "slow", "gone", "fault")   # P4.5b (A-4): an endpoint's road's

NOTICES_SAID = Table(
    "raqib2_notices_said", metadata,                     # ADR-0015 decision 7 (version 6): what an endpoint last said
    Column("tenant", Unicode(32), nullable=False),       # it told the person at the machine - counts alone, since its
    Column("endpoint_key", Unicode(DIGEST), nullable=False),   # service's start
    Column("made", BigInteger, nullable=False),          # notices made for a person
    Column("policy", BigInteger, nullable=False),        # findings not shown by the policy's word
    Column("nobody", BigInteger, nullable=False),        # findings told to nobody: no person known (rule 4)
    Column("before", BigInteger),                        # P4.5b (A-7): written before its service first looked (None:
                                                         # not said)
    *[Column("road_%s" % key, BigInteger) for key in ROAD_COUNTS],   # P4.5b (A-4): what its road counted (None: not
                                                                     # said)
    Column("since", Unicode(TIME)),                      # its service's start, as it said it (None: not of its form)
    Column("at", Unicode(TIME), nullable=False),         # its last beat that said it
    PrimaryKeyConstraint("tenant", "endpoint_key", name="raqib2_notices_said_pk"))

EVENT_FIELDS = Table(
    "raqib2_event_fields", metadata,                     # ADR-0016 decision 1 (version 7): the five things read from a
    Column("tenant", Unicode(32), nullable=False),       # kept line (taken()), written in the act that keeps it; the
    Column("seq", BigInteger, nullable=False, autoincrement=False),   # line stays the evidence (its EVENTS row)
    Column("rule_id", Unicode(WORD)),                    # the rule's id, of the rule's form (None: not read)
    Column("level", Unicode(WORD)),                      # one of LEVELS (None: not read)
    Column("techniques", Unicode(REASON)),               # ",T1059,T1059.001," as declared; DECLARED_NONE; None: not read
    Column("engine_time", Unicode(TIME)),                # the engine's own time (None: not read)
    Column("program", Unicode(NAME)),                    # the program's name, its subject.image (None: not read)
    PrimaryKeyConstraint("tenant", "seq", name="raqib2_event_fields_pk"),
    Index("raqib2_event_fields_rule", "tenant", "rule_id"),          # decision 7: by rule
    Index("raqib2_event_fields_program", "tenant", "program"))       # and by program

# ADR-0016 decision 7: the indexes the timeline and the search read by, on tables held before - made with the tables
# of a new store, and by the seventh form's step on a store held before (their cost to the taking-in: not measured)
SEVENTH_INDEXES = (
    Index("raqib2_events_endpoint", EVENTS.c.tenant, EVENTS.c.endpoint_key, EVENTS.c.seq),   # by endpoint and order
    Index("raqib2_events_received", EVENTS.c.tenant, EVENTS.c.received),                     # by time of receipt
    Index("raqib2_findings_moment", FINDINGS.c.tenant, FINDINGS.c.endpoint_key, FINDINGS.c.moment),   # by endpoint
    Index("raqib2_runs_made", RUNS.c.tenant, RUNS.c.endpoint_key, RUNS.c.made),                       # and time
    Index("raqib2_record_who", RECORD.c.tenant, RECORD.c.who, RECORD.c.at))   # A-7: an account's lines of an hour

CASES = Table(
    "raqib2_cases", metadata,                            # ADR-0017 decision 1 (version 8): a tenant's case, never
    Column("tenant", Unicode(32), nullable=False),       # deleted: it holds no evidence of its own
    Column("number", BigInteger, nullable=False, autoincrement=False),   # 1, 2, ... within the tenant
    Column("name", Unicode(NAME), nullable=False),
    Column("state", Unicode(WORD), nullable=False),      # CASE_OPEN, or CASE_CLOSED: never opened again
    Column("made", Unicode(TIME), nullable=False),
    Column("maker", Unicode(NAME), nullable=False),
    Column("closed", Unicode(TIME)),                     # when it was closed, and by whom (None: open)
    Column("closer", Unicode(NAME)),
    Column("source", BigInteger),                        # the closed case it was made anew from (None: none)
    Column("lines", BigInteger, nullable=False),         # its items of each kind, counted (decision 2's bounds)
    Column("findings", BigInteger, nullable=False),
    Column("runs", BigInteger, nullable=False),
    Column("size", BigInteger, nullable=False),          # the bytes of its kept lines, as kept
    Column("notes", BigInteger, nullable=False),
    Column("acts", BigInteger, nullable=False),
    Column("exports", BigInteger, nullable=False),       # its exports made: the next one's number is one more
    PrimaryKeyConstraint("tenant", "number", name="raqib2_cases_pk"))

CASE_ITEMS = Table(
    "raqib2_case_items", metadata,                       # decision 2: what a case holds, by its keys in the tenant
    Column("tenant", Unicode(32), nullable=False),
    Column("case_number", BigInteger, nullable=False, autoincrement=False),
    Column("kind", Unicode(WORD), nullable=False),       # one of CASE_KINDS
    Column("ref", Unicode(DIGEST + 1 + WORD), nullable=False),   # "%020d" of a seq; a run's endpoint_key, " ", its id
    Column("seq", BigInteger),                           # a kept line's or a finding's seq (None: a run)
    Column("endpoint_key", Unicode(DIGEST)),             # a run's endpoint, and its name (None: a line or a finding)
    Column("endpoint", Unicode(NAME)),
    Column("run", Unicode(WORD)),                        # a run's id (None: a line or a finding)
    Column("size", BigInteger, nullable=False),          # a kept line's bytes as kept (0: a finding or a run)
    Column("added", Unicode(TIME), nullable=False),
    Column("adder", Unicode(NAME), nullable=False),
    PrimaryKeyConstraint("tenant", "case_number", "kind", "ref", name="raqib2_case_items_pk"),
    Index("raqib2_case_items_seq", "tenant", "case_number", "kind", "seq"))

CASE_NOTES = Table(
    "raqib2_case_notes", metadata,                       # decision 1: a note, added and never changed
    Column("tenant", Unicode(32), nullable=False),
    Column("case_number", BigInteger, nullable=False, autoincrement=False),
    Column("n", BigInteger, nullable=False, autoincrement=False),   # 1, 2, ... within the case
    Column("at", Unicode(TIME), nullable=False),
    Column("who", Unicode(NAME), nullable=False),
    Column("text", LONG_TEXT, nullable=False),           # at most NOTE_MOST bytes; shown as text
    Column("digest", Unicode(DIGEST), nullable=False),   # the SHA-256 of its UTF-8 bytes, as its record line says it
    PrimaryKeyConstraint("tenant", "case_number", "n", name="raqib2_case_notes_pk"))

CASE_ACTS = Table(
    "raqib2_case_acts", metadata,                        # decision 1: each act on a case, by its line of the record
    Column("tenant", Unicode(32), nullable=False),
    Column("case_number", BigInteger, nullable=False, autoincrement=False),
    Column("n", BigInteger, nullable=False, autoincrement=False),   # 1, 2, ... within the case
    Column("at", Unicode(TIME), nullable=False),
    Column("who", Unicode(NAME), nullable=False),
    Column("kind", Unicode(WORD), nullable=False),       # one of CASE_ACT_KINDS
    Column("record_seq", BigInteger, nullable=False),    # its line of the tenant's administrators' record
    Column("export", BigInteger),                        # an export's number, its manifest's SHA-256, its bytes
    Column("digest", Unicode(DIGEST)),
    Column("size", BigInteger),
    PrimaryKeyConstraint("tenant", "case_number", "n", name="raqib2_case_acts_pk"))

TENANT_TIME = Table(
    "raqib2_tenant_time", metadata,                      # ADR-0018 decision 11 (version 9): an organisation's own time
    Column("tenant", Unicode(32), nullable=False),       # (no row: UTC, and the week begins on Monday)
    Column("zone", Unicode(WORD), nullable=False),       # its zone's name in the common list (ZONE_FORM, known here)
    Column("week", Integer, nullable=False),             # the day its week begins: 0 Monday to 6 Sunday (WEEKDAYS)
    Column("at", Unicode(TIME), nullable=False),         # when it was set, and by whom
    Column("by", Unicode(NAME), nullable=False),
    PrimaryKeyConstraint("tenant", name="raqib2_tenant_time_pk"))

PROVIDER_TIME = Table(
    "raqib2_provider_time", directory_metadata, # ADR-0018 decision 6: the provider's own time (the
    Column("one", Integer, nullable=False),              # installation's; no row: UTC and Monday)
    Column("zone", Unicode(WORD), nullable=False),
    Column("week", Integer, nullable=False),
    Column("at", Unicode(TIME), nullable=False),
    Column("by", Unicode(NAME), nullable=False),
    PrimaryKeyConstraint("one", name="raqib2_provider_time_pk"))

# ADR-0018 decision 9: the indexes by time the reports read by, on tables held before - made with the tables of a new
# store, and by the ninth form's step on a store held before (their cost to a write: not measured). The kept lines are
# read by their time of receipt already (SEVENTH_INDEXES).
NINTH_INDEXES = (
    Index("raqib2_findings_time", FINDINGS.c.tenant, FINDINGS.c.moment),     # the server's findings by time
    Index("raqib2_runs_time", RUNS.c.tenant, RUNS.c.made),                   # the runs by their beginning
    Index("raqib2_record_time", RECORD.c.tenant, RECORD.c.at),               # the record by time
    Index("raqib2_case_acts_time", CASE_ACTS.c.tenant, CASE_ACTS.c.at),      # a case's acts by time
    Index("raqib2_installation_record_who", INSTALLATION_RECORD.c.who, INSTALLATION_RECORD.c.at))   # A-6: an
#                                                                    operator's readings of an hour

RUN_MARKS = Table(
    "raqib2_run_marks", metadata,                        # ADR-0021 decision 6 (version 12): a mark of a run's fold -
    Column("tenant", Unicode(32), nullable=False),       # a value, not a line: no line's content is kept by it
    Column("endpoint_key", Unicode(DIGEST), nullable=False),
    Column("run", Unicode(WORD), nullable=False),        # the agent's run
    Column("count", BigInteger, nullable=False, autoincrement=False),   # the lines it had counted at the mark
    Column("fold", Unicode(DIGEST)),                     # its chain value after them (None: not kept)
    Column("at", Unicode(TIME), nullable=False),         # the server's time of the line that made the mark
    Column("moment", BigInteger, nullable=False),        # millis(at)
    PrimaryKeyConstraint("tenant", "endpoint_key", "run", "count", name="raqib2_run_marks_pk"),
    Index("raqib2_run_marks_moment", "tenant", "endpoint_key", "run", "moment"))

COLLECTS_SAID = Table(
    "raqib2_collects_said", metadata,                    # decisions 10, 14, 15: what an endpoint last said of
    Column("tenant", Unicode(32), nullable=False),       # collections (no row: never said - an older agent)
    Column("endpoint_key", Unicode(DIGEST), nullable=False),
    Column("collects", Integer, nullable=False),         # 1: its beat said collects (its service's alone)
    Column("once", Integer, nullable=False),             # A-12: 1 - it said collects at least once
    Column("at", Unicode(TIME), nullable=False),         # since when it says what it says now
    Column("unwritten", BigInteger, nullable=False),     # decision 12: answers to no request past the hour's bound
    PrimaryKeyConstraint("tenant", "endpoint_key", name="raqib2_collects_said_pk"))

COLLECTIONS = Table(
    "raqib2_collections", metadata,                      # decisions 1 to 15: a request, held inside its case
    Column("tenant", Unicode(32), nullable=False),
    Column("case_number", BigInteger, nullable=False, autoincrement=False),
    Column("number", BigInteger, nullable=False, autoincrement=False),   # 1, 2, ... within the case
    Column("id", Unicode(32), nullable=False),           # random; what the endpoint is asked by
    Column("endpoint_key", Unicode(DIGEST), nullable=False),
    Column("endpoint", Unicode(NAME), nullable=False),
    Column("asker", Unicode(NAME), nullable=False),
    Column("asked", Unicode(TIME), nullable=False),
    Column("since", Unicode(TIME), nullable=False),      # the span, by the server's time
    Column("until", Unicode(TIME), nullable=False),
    Column("bounds", Unicode(REASON), nullable=False),   # the bounds it was asked within (JSON)
    Column("reason_digest", Unicode(DIGEST), nullable=False),   # the reason's SHA-256 and characters (its text is a
    Column("reason_size", Integer, nullable=False),             # note of the case)
    Column("run", Unicode(WORD)),                        # the agent's run of the snapshot (None: none was held)
    Column("snapshot", BigInteger, nullable=False),      # decision 6: that run's count at the asking,
    Column("snapshot_fold", Unicode(DIGEST)),            # and its fold (None: not kept)
    Column("place_from", BigInteger),                    # the first place asked (None: chosen by the endpoint's clock)
    Column("place_to", BigInteger, nullable=False),      # the mark (or the snapshot) the proof folds to
    Column("mark_fold", Unicode(DIGEST)),                # its fold (None: not kept)
    Column("low_at", Unicode(TIME)),                     # the server's time of the mark below (None: none)
    Column("high_at", Unicode(TIME)),                    # and of the mark above (None: the snapshot)
    Column("backlog", Integer, nullable=False),          # 1: lines not counted when asked are asked too
    Column("ends", BigInteger, nullable=False),          # the millisecond it is ended by, not answered
    Column("state", Unicode(WORD), nullable=False),      # one of COLLECT_STATES
    Column("said", LONG_TEXT, nullable=False),           # decision 13: the words of what was not given (a JSON list)
    Column("parts", BigInteger, nullable=False),         # the parts taken
    Column("stage", Integer, nullable=False),            # 0 lines, 1 the digests after, 2 not counted when asked
    Column("given_from", BigInteger),                    # the first place given (None: none yet)
    Column("lines", BigInteger, nullable=False),         # the lines given, counted when asked,
    Column("size", BigInteger, nullable=False),          # and the bytes of every line given
    Column("backlog_lines", BigInteger, nullable=False),   # the lines not counted when asked
    Column("digests", BigInteger, nullable=False),       # the digests after the lines
    Column("before", Unicode(DIGEST)),                   # decision 7: the fold before the first line, the agent's word
    Column("fold", Unicode(DIGEST)),                     # that fold carried through what was taken
    Column("after", LONG_TEXT, nullable=False),          # the digests after, one a line
    Column("proof", Unicode(WORD)),                      # PROVED, NOT_AGREE or NOT_PROVED (None: in hand)
    Column("last_part", Unicode(DIGEST)),                # A-9: the digest of the last part taken (a repeat is taken)
    Column("backlog_last", BigInteger),                  # A-9: the last place taken of lines not counted when asked
    Column("begun", Unicode(TIME)),                      # its first part, and its end
    Column("ended", Unicode(TIME)),
    PrimaryKeyConstraint("tenant", "case_number", "number", name="raqib2_collections_pk"),
    UniqueConstraint("tenant", "id", name="raqib2_collections_id"),
    Index("raqib2_collections_endpoint", "tenant", "endpoint_key", "state"),
    Index("raqib2_collections_state", "tenant", "state", "ends"))

EVENT_PLACES = Table(
    "raqib2_event_places", metadata,                     # ADR-0021 A-4: a kept line's agent's run and its place in it,
    Column("tenant", Unicode(32), nullable=False),       # written in the act that keeps it, from the twelfth form on
    Column("seq", BigInteger, nullable=False, autoincrement=False),
    Column("endpoint_key", Unicode(DIGEST), nullable=False),
    Column("run", Unicode(WORD), nullable=False),
    Column("place", BigInteger, nullable=False),
    PrimaryKeyConstraint("tenant", "seq", name="raqib2_event_places_pk"),
    Index("raqib2_event_places_run", "tenant", "endpoint_key", "run", "place"))

RUN_LAST = Table(
    "raqib2_run_last", metadata,                         # ADR-0021 A-11: a run's last mark's moment, read with its count
    Column("tenant", Unicode(32), nullable=False),
    Column("endpoint_key", Unicode(DIGEST), nullable=False),
    Column("run", Unicode(WORD), nullable=False),
    Column("moment", BigInteger, nullable=False),
    PrimaryKeyConstraint("tenant", "endpoint_key", "run", name="raqib2_run_last_pk"))

COLLECTED = Table(
    "raqib2_collected", metadata,                        # decision 2: collected lines, in a table of their own - never
    Column("tenant", Unicode(32), nullable=False),       # in EVENTS; read by their case's page and export alone
    Column("case_number", BigInteger, nullable=False, autoincrement=False),
    Column("collection", BigInteger, nullable=False, autoincrement=False),
    Column("place", BigInteger, nullable=False, autoincrement=False),   # its place in the agent's run
    Column("line", LONG_BYTES, nullable=False),          # exactly as given
    Column("digest", Unicode(DIGEST), nullable=False),   # the SHA-256 of those bytes
    Column("engine_time", Unicode(TIME)),                # the engine's own time (None: not read)
    Column("kind", Unicode(WORD)),                       # the engine's kind (None: not read)
    Column("counted", Integer, nullable=False),          # 1: counted when asked; 0: not (never proved)
    PrimaryKeyConstraint("tenant", "case_number", "collection", "place", name="raqib2_collected_pk"))

SSO = Table(
    "raqib2_sso", metadata,                              # ADR-0022 decisions 2, 3, 4 (version 13): an organisation's
    Column("tenant", Unicode(32), nullable=False),       # one OpenID Connect provider
    Column("issuer", Unicode(REASON), nullable=False),   # as set, kept exactly
    Column("client_id", Unicode(NAME), nullable=False),
    Column("secret", Unicode(SEALED_MOST), nullable=False),   # decision 3: sealed by the server's key, never in plain
    Column("secret_at", Unicode(TIME), nullable=False),
    Column("trust", LONG_TEXT),                          # None: the system's store; else PEM CERTIFICATE blocks
    Column("name_claim", Unicode(NAME), nullable=False),   # decision 12: the claim that names a person
    Column("group_claim", Unicode(NAME)),                # decision 13: the claim that carries roles (None: none)
    Column("scopes", Unicode(NAME), nullable=False),     # decision 1: openid and those chosen, joined by a space
    Column("enabled", Integer, nullable=False),          # 1: on
    Column("authorization", Unicode(REASON), nullable=False),   # decision 4: the addresses confirmed by a person -
    Column("token", Unicode(REASON), nullable=False),    # never the document
    Column("keys", Unicode(REASON), nullable=False),
    Column("iss_sent", Integer, nullable=False),         # 1: the document says iss is sent in the answer (RFC 9207)
    Column("auth", Unicode(WORD), nullable=False),       # the client's authentication: SSO_AUTHS
    Column("confirmed", Unicode(TIME)),                  # when the addresses were confirmed (None: a copy's arrival)
    Column("checked", Unicode(TIME)),                    # decision 4: the timer's last daily fetch
    Column("differs", Unicode(REASON)),                  # what that fetch found changed (None: nothing)
    Column("check_word", Unicode(REASON)),               # A-11: the last fetch's word (taken, differs, or its failure)
    Column("check_failures", Integer, nullable=False, default=0),   # A-11: the fetches failed in a row
    Column("on_since", Unicode(TIME)),                   # A-10: when it was last turned on (None: off)
    Column("set_at", Unicode(TIME), nullable=False),
    Column("set_by", Unicode(NAME), nullable=False),
    PrimaryKeyConstraint("tenant", name="raqib2_sso_pk"))

SSO_ROLES = Table(
    "raqib2_sso_roles", metadata,                        # decision 13: the role table - a value, compared exactly,
    Column("tenant", Unicode(32), nullable=False),       # to one of ROLES
    Column("key", Unicode(DIGEST), nullable=False),      # digest_of(value)
    Column("value", Unicode(NAME), nullable=False),
    Column("role", Unicode(WORD), nullable=False),
    PrimaryKeyConstraint("tenant", "key", name="raqib2_sso_roles_pk"))

SSO_PRIVATE = Table(
    "raqib2_sso_private", metadata,                      # decision 7: in a provider's installation, whether a private
    Column("tenant", Unicode(32), nullable=False),       # network's address is taken for this customer's provider
    Column("allowed", Integer, nullable=False),          # 1: taken (set by the provider's operator; off until set)
    Column("at", Unicode(TIME), nullable=False),
    Column("by", Unicode(NAME), nullable=False),
    PrimaryKeyConstraint("tenant", name="raqib2_sso_private_pk"))

ACCOUNT_WAYS = Table(
    "raqib2_account_ways", metadata,                     # decisions 11, 12: an account's way (no row: local) - its
    Column("tenant", Unicode(32), nullable=False),       # provider's name for the person and its bound iss and sub
    Column("account_key", Unicode(DIGEST), nullable=False),
    Column("way", Unicode(WORD), nullable=False),        # one of WAYS
    Column("provider_name", Unicode(NAME)),              # the name claim's value (may hold @); None but by the provider
    Column("provider_key", Unicode(DIGEST)),             # digest_of(provider_name): one account of it in the tenant
    Column("iss", Unicode(REASON)),                      # bound at the first sign-in, for good (None: not yet)
    Column("sub", Unicode(SUB_MOST)),                    # A-9: one bound of a sub, the reader's (255 bytes)
    Column("subject_key", Unicode(DIGEST)),              # subject_of(iss, sub): one account of it in the tenant
    Column("bound", Unicode(TIME)),
    PrimaryKeyConstraint("tenant", "account_key", name="raqib2_account_ways_pk"),
    Index("raqib2_account_ways_provider", "tenant", "provider_key"),
    Index("raqib2_account_ways_subject", "tenant", "subject_key"))

SSO_PENDING = Table(
    "raqib2_sso_pending", metadata,                      # decision 6: a start waiting for its return - digests alone;
    Column("tenant", Unicode(32), nullable=False),       # the database holds no value that would finish a sign-in
    Column("digest", Unicode(DIGEST), nullable=False),   # digest_of(the row's value, which the binding cookie holds)
    Column("purpose", Unicode(WORD), nullable=False),    # SSO_PURPOSES
    Column("state", Unicode(DIGEST), nullable=False),    # digest_of(state)
    Column("nonce", Unicode(DIGEST), nullable=False),    # digest_of(nonce)
    Column("made", Unicode(TIME), nullable=False),
    Column("moment", BigInteger, nullable=False),        # millis(made)
    Column("act", Unicode(WORD)),                        # decision 15: a fresh sign-in's act (None: a sign-in)
    Column("session", Unicode(DIGEST)),                  # and the session it is for
    Column("counted_org", Unicode(32), nullable=False),  # A-6: what its start counted - the organisation's id (or
    Column("counted_name", Unicode(NAME + WORD), nullable=False),   # NO_TENANT) and the name typed - passed at a
                                                         # sign-in, as a password's success passes its counts
    PrimaryKeyConstraint("tenant", "digest", name="raqib2_sso_pending_pk"),
    Index("raqib2_sso_pending_moment", "tenant", "moment"))

SSO_FRESH = Table(
    "raqib2_sso_fresh", metadata,                        # decision 15: a session's one mark for one act, five minutes,
    Column("tenant", Unicode(32), nullable=False),       # spent once
    Column("session", Unicode(DIGEST), nullable=False),
    Column("act", Unicode(WORD), nullable=False),
    Column("until", BigInteger, nullable=False),         # the millisecond it ends
    PrimaryKeyConstraint("tenant", "session", "act", name="raqib2_sso_fresh_pk"))

TABLES = {"tenants": TENANTS, "endpoints": ENDPOINTS, "events": EVENTS, "record": RECORD, "accounts": ACCOUNTS,
          "credentials": CREDENTIALS, "findings": FINDINGS, "runs": RUNS, "run_values": RUN_VALUES, "chains": CHAINS,
          "outputs": OUTPUTS, "output_private": OUTPUT_PRIVATE, "groups": GROUPS, "members": MEMBERS,
          "policies": POLICIES, "policy_said": POLICY_SAID, "places_said": PLACES_SAID, "notices_said": NOTICES_SAID,
          "event_fields": EVENT_FIELDS, "cases": CASES, "case_items": CASE_ITEMS, "case_notes": CASE_NOTES,
          "case_acts": CASE_ACTS, "tenant_time": TENANT_TIME, "output_form": OUTPUT_FORM,
          "read_tokens": READ_TOKENS, "read_hours": READ_HOURS, "run_marks": RUN_MARKS, "collects_said": COLLECTS_SAID,
          "collections": COLLECTIONS, "collected": COLLECTED, "event_places": EVENT_PLACES, "run_last": RUN_LAST,
          "sso": SSO, "sso_roles": SSO_ROLES, "sso_private": SSO_PRIVATE, "account_ways": ACCOUNT_WAYS}   # ADR-0022

CARRIED = {"tokens": TOKENS}   # ADR-0023, ruled C: carried by the split alone, live (a copy carries none: NOT_COPIED)
KEYS["tokens"] = "digest"
SPLIT_ORDER = ORDER + tuple(CARRIED)   # decision 4: the split's walk, one tenant at a time

UNTENANTED = (SCHEMA.name,)   # ADR-0023: a customer's store holds no table of no tenant but its schema's
# ADR-0023 decision 2: the directory's tables - the installation's own (ADR-0008, ADR-0018 decision 6), and its
# customers, their first administrators' codes and the lines owed to their records; none carries a customer's data
DIRECTORY_TABLES = (DIRECTORY.name, CUSTOMERS.name, CUSTOMER_KEYS.name, OWED.name, INSTALLATION_FINDINGS.name, ATTEMPTS.name, OPERATORS.name, OPERATOR_SESSIONS.name,
                    PROVIDER.name, FIRST_RUN.name, OPERATOR_CODES.name, INSTALLATION_RECORD.name, PROVIDER_TIME.name)
OWN_TABLES = {"provider": (PROVIDER, "one"), "operators": (OPERATORS, "key"),
              "installation_record": (INSTALLATION_RECORD, "seq"), "provider_time": (PROVIDER_TIME, "one"),
              # ADR-0023 decision 4: the split's own - the new operators' codes and the first administrators' codes,
              # moved with the directory (OWN is what a copy carries; SPLIT_OWN what the split does)
              "operator_codes": (OPERATOR_CODES, "digest"), "first_run": (FIRST_RUN, "tenant")}
SPLIT_OWN = OWN + ("operator_codes", "first_run")


class StoreError(Exception):
    """A refusal or a failure of the store, in words that hold no value of another tenant. unsure (ADR-0024 C-5): the
    database failed at a write's commit itself, so that it is not known whether the write was taken; else nothing of
    it was written. closed (ADR-0024 E-1): a first administrator's making not done that found an account standing, and
    closed its code. none (ADR-0024 F-2): an account was looked for after the making was not done, and none stood; else
    nobody looked, or the look itself failed. database_words (ADR-0028 decision 4): what the database itself said of the
    failure, where it said anything - beside the error's own words and never in them (str() is as it was), so that no
    record, journal or answer that keeps those holds it: told() alone says both, on the terminal of a move or a split."""
    unsure = closed = none = False
    database_words = None
    database_held = None   # ADR-0028 B-5: the words told() says where the database's own are held back


DATABASE_WORDS_MOST = 300   # ADR-0028 decision 4: the most of the database's own words said, in characters


# ADR-0028 B-5: the drivers whose own message is said - those of the two databases the gate runs; and the form
# of a code said without its message, of any other
WORDS_OF = ("sqlite3", "psycopg")
CODE_FORM = re.compile(r"-?[0-9]{1,6}|(?=.*[0-9])[0-9A-Z]{5}|[A-Z]{2,4}-[0-9]{1,6}")
HELD_BACK = ("the database's own words are held back: they are said for SQLite and PostgreSQL alone, the two "
             "this number is tested on (ADR-0028 B-5)")


def _with_words(error, exc):
    """ADR-0028 decision 4: the store's error, given what the database itself said of the failure exc - the
    driver's own message in one printable line, cut at its bound, and its code. Never the statement or what it
    was given, which the library's own text of a failure holds; of PostgreSQL's answer its primary message
    alone (its detail holds a row's values; the primary can quote one value that did not fit its column). B-5:
    SQLite's and PostgreSQL's alone - of any other database, written for and not tested, whose message can
    quote what a row holds, the code alone, and that the words are held back. Nothing where the failure is not
    the database's."""
    said = exc.orig if isinstance(exc, DBAPIError) else None
    if said is not None and not any(one.__module__.partition(".")[0] in WORDS_OF for one in type(said).__mro__):
        code = _code_alone(said)
        error.database_held = ("its code is %s; " % code if code else "") + HELD_BACK
    elif said is not None:
        code = getattr(said, "sqlite_errorname", None) or getattr(said, "sqlstate", None)
        said = getattr(getattr(said, "diag", None), "message_primary", None) or str(said)
        said = " ".join("".join(ch if ch.isprintable() else " " for ch in said).split())[:DATABASE_WORDS_MOST]
        error.database_words = " ".join(part for part in (said, "(%s)" % code if code else "") if part) or None
    return error


def _code_alone(said):
    """B-5: the code of a failure of a database not tested, where its driver gives one apart from its message
    (its sqlstate or errno, or the first of what it holds), in a code's form alone; else None. NOT tested on a
    real one."""
    first = said.args[0] if said.args else None
    for one in (getattr(said, "sqlstate", None), getattr(said, "errno", None),
                getattr(first, "full_code", None), first):
        if isinstance(one, (int, str)) and not isinstance(one, bool) and CODE_FORM.fullmatch(str(one)):
            return str(one)
    return None


def told(exc):
    """ADR-0028 decision 4: a store's error in its own words with the database's beside them - or, B-5, that
    they are held back - for the terminal of the one who runs a move or a split at the machine, and for
    nothing that is kept or sent."""
    said, held = getattr(exc, "database_words", None), getattr(exc, "database_held", None)
    if said:
        return "%s; the database's own words: \"%s\"" % (exc, said)
    return "%s; %s" % (exc, held) if held else str(exc)


class NotOpen(StoreError):
    """No first run is open with the code given (ADR-0008 A-6): one refusal, which says nothing of why; nothing was
    changed. ADR-0024 E-2: apart from a store that failed, whose code was not judged by it."""


class Stands(StoreError):
    """ADR-0023 C-10, ADR-0024 E-2: a first administrator asked where the customer holds an account already: none was
    made."""


class NameHeld(StoreError):
    """An operator of that name is held already: nothing was changed (ADR-0024 E-2: a code given with it was right)."""


class Unknown(StoreError):
    """What was asked for is not the tenant's own (or is not there): the two are one answer."""


class Conflict(StoreError):
    """A write the database did not take now (another wrote at the same moment, or it was busy): nothing of it was
    written; ask again (A-1) - unless it failed at the commit itself (unsure, ADR-0024 C-5): then it is not known
    whether it was taken, and its words say so and where to look."""


class Refused(StoreError):
    """An enrolment token not known, not right, ended, withdrawn or used up: one answer, which says not which."""


class Withdrawn(StoreError):
    """The credential a request was bound by is withdrawn now: it takes no line (A-3)."""


class Enrolled(StoreError):
    """An endpoint of that name is enrolled: its credential is withdrawn on its page before the name is again."""


class Older(StoreError):
    """A store of an older form: refused by every opening; moved forward by move() alone (ADR-0017 A-1)."""


class Empty(StoreError):
    """The database holds no store (ADR-0017 A-1: a store is made there by `raqib2 server init`, never moved)."""


class Stale(StoreError):
    """ADR-0012: a group's policy was made anew since the one a change was judged against: nothing was kept."""


class Closed(StoreError):
    """ADR-0017 decision 1: the case is closed - it takes nothing more and is not opened again; nothing was written."""


class Waits(StoreError):
    """ADR-0019 decision 6: a change of the output's destination waits already to be told to the destination before;
    another such change is taken after the timer's pass has told it. Nothing was written."""


class SecretNeeded(StoreError):
    """ADR-0019 A-4: a change of the output's address (its name, port or path), its kind of destination or the
    authority it trusts, with no secret entered in the same act: the secret held is never sent to a destination it
    was not entered for. Nothing was written."""


class TokenNone(SecretNeeded):
    """ADR-0029 AK-3, AL-2: no token given where the output holds none, and the output would be left on - or its
    destination or trust changed, which asks for its secret whether it is left on or off. Nothing was written."""


class BreakGlass(StoreError):
    """ADR-0022 decision 11: single sign-on turned on with no break-glass administrator, or an act that would leave
    none while it is on (a mark taken away, a factor turned off or reset, a role lowered), or a fourth: nothing was
    written."""


class NotBound(StoreError):
    """ADR-0022 decision 12, A-9: an account not bound to a subject of the provider now - bound already, or the subject
    another account's (two first sign-ins of one name at once): nothing was written."""


class LastAdministrator(StoreError):
    """ADR-0024 decisions 3, 4: a role lowered or an account removed that would leave the organisation no account of
    the administrator's role: nothing was written."""


class ByProvider(StoreError):
    """ADR-0024 decisions 2, 3: an account that comes by the provider - its role set at each of its sign-ins, and no
    password anyone knows - asked a role by hand or a password: nothing was written."""


class Busy(Conflict):
    """ADR-0023 decision 5: no connection of the customer's store came within its wait (the engine's pool, or the
    installation's count of connections): nothing was read or written; ask again."""


class NotServed(StoreError):
    """ADR-0023 decision 4 (ruled, E): the customer's store is missing, older, marked or cannot be read: none of its
    calls is answered until it is served again; every other customer is served. Its words name no other customer."""


class Elsewhere(StoreError):
    """ADR-0023 decision 5 (T-6): a call of another tenant made of a customer's own store, or a call of the
    installation's made of a customer's store or of a customer's made of the directory - a wrong route, refused before
    anything is read or written."""


class Late(StoreError):
    """ADR-0023 F-10 (T-1): a reading's line whose read's deadline fell before it was kept - undone, nothing written."""


class _Judged(Exception):
    """F-4: a write made to be judged and undone (sealed_put's judge)."""


class Removed(StoreError):
    """ADR-0023 F-5: an act of a customer detached or destroyed, refused by its directory row's state."""


REMOVED_SAID = "the customer is detached or destroyed: refused, nothing was changed (ADR-0023 decision 7)"


class Uncounted(RuntimeError):
    """ADR-0023 I-1: a customer's store given or kept by the console outside the count of the calls running on it - a
    fault of the code, never of the database: refused before anything is read or written. Not a StoreError, so that
    no road takes it for a store's own answer."""


class BeingMade(StoreError):
    """ADR-0028 C-6: a making of that place, or of a customer of that name, was begun less than MAKING_SECONDS
    ago and may still be running: nothing was removed or made. seconds: how long to wait before it is asked
    again."""
    seconds = 0


class Taken(StoreError):
    """ADR-0028 D-5: a making whose place another run took, or which another run finished: what this run made,
    or the code it was given, is not its own any more, and no code of it is shown."""


class AtItsPlace(StoreError):
    """ADR-0028 C-7: an adding refused at the place of its store: what lies there no making marked, or it
    cannot be read; it was not touched."""


class NeedsDatabase(StoreError):
    """ADR-0023 (ruled, B): a customer on a database server is added only with a database made beforehand at the
    machine and named by a command; nothing was made."""


class Unreachable(StoreError):
    """Amendment A-2: a database whose first connection failed (or came not within its deadline): answered busy, and
    not served only where it is not reached at UNREACHABLE_PASSES timer's passes in a row."""


class Unsplit(StoreError):
    """ADR-0023 decisions 4 and 9: the database holds a store of the form held before the split - every organisation
    in one store. No console opens it: `raqib2 server split-store` moves it, once."""


class Bound(StoreError):
    """ADR-0017 decision 2: an adding that would take a case past a bound (what: "lines", "findings", "runs" or
    "size"; most: the bound): nothing of it was added."""

    def __init__(self, what, most):
        super().__init__("past the case's bound of %s (%d): nothing was added" % (what, most))
        self.what, self.most = what, most


def new_tenant_id():
    """A new tenant's id: 32 random hexadecimal digits, which say nothing of how many tenants there are."""
    return secrets.token_hex(16)


def digest_of(text):
    """The digest of a text's UTF-8 bytes: what the store keeps of a code or a session's value, and the key a name
    is unique on (A-3)."""
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()


def name_key(name):
    return digest_of(name)


def suffix_of(name):
    """ADR-0008 decision 1: the sign-in suffix made from an organisation's name where none is said - small letters,
    digits and hyphens, at most 32; never the operators' own."""
    text = re.sub(r"[^a-z0-9]+", "-", name.lower() if isinstance(name, str) else "").strip("-")[:32].strip("-")
    text = text or "organisation"
    return "the-" + text if text == PROVIDER_SUFFIX else text


def run_key(host, run):
    return digest_of(json.dumps([host, run], ensure_ascii=True))


def kind(url):
    """The kind of database a URL names (sqlite, postgresql, ...), or StoreError where it names none."""
    return _url(url).get_backend_name()


def millis(at):
    """A time of the one written form, in milliseconds since 1970 (the civil calendar worked by hand: no clock)."""
    _time(at, "at")
    y, mo, d = int(at[0:4]), int(at[5:7]), int(at[8:10])
    y -= mo <= 2
    era = y // 400
    yoe = y - era * 400
    doy = (153 * (mo + (-3 if mo > 2 else 9)) + 2) // 5 + d - 1
    days = era * 146097 + yoe * 365 + yoe // 4 - yoe // 100 + doy - 719468
    return ((days * 24 + int(at[11:13])) * 60 + int(at[14:16])) * 60000 + int(at[17:19]) * 1000 + int(at[20:23])


# --- opening ---------------------------------------------------------------------------------------------------

def open(url, made=None):
    """ADR-0023 decision 1: the installation at url - its directory, made where the database holds none (decision 5),
    and each customer's store found by it (Stores). ADR-0017 A-1: a directory of an older form is refused (Older); a
    store held before the split (every organisation in one) is refused (Unsplit), naming the one command that moves it.
    made: where the directory is not SQLite, the URL of an empty database made beforehand for a new customer."""
    engine = _engine(url)
    try:
        def work():
            held = _held(engine)
            if held == "single":
                raise Unsplit(UNSPLIT_SAID)
            if held == "customer":
                raise StoreError("the database holds one customer's store, not an installation's directory")
            if held == "empty":   # ADR-0028 B-4: marked first, its mark taken off last
                marked = []
                version = _directory_made(engine, mark=MADE_MARK, marked=marked)
                _directory_unmarked(engine, marked[0])
                return version
            return _directory_form(engine)
        version = _guard(work)
    except BaseException:
        engine.dispose()
        raise
    return _stores(Directory(engine, version), url, made)


def open_acts(url, made=None):
    """ADR-0023 F-1: the installation's directory alone, to be written by an act at the machine - no customer's store
    opened at its opening, none finished or looked at; the act opens its one customer's store itself. made: as
    open's (the adding of a customer, ADR-0028 B-4)."""
    _held_file(url)
    engine = _engine(url)
    try:
        def work():
            held = _held(engine)
            if held == "single":
                raise Unsplit(UNSPLIT_SAID)
            if held == "empty":
                raise Empty("the database holds no installation's directory")
            if held != "directory":
                raise StoreError("the database holds one customer's store, not an installation's directory")
            return _directory_form(engine)
        version = _guard(work)
    except BaseException:
        engine.dispose()
        raise
    directory = Directory(engine, version)
    try:
        return Stores(directory, url, made, walk=False)
    except BaseException:
        directory.close()
        raise


def export_marked(target):
    """F-8: an export's file marked as an export for good (in place of the copy's mark it was written under), so that
    no opening of the product serves it."""
    def work():
        with target._engine.begin() as c:
            done = c.execute(update(SCHEMA).where(SCHEMA.c.one == 1, SCHEMA.c.copying == MARK).values(
                copying=EXPORT_MARK))
            if done.rowcount != 1:
                raise StoreError("the export's file is not marked as being written")
    _guard(work)


SESSION_ENDING = ("a command run just before, whose own session is still ending at the server, is another cause: run it "
                  "again")   # ADR-0023 I-5 (6): no wait is put in any act


def sessions_on(url):
    """F-5, destroy on a database server: the other sessions on the customer's database (as the split counts them);
    0 on SQLite, which keeps no such list. Amendment H-5: read on the very connection the engine first made - one
    connection held from the encoding's read to the count (StaticPool) - so that no session of the act's own is ever
    ending when the count is read. No wait and no retry."""
    if _url(url).get_backend_name() == "sqlite":
        return 0
    engine = _engine(url, customer=True, one=True)
    try:
        return _guard(lambda: others(engine))
    finally:
        engine.dispose()


class Unread(StoreError):
    """N-6 (S-6): the database library could not read what lies there (the kind of its failure said) - not known to be
    another's, nor to hold no table."""


def customer_holds(url, tenant):
    """F-7 (S-1): whether the database at url holds this customer's store alone (its one tenant row, whatever its form
    or mark) - read, nothing changed; None where it holds no store (removed already). N-6: Unread where the library
    itself failed to read it; StoreError where it holds what the product did not write."""
    try:
        _held_file(url)
    except Empty:
        return None
    parsed = _url(url)
    engine = _engine("sqlite:///file:%s?mode=ro&uri=true" % os.path.abspath(parsed.database)
                     if parsed.get_backend_name() == "sqlite" else url, read_only=True)
    try:
        def work():
            held = _held(engine)
            if held == "empty":
                return None
            if held != "customer":
                return False
            with engine.connect() as c:
                return list(c.execute(select(TENANTS.c.tenant).limit(2)).scalars()) == [tenant]

        def read():   # N-6: a failure of the library is said as not read, never as what another wrote
            try:
                return work()
            except (StoreError, PoolTimeout):
                raise
            except SQLAlchemyError as exc:
                raise Unread("the database could not be read (%s)" % type(exc).__name__) from None
        return _guard(read)
    finally:
        engine.dispose()


LOCKED = {"sqlite": "BEGIN EXCLUSIVE"}   # H-3 (S-2), I-5 (7): one of BY_HAND's five, by kind - the statement that holds a
#                                       customer's SQLite store's exclusive lock at its destroy; none on a server


NEEDS_DATABASE = ("a customer's database on a server of the database's own is made beforehand at the machine "
                  "and named by `raqib2 server customer-add --stores-file` (ADR-0023, ruled B); nothing was "
                  "made")


def _address_judged(where):
    """ADR-0023 A-17: the address given for a customer's database, which holds no password; or StoreError."""
    if _url(where).password is not None or "password" in _url(where).query:
        raise StoreError("a customer's database address holds no password: give an entry of the database's own "
                         "password file of the service's user, or one with no password (ADR-0023 A-17); "
                         "nothing was made")
    return where


def _needs_database(suffix):
    """ADR-0028 D-4: NeedsDatabase, naming the suffix whose line was sought and not found."""
    return NeedsDatabase(NEEDS_DATABASE if suffix is None else "no database is named for the suffix %s: %s" % (
        suffix, NEEDS_DATABASE))


def _same_place(one, other):
    """ADR-0028 D-1: whether two addresses name one place - word for word, or by one host, one port (or none in
    both) and one database, whatever their users, their options and their drivers. It tells the place alone: a
    making connects by the address given now, whole, and never by the one a row kept."""
    def place(parsed):
        host = parsed.host
        if not isinstance(host, str) or not host or host.startswith("/") or "," in host or not parsed.database:
            return None   # K-3: a server, or a database, named another way: not known to be the same
        if any(name in parsed.query for name in SERVER_ELSEWHERE + ("dbname",)):
            return None
        return parsed.get_backend_name(), host.lower(), parsed.port, parsed.database
    a, b = _url(one), _url(other)
    return a == b or (place(a) is not None and place(a) == place(b))


class _Locked:
    """H-3 (S-2): a customer's SQLite store held under its exclusive lock - let go by close() (its rollback)."""

    def __init__(self, engine, connection):
        self._engine, self._connection = engine, connection

    def close(self):
        """M-8: a failure of the database library here is a StoreError (said in the act's words, never a trace)."""
        if self._connection is not None:
            connection, self._connection = self._connection, None
            try:
                _guard(connection.close)
            finally:
                _guard(self._engine.dispose)


def store_locked(url, tenant):
    """H-3 (S-2): destroy on SQLite - the customer's store file held under its exclusive lock (LOCKED, no wait), and
    checked under it, on the same connection, as this customer's store alone; the act closes what is returned after the
    removal. StoreError where the lock cannot be had now (another connection reads or writes the file) or the file is
    not this customer's alone; nothing changed."""
    path = os.path.abspath(_url(url).database)
    if not os.path.exists(path):
        raise StoreError("its store's file is not there")
    engine = _engine("sqlite:///file:%s?mode=rw&uri=true" % path, wait=0)
    c = None
    try:
        c = engine.connect()
        try:
            _by_hand(c, "LOCKED", "sqlite")
        except Exception:
            raise StoreError("its store's exclusive lock cannot be had: another connection holds the file (is a "
                             "console still reading it?); nothing was removed") from None
        try:
            held = list(c.execute(select(TENANTS.c.tenant).limit(2)).scalars())
            names = inspect(c).get_table_names()
        except SQLAlchemyError as exc:
            raise StoreError("its store cannot be read under its lock (%s)" % type(exc).__name__) from None
        if held != [tenant] or DIRECTORY.name in names:
            raise StoreError("its file holds what is not its own store alone, read under its lock: not touched")
    except BaseException:
        if c is not None:
            c.close()
        engine.dispose()
        raise
    return _Locked(engine, c)


def detached_at(why):
    """F-5: the time of a detach, from a detached row's why."""
    return (why or "").split(LET_GO_SAID)[0]


def let_go_at(why):
    """F-5: the time a console wrote that it let go of a detached store, or None."""
    parts = (why or "").split(LET_GO_SAID)
    return parts[1] if len(parts) == 2 else None


UNSPLIT_SAID = ("the database holds a store of the form held before ADR-0023 - every organisation in one store: no "
                "console opens it. It is moved once, with the console stopped, by `raqib2 server split-store "
                "--cannot-be-undone`, which keeps it as it is beside the new stores")


def _stores(directory, url, made):
    try:
        return Stores(directory, url, made)
    except BaseException:
        directory.close()
        raise


def _there(url):
    """Whether a SQLite file is there at url (a link that leads nowhere among them); False for another kind."""
    parsed = _url(url)
    return parsed.get_backend_name() == "sqlite" and os.path.lexists(parsed.database or "")


def _held_file(url):
    """A SQLite file that is not there is not made by a reading: Empty, before an engine is made."""
    parsed = _url(url)
    if parsed.get_backend_name() == "sqlite" and parsed.database not in (None, "", ":memory:") and not (
            os.path.exists(parsed.database)):
        raise Empty("no database is at the source (a SQLite file that is not there is not made)")


def form_of(url):
    """ADR-0017 A-1: the form (the schema's version) of the store at url, read and nothing changed - for the
    installer to learn before it replaces anything. Empty where the database holds no store; StoreError where it
    holds another's tables, is marked by a copy, or is newer than this code."""
    _held_file(url)
    engine = _engine(url)
    try:
        return _guard(lambda: _form(engine))
    finally:
        engine.dispose()


def move(url, said):
    """ADR-0017 A-1: the one road that moves a store forward - each step from STEPS in a transaction of its own,
    said after it by said(from, to, what it filled or None). Refuses (before any step) a database that holds no store
    (Empty), another's tables, a store marked by a copy, and one newer than this code. A step that fails leaves the
    store at the form before it, and the steps before it are kept. ADR-0018 A-10 (G-2), measured: on PostgreSQL the
    failed step is undone whole; on SQLite its driver begins no transaction before a table or an index is made, so the
    tables and indexes it had made may be left (each made where it is not there: running the move again is
    harmless). Returns (the form found, the form now)."""
    _held_file(url)
    engine = _engine(url)
    try:
        def work():
            found = _form(engine)
            version = found
            while version < VERSION:
                step = STEPS.get(version)
                if step is None:
                    raise StoreError("no step moves a schema of version %d forward" % version)
                with engine.begin() as c:
                    got = step(c)
                    c.execute(update(SCHEMA).where(SCHEMA.c.one == 1).values(version=version + 1))
                said(version, version + 1, got)
                version += 1
            return found, version
        return _guard(work)
    finally:
        engine.dispose()


STATISTICS = {"sqlite": "ANALYZE", "postgresql": "ANALYZE"}   # ADR-0020 A-11, I-5 (7): one of BY_HAND's five, by kind


def statistics(url):
    """ADR-0020 A-11 (Q-13): the database at url asked to read its statistics, as the end of a move and of a copy's
    putting-in - STATISTICS, one of the five statements this module writes by hand (BY_HAND), by the kind of
    database. Returns None where it was asked; else the words of why not (its kind, or a failure by its kind alone). It
    changes nothing held."""
    try:
        engine = _engine(url)
    except StoreError as exc:
        return "the database could not be reached to read its statistics (%s)" % exc
    try:
        if STATISTICS.get(engine.dialect.name) is None:
            return "the database of the kind %s was not asked to read its statistics: written for, not tested" % (
                engine.dialect.name)
        with engine.begin() as c:
            _by_hand(c, "STATISTICS", engine.dialect.name)
        return None
    except SQLAlchemyError as exc:
        return "the database could not read its statistics (%s)" % type(exc).__name__
    finally:
        engine.dispose()


def named(url):
    """ADR-0017 A-1: the database a URL names, in words that hold no user and no password: a SQLite file by its
    path; another by its kind, its host, its port and its database's name."""
    parsed = _url(url)
    kind = parsed.get_backend_name()
    if kind == "sqlite":
        return "the SQLite file %s" % (parsed.database or "in memory")
    host = parsed.host or parsed.query.get("host")   # a host may be given in the URL's query, as libpq takes it
    host = host if isinstance(host, str) and host else "the local host"
    return "the %s database %s on %s%s" % (kind, parsed.database or "(its default)", host,
                                          ":%d" % parsed.port if parsed.port else "")


def open_source(url, made=None):
    """The installation at url opened to be read (a copy's source, decision 4): it makes nothing, moves nothing forward,
    creates no file, and every method that writes refuses before it reaches the database - its directory's and every
    customer's store's. A store held before the split is refused (Unsplit)."""
    _held_file(url)
    engine = _engine(url)
    try:
        def work():
            held = _held(engine)
            if held == "single":
                raise Unsplit(UNSPLIT_SAID)
            if held == "empty":
                raise Empty("the database holds no store")
            if held != "directory":
                raise StoreError("the database holds one customer's store, not an installation's directory")
            return _directory_form(engine)
        version = _guard(work)
    except BaseException:
        engine.dispose()
        raise
    return _stores(Directory(engine, version, read_only=True), url, made)


def open_empty(url, made=None, mark=MARK):
    """The installation at url, made in a database that holds no table at all (a copy's target, decision 4): its
    directory marked as being copied into until copied() (A-4), and each customer's store made, marked, as its tenant's
    row is put; it is the only installation that may put rows as they were (copy_put)."""
    there = _there(url)
    engine = _engine(url)
    try:
        def work():
            held = inspect(engine).get_table_names()
            if held:
                raise StoreError("the target is not empty: it holds %d table(s); nothing was written" % len(held))
            return _directory_made(engine, mark=mark)
        version = _guard(work)
    except BaseException:
        engine.dispose()
        if mark == SPLIT_MARK and not there:   # ADR-0028 A-4
            _unmade(url)
        raise
    return _stores(Directory(engine, version, copying=True), url, made)


def link_refused(url):
    """ADR-0028 C-5: a link at the place of an installation's directory is no file a making made, and none it
    makes through: refused before anything is read, and named."""
    parsed = _url(url)
    if parsed.get_backend_name() == "sqlite" and os.path.islink(parsed.database or ""):
        raise StoreError("%s is a link: it is not read, not removed and not written through; an installation "
                         "is made in a file of its own" % named(url))


def make(url, made=None, whole=True, address=None, left=None, suffix=None):
    """The installation made anew in a database that holds no table at all (`raqib2 server init`, ADR-0003 decision
    3): its directory, and no customer yet; a database that holds any table is refused, so that an installation is
    made, and its first-run code kept, once. ADR-0028 B-4: its mark ("being made") is the first thing written,
    and is taken off last; what a making that did not end left is known by it, removed, and begun again here.
    whole False: the mark is left on for the caller that makes more of it, and is taken off by
    made_whole(). C-4: address, on a database server, is the one its first customer's store is given now
    (D-1: the only one connected to); left, a list that takes each older address, in words, at which what was
    begun was left as it is; suffix, the one address was sought by, named where there is none (D-4). C-5: a
    link at url is refused. C-6: a making begun less than MAKING_SECONDS ago is refused (BeingMade), nothing
    removed."""
    link_refused(url)
    there = _there(url)
    engine, marked = None, []
    try:
        _making_removed(url, address, left, suffix)
        engine = _engine(url)

        def work():
            held = inspect(engine).get_table_names()
            if held:
                raise StoreError("the target is not empty: %s holds %d table(s); nothing was written" % (
                    named(url), len(held)))
            version = _directory_made(engine, mark=MADE_MARK, marked=marked)
            if whole:
                _directory_unmarked(engine, marked[0])
            return version
        version = _guard(work)
    except BaseException:
        if engine is not None:
            engine.dispose()
        if not there:
            _unmade(url)
        raise
    s = _stores(Directory(engine, version), url, made)
    s.making = marked[0]   # C-6: its own mark, word for word: made_whole() takes off no other's
    s.made_in = _file_of(engine)
    return s


def made_whole(s):
    """ADR-0028 B-4: the end of a making of an installation, written last: its directory's mark taken off, so
    that it may be opened. s: what make(whole=False) returned. C-6: its own mark alone - where another making
    took its place meanwhile, this one is refused (Taken), and its code is not to be shown."""
    engine = s._directory._engine
    _ended(engine, s.made_in, lambda: _directory_unmarked(engine, s.making), DIRECTORY_TAKEN)


def _file_of(engine):
    """ADR-0028 D-5: which file is at the place of a SQLite store now, by its device and its number; None where
    none is there, and on a database server. A file removed while it is held open keeps its number: no other
    file is taken for it."""
    if engine.dialect.name != "sqlite" or engine.url.database in (None, "", ":memory:"):
        return None
    try:
        there = os.stat(engine.url.database)
    except OSError:
        return None
    return there.st_dev, there.st_ino


def _ended(engine, was, work, said):
    """ADR-0028 D-5: work(), the last write of a making, refused as Taken (said) where another run took its
    place. On SQLite that run removed the making's file and made its own there: the library then refuses to
    write to the file removed, as to one it may only read, which says nothing of why. was: _file_of when it was
    made."""
    try:
        _guard(work)
    except StoreError:
        if _file_of(engine) != was:
            raise Taken(said) from None
        raise
    if _file_of(engine) != was:
        raise Taken(said)


def _making_left(url):
    """ADR-0028 B-4: what a making of an installation that did not end left at url - [(a customer's id, its
    store's place)] of the directory marked MADE_MARK (no console ever opened it) - or None where no such mark
    is there. C-6: BeingMade where the mark is young."""
    engine = _engine(url)
    try:
        def work():
            names = set(inspect(engine).get_table_names())
            if DIRECTORY.name not in names:
                return None
            with engine.connect() as c:
                marks = list(c.execute(select(DIRECTORY.c.mark)).scalars())
                if [_mark_kind(mark) for mark in marks] != [MADE_MARK]:
                    return None
                _young_refused(_mark_age(c, marks[0]))
                return [] if CUSTOMERS.name not in names else [tuple(row) for row in c.execute(
                    select(CUSTOMERS.c.tenant, CUSTOMERS.c.store).order_by(CUSTOMERS.c.tenant))]
        return _guard(work)
    finally:
        engine.dispose()


def _making_removed(url, address=None, aside=None, suffix=None):
    """ADR-0028 B-4: what a making of an installation that did not end left at url, removed so that it is
    begun again - known by its directory's mark alone, and nothing else is touched. First each customer's
    store its directory names, then the directory, whose rows say where they are. C-4: on a database server a
    customer's store is removed only at the place given now, and by the address given now (address; D-1: the
    one its row kept tells the place alone); at any other nothing is read or removed, and it is named in aside.
    C-7: a file that cannot be read is named."""
    try:
        _held_file(url)
    except Empty:
        return
    sqlite = _url(url).get_backend_name() == "sqlite"
    left = _naming(named(url), lambda: _making_left(url)) if sqlite else _making_left(url)
    if left is None:
        return
    if left and not sqlite:   # judged before anything is removed
        if address is None and TESTS_MADE is None:
            raise _needs_database(suffix)
        if address is not None:
            _address_judged(address)
    folder = os.path.dirname(os.path.abspath(_url(url).database)) if sqlite else None
    for tenant, place in left:
        if sqlite:
            _made_file_removed(os.path.join(folder, *place.split("/")), place, tenant)
        elif address is not None and _same_place(address, place):
            _naming(named(address), lambda tenant_=tenant: _made_tables_dropped(address, tenant_))
        elif aside is not None:
            aside.append(named(place))
    if sqlite:
        _file_removed(_url(url).database)
        return
    engine = _engine(url)
    try:
        def drop():
            with engine.begin() as c:
                directory_metadata.drop_all(c)
        _guard(drop)
    finally:
        engine.dispose()


def _file_removed(path):
    """A SQLite file this module made, and its journal, removed."""
    for name in (path, path + "-journal"):
        if os.path.lexists(name):
            os.unlink(name)


NOT_A_MAKING = "the store of a customer being made is not of its making's mark: not touched"


def _made_file_removed(path, place, tenant=None):
    """ADR-0023 A-7, ADR-0028 B-4: the SQLite file of a customer's making that did not end removed, with its
    folder where that is empty then - a file of its making's mark, or one of no byte (its making stopped
    before its first write was kept); tenant: or one whole that holds this customer's row alone, of an
    installation that was never whole. A link, and any other file, is not touched: refused, named by its place
    under the directory's folder."""
    ours = not os.path.lexists(path)   # none is there: its folder alone, where one was made for it
    if not ours and not os.path.islink(path):
        url = "sqlite:///" + path
        try:
            ours = _mark_of(url, judged=True) == MADE_MARK or _no_byte(path) or (
                tenant is not None and customer_holds(url, tenant) is True)
        except BeingMade:   # C-6
            raise
        except StoreError as exc:   # C-7: it cannot be read, or holds another's
            raise AtItsPlace("%s: %s" % (place, exc)) from None
    if not ours:
        raise AtItsPlace("%s: %s" % (place, NOT_A_MAKING))
    _file_removed(path)
    _folder_removed(path)


def _folder_removed(path):
    """ADR-0028 B-4: the folder made for one customer's SQLite file (path) taken away where nothing is in it."""
    try:
        os.rmdir(os.path.dirname(path))
    except OSError:   # another's file is in it, or no folder is there: it stays
        pass


def _made_tables_dropped(url, tenant):
    """ADR-0028 B-4, on a database server: the tables of the store of an installation's customer whose making
    did not end dropped - of its making's mark, or whole and holding this customer's row alone; anything else
    is refused."""
    engine = _engine(url, customer=True)
    try:
        def work():
            if _held(engine) == "empty":
                return
            with engine.connect() as c:
                marks = list(c.execute(select(SCHEMA.c.copying)).scalars())
                ours = [_mark_kind(mark) for mark in marks] == [MADE_MARK] or (marks == [None] and list(
                    c.execute(select(TENANTS.c.tenant).limit(2)).scalars()) == [tenant])
                if ours:
                    _young_refused(_mark_age(c, marks[0]))
            if not ours:
                raise AtItsPlace(NOT_A_MAKING)
            with engine.begin() as c:
                metadata.drop_all(c)
        _guard(work)
    finally:
        engine.dispose()


def copied(target):
    """A-4: the copy's end - take the mark of a copy away from every store the target wrote, then from its directory,
    so that it may be opened."""
    if isinstance(target, Stores) and target.copying:
        for tenant in target.provider_tenants():
            with target._calling(tenant):   # I-1: inside the count, as every taking of a customer's store
                _unmarked(target._store_of(tenant))
        def work():
            with target._directory._engine.begin() as c:
                c.execute(update(DIRECTORY).where(DIRECTORY.c.one == 1).values(mark=None))
        _guard(work)
        return
    if not isinstance(target, Target):
        raise StoreError("only a copy's target carries a copy's mark")

    def work():
        with target._engine.begin() as c:
            c.execute(update(SCHEMA).where(SCHEMA.c.one == 1).values(copying=None))
    _guard(work)


def open_single(url):
    """ADR-0023 decision 4, the split's: a store held before the split, of this number's form, opened to be read alone
    (Source) - it makes nothing, moves nothing, creates no file. Older: moved first by `raqib2 server upgrade-store`.
    Amendment A-11: on SQLite the file is opened read-only by the driver (and refused where a journal lies beside
    it); on a database server the session is read-only, and refused where another session is connected to it."""
    _held_file(url)
    parsed = _url(url)
    if parsed.get_backend_name() == "sqlite":
        path = os.path.abspath(parsed.database)
        if any(os.path.lexists(path + end) for end in ("-journal", "-wal")):
            raise StoreError("a journal lies beside the store: it is not still (is the console stopped?); nothing was "
                             "read or changed")
        engine = _engine("sqlite:///file:%s?mode=ro&uri=true" % path)
    else:
        engine = _engine(url, read_only=True)
    try:
        def work():
            held = _held(engine)
            if held != "single":
                raise StoreError("the database holds no store of the form held before the split (it holds %s)" % (
                    {"directory": "an installation's directory", "customer": "one customer's store",
                     "empty": "nothing"}[held]))
            if engine.dialect.name != "sqlite" and others(engine):
                raise StoreError("another session is connected to the store: it is not still (is the console "
                                 "stopped?); %s; nothing was read or changed" % SESSION_ENDING)
            return _schema(engine, make=False)
        version = _guard(work)
        connection, pid = _guard(lambda: _read_held(engine))
    except BaseException:
        engine.dispose()
        raise
    return Held(engine, version, connection, pid)


def open_customer_held(url, tenant):
    """ADR-0023 decision 8, B-5 (e), the export's: one customer's store opened for reading alone (Held) - on SQLite the
    file read-only by the driver (refused where a journal lies beside it: not still), on a database server a read-only
    session - and one read of it held from the export's start to its end, so that the rows read are one state."""
    _held_file(url)
    parsed = _url(url)
    if parsed.get_backend_name() == "sqlite":
        path = os.path.abspath(parsed.database)
        if any(os.path.lexists(path + end) for end in ("-journal", "-wal")):
            raise StoreError("a journal lies beside the customer's store: a write is in hand; nothing was read")
        engine = _engine("sqlite:///file:%s?mode=ro&uri=true" % path)
    else:
        engine = _engine(url, read_only=True)
    try:
        version = _guard(lambda: _customer_form(engine, tenant))
        connection, pid = _guard(lambda: _read_held(engine))
    except BaseException:
        engine.dispose()
        raise
    return Held(engine, version, connection, pid)


def _read_held(engine):
    """Amendment A-11: one read of the store held before the split, open from the split's start to its end, so that a
    writer waits or is refused - on SQLite a read transaction (its shared lock: a writer's commit waits, then is
    refused); on PostgreSQL a read-only transaction of one snapshot that holds every table of the store in SHARE mode
    (a writer waits). Returns (the connection, its session's number on a database server, or None)."""
    named = engine.dialect.name
    names = sorted(inspect(engine).get_table_names()) if named == "postgresql" else []
    c = engine.connect()
    try:
        pid = None
        if named == "postgresql":   # the lock first, before the snapshot is taken: nothing written between
            c.execution_options(isolation_level="REPEATABLE READ")
            quote = engine.dialect.identifier_preparer.quote
            _by_hand(c, "HELD", named, ", ".join(quote(n) for n in names))
            pid = c.execute(select(func.pg_backend_pid())).scalar()
        elif named in HELD:
            _by_hand(c, "HELD", named)
        c.execute(select(SCHEMA.c.version)).all()   # on SQLite its shared lock taken here, and held until the end
    except BaseException:
        c.close()
        raise
    return c, pid


DEADLINE = {"postgresql": "SET LOCAL statement_timeout = %d"}   # C-6: written by hand, by kind - the statement's own
#                                     deadline of a provider's or a timer's read (apart.remaining_ms); none on SQLite
HELD = {"sqlite": "BEGIN", "postgresql": "LOCK TABLE %s IN SHARE MODE"}   # A-11: written by hand, by kind - the one
#                                                    statement that holds the old store's read; NOT tested on the others
#   ADR-0028 A-4, B-4: SQLite's begins, too, the transaction of a split's or a making's mark (_marked_first)


def _by_hand(target, name, kind_, *values):
    """ADR-0023 I-5 (7): the one road by which a statement written by hand reaches the driver - one of BY_HAND's, by
    its name and the database's kind (values: what its form takes). STATISTICS by the connection's own exec_driver_sql;
    the others given to the driver's own cursor (target: a connection, in its transaction; or, for PRAGMAS, the
    driver's connection at its making). Any other name or kind is refused before anything reaches the driver."""
    held = BY_HAND.get(name, {}).get(kind_)
    if held is None:
        raise StoreError("no statement by hand is named %s for the kind %s" % (name, kind_))
    said = [one % values if values else one for one in (held if isinstance(held, tuple) else (held,))]
    if name == "STATISTICS":
        for one in said:
            target.exec_driver_sql(one)
        return
    cursor = (target.connection if isinstance(target, Connection) else target).cursor()
    try:
        for one in said:
            cursor.execute(one)
    finally:
        cursor.close()


DATABASES = Table("pg_database", MetaData(), Column("datname", Unicode(WORD)))   # I-5 (3): the server's own list


SERVER_ELSEWHERE = ("host", "hostaddr", "port", "service", "servicefile")   # K-3: a server named another way


def _server(parsed):
    """I-5 (3), K-3: the server a URL names - (its host, its port) only where both are named once in the address
    itself; None where it names its server another way (a service's name, an address of a host apart, a port or a host
    in its query, a list of hosts, a socket's folder, no host or no port at all): such a server cannot be told."""
    if any(name in parsed.query for name in SERVER_ELSEWHERE):
        return None
    host, port = parsed.host, parsed.port
    if not isinstance(host, str) or not host or host.startswith("/") or "," in host or not isinstance(port, int):
        return None
    return (host.lower(), port)


ACTIVITY = Table("pg_stat_activity", MetaData(), Column("datname", Unicode(WORD)), Column("pid", Integer),
                 Column("backend_type", Unicode(WORD)))   # A-11; G-5: the server's own kind of each backend


def others(engine, but=None):
    """Amendment A-11: the other sessions connected to the database the engine reaches (a database server's own list),
    or 0 where the kind keeps none; but: the number of a session of this process's own (the split's held read).
    Amendment G-5: the server's own autovacuum workers are left out - by the kind the server itself gives each backend
    ("autovacuum worker", PostgreSQL 10 on), never by a name a client sets - and nothing else: every other backend
    counts, one whose kind is not given (NULL) among them."""
    if engine.dialect.name != "postgresql":
        return 0
    with engine.connect() as c:
        where = [ACTIVITY.c.datname == func.current_database(), ACTIVITY.c.pid != func.pg_backend_pid(),
                 ACTIVITY.c.backend_type.is_distinct_from("autovacuum worker")]
        if but is not None:
            where.append(ACTIVITY.c.pid != but)
        return c.execute(select(func.count()).select_from(ACTIVITY).where(*where)).scalar_one()


def still(source):
    """A-11: whether the store held before is still as it was read - no other session on a database server; on
    SQLite no journal beside it. Read again before the split agrees."""
    engine = source._engine
    if engine.dialect.name == "sqlite":
        path = engine.url.database.split("?", 1)[0]
        path = path[len("file:"):] if path.startswith("file:") else path
        return not any(os.path.lexists(path + end) for end in ("-journal", "-wal"))
    return _guard(lambda: others(engine, but=getattr(source, "held_pid", None))) == 0


def _made_empty(url, cls):
    """A store held before the split, made in an empty database: the tests' alone (a store as an older number left it);
    the product makes none."""
    engine = _engine(url)
    try:
        held = _guard(lambda: inspect(engine).get_table_names())
        if held:
            raise StoreError("the target is not empty: it holds %d table(s); nothing was written" % len(held))
        def work():
            with engine.begin() as c:
                metadata.create_all(c)
                for table in directory_metadata.sorted_tables:
                    if table.name not in (DIRECTORY.name, CUSTOMERS.name, CUSTOMER_KEYS.name, OWED.name):
                        table.create(c)
                c.execute(insert(SCHEMA).values(one=1, version=VERSION, copying=MARK if cls is Target else None))
            return VERSION
        version = _guard(work)
    except BaseException:
        engine.dispose()
        raise
    return cls(engine, version)


def _url(url):
    if not isinstance(url, str) or not url:
        raise StoreError("a database is named by one URL")
    try:
        return make_url(url)
    except ArgumentError:
        raise StoreError("not a database URL") from None


def _engine(url, customer=False, read_only=False, one=False, wait=None):
    """A-2: the engine of url, its first connection made and its encoding asked; any failure in the store's words.
    ADR-0023 decision 3: on SQLite every connection keeps its temporary tables and sorts in memory (PRAGMAS), so that
    no file is written outside the database's folder. Decision 5: a customer's engine holds a pool of POOL connections
    and POOL_MORE more at most, a connection waited for POOL_WAIT seconds at most."""
    parsed = _url(url)
    named = parsed.get_backend_name()
    bounds = {}
    memory = named == "sqlite" and parsed.database in (None, "", ":memory:")
    if one and named != "sqlite":   # H-5: one connection, the first, held from the encoding's read to the engine's end
        bounds = {"poolclass": StaticPool}
    elif customer and named != "sqlite":   # A-2: no idle connection kept; each one counted from its opening to its closing
        bounds = {"poolclass": NullPool}
    elif customer and not memory:
        bounds = {"pool_size": POOL, "max_overflow": POOL_MORE, "pool_timeout": POOL_WAIT}
    elif named != "sqlite":   # A-2: the directory's own pool, apart
        bounds = {"pool_size": DIRECTORY_POOL, "max_overflow": 0, "pool_timeout": POOL_WAIT}
    connect = dict(CONNECT.get(named, {}))
    if wait is not None and named == "sqlite":   # H-3 (S-2): the driver's own wait for a lock, in seconds
        connect["timeout"] = wait
    if read_only and named == "postgresql":   # A-11: a session that writes nothing
        connect["options"] = "-c %s=on" % READ_ONLY_SETTING   # K-7: a setting, not a statement (beside BY_HAND)
    try:
        engine = create_engine(parsed, connect_args=connect, **bounds)
        if named == "sqlite":
            sa_event.listen(engine, "connect", _pragmas)
    except (NoSuchModuleError, ImportError) as exc:
        raise StoreError("no driver for a database of the kind %s here (%s)" % (named, type(exc).__name__)) from None
    except Exception as exc:
        raise StoreError("cannot open a database of the kind %s (%s)" % (named, type(exc).__name__)) from None
    try:
        with engine.connect() as c:
            asked = ENCODING.get(engine.dialect.name)
            if asked is not None:
                said = c.execute(select(func.current_setting(asked[0]))).scalar()
                if said not in asked[1]:
                    raise StoreError("the database of the kind %s keeps its text in the encoding %s; the store needs "
                                     "%s: refused" % (named, said, " or ".join(asked[1])))
    except StoreError:
        engine.dispose()
        raise
    except Exception as exc:
        engine.dispose()
        raise _with_words(Unreachable(
            "cannot use the database of the kind %s: its first connection failed (%s)" % (
                named, type(exc).__name__)), exc) from None
    return engine


PRAGMAS = {"sqlite": ("PRAGMA temp_store = MEMORY",)}   # ADR-0023 decision 3, I-5 (7): one of BY_HAND's five, written by hand,
#                                                         by kind - every sort, index and VACUUM in memory, no file


def _pragmas(connection, _record):
    """ADR-0023 decision 3: each new SQLite connection given PRAGMAS before any use."""
    _by_hand(connection, "PRAGMAS", "sqlite")


BY_HAND = {"STATISTICS": STATISTICS, "DEADLINE": DEADLINE, "HELD": HELD, "PRAGMAS": PRAGMAS, "LOCKED": LOCKED}
READ_ONLY_SETTING = "default_transaction_read_only"   # K-7: given at a read-only session's start - a setting, not a
#                                                     statement: named beside BY_HAND, never in it
#   ADR-0023 I-5 (7): the statements written by hand and given to the driver - five, by kind, and no other: the whole
#   list of the exceptions to ADR-0002 decision 1. Each reaches the driver by _by_hand alone (tests/test_server_store.py
#   holds the list exact, by the connection's exec_driver_sql and by the driver's cursor alike).


def _step_tables(c, *tables):
    """ADR-0028 decision 5: each table of a step made where it is not there, then each of its own indexes made
    where it is not there. The library makes a table's indexes only with the table: one left by a step that
    failed between the two (SQLite keeps what a failed step had made) would have been taken as it stood, without
    them, for good."""
    for table in tables:
        table.create(c, checkfirst=True)
        for index in sorted(table.indexes, key=lambda i: i.name):
            index.create(c, checkfirst=True)


def _step_1(c):
    """Version 1 to 2 (ADR-0009): the two tables of the runs' values and chains, made; nothing held is changed or
    removed, and a run begun before has no values (said as not kept)."""
    _step_tables(c, RUN_VALUES, CHAINS)


STEPS[1] = _step_1


def _step_2(c):
    """Version 2 to 3 (ADR-0011): the table of the tenants' outputs to a collector, made; nothing held is changed."""
    _step_tables(c, OUTPUTS, OUTPUT_PRIVATE)


STEPS[2] = _step_2


def _step_3(c):
    """Version 3 to 4 (ADR-0012): the tables of groups, of an endpoint's group, of policies and of what an endpoint
    said of its policy, made; nothing held is changed: every endpoint is in `all`, which has no policy (`none`)."""
    _step_tables(c, GROUPS, MEMBERS, POLICIES, POLICY_SAID)


STEPS[3] = _step_3


def _step_4(c):
    """Version 4 to 5 (ADR-0014 E-4): the table of what an endpoint said of its protected places, made; nothing held
    is changed: an endpoint that said nothing of them has no row, and is shown as not having said."""
    _step_tables(c, PLACES_SAID)


STEPS[4] = _step_4


def _step_5(c):
    """Version 5 to 6 (ADR-0015 decision 7): the table of what an endpoint said it told the person at the machine,
    made; nothing held is changed: an endpoint that never said it has no row, and is shown as not having said."""
    _step_tables(c, NOTICES_SAID)


STEPS[5] = _step_5


def _step_6(c):
    """Version 6 to 7 (ADR-0016 decisions 1 and 7): the table of the five things read from each kept line and the
    indexes of the timeline and the search, made; every line held before filled by the one reader the keeping uses
    (taken()), tenant by tenant (no query across tenants, D-10), FILL_BATCH lines at a time. Nothing held is changed.
    It runs in the one transaction that moves the version: a store is of the seventh form whole, or not at all."""
    _step_tables(c, EVENT_FIELDS)
    for index in SEVENTH_INDEXES:
        index.create(c, checkfirst=True)
    return _fill(c)   # A-9: how many, for the opening to say


STEPS[6] = _step_6


def _step_7(c):
    """Version 7 to 8 (ADR-0017 decision 1): the tables of cases, their items, notes and acts, made; nothing held is
    changed: a store held before holds no case."""
    _step_tables(c, CASES, CASE_ITEMS, CASE_NOTES, CASE_ACTS)


STEPS[7] = _step_7


def _step_8(c):
    """Version 8 to 9 (ADR-0018 decisions 9 and 11): the indexes of the reports by time, and the tables of each
    organisation's own time and the provider's, made; nothing held is changed: an organisation held before has no row,
    and its days are UTC's, its week beginning on Monday, until its administrator sets them."""
    _step_tables(c, TENANT_TIME)
    held = set(inspect(c).get_table_names())   # ADR-0023: the provider's own only where the installation's are held
    if FIRST_RUN.name in held:                 # (a store held before the split); never in a customer's store
        _step_tables(c, PROVIDER_TIME)
    for index in NINTH_INDEXES:
        if index is not NINTH_INDEXES[-1] or FIRST_RUN.name in held:   # the last: the installation's record's
            index.create(c, checkfirst=True)


STEPS[8] = _step_8


def _step_9(c):
    """Version 9 to 10 (ADR-0019 decision 11): the table of the output's form, its kind of destination, its path and
    the record's mark, made; each output held before given its row - the present form, today's collector, no path, and
    the record's mark at its last line now, so that the record leaves from the move on and what an administrator did
    before it is not sent unasked - tenant by tenant (FILL_TENANTS a read; no query across tenants, D-10). Nothing held
    is changed."""
    _step_tables(c, OUTPUT_FORM)
    after = None
    while True:
        tenants = list(c.execute(select(OUTPUTS.c.tenant).where(
            *([OUTPUTS.c.tenant > after] if after is not None else [])).order_by(OUTPUTS.c.tenant)
            .limit(FILL_TENANTS)).scalars())
        for tenant in tenants:
            if c.execute(select(OUTPUT_FORM.c.tenant).where(OUTPUT_FORM.c.tenant == tenant)).first() is None:
                top = c.execute(select(func.max(RECORD.c.seq)).where(RECORD.c.tenant == tenant)).scalar() or 0
                c.execute(insert(OUTPUT_FORM).values(**_form_row(tenant, FORM_PRESENT, KIND_COLLECTOR, None, top)))
        if len(tenants) < FILL_TENANTS:
            return None
        after = tenants[-1]


STEPS[9] = _step_9


def _step_10(c):
    """Version 10 to 11 (ADR-0020 decision 19): the tables of the reading tokens and their hours' counts, made; nothing
    held is changed: a store held before holds no reading token."""
    _step_tables(c, READ_TOKENS, READ_HOURS)


STEPS[10] = _step_10


def _step_11(c):
    """Version 11 to 12 (ADR-0021 decision 15): the tables of collections, of collected lines, of the marks of runs'
    folds and of what an endpoint said of collections, made; nothing held is changed: marks begin at the move, so what
    was counted before has none (its places are chosen by the endpoint's clock), and no endpoint has said it collects."""
    _step_tables(c, RUN_MARKS, COLLECTS_SAID, COLLECTIONS, COLLECTED, EVENT_PLACES, RUN_LAST)


STEPS[11] = _step_11


def _step_12(c):
    """Version 12 to 13 (ADR-0022 decision 20): the tables of single sign-on, made; nothing held is changed: every
    account is local (no row of its way), and no organisation has a provider."""
    _step_tables(c, SSO, SSO_ROLES, SSO_PRIVATE, ACCOUNT_WAYS, SSO_PENDING, SSO_FRESH)


STEPS[12] = _step_12


def _form_row(tenant, form, kind, path, record_mark):
    """ADR-0019: an output's row of its form, nothing waiting to be told, its counts nought."""
    return dict({"tenant": tenant, "form": form, "kind": kind, "path": path, "record_mark": record_mark,
                 "told": None, "told_seq": None, "told_at": None, "told_answer": None, "counted_since": None},
                **dict.fromkeys(OUTPUT_COUNTS, 0))


def _fill(c):
    """ADR-0016 decision 1: the five things of every line held that has none written, tenant by tenant (FILL_TENANTS
    tenants a read), FILL_BATCH lines at a time, each batch one bounded read (_fill_batch); returns how many lines
    were filled."""
    filled, after_tenant = 0, None
    while True:
        tenants = list(c.execute(select(TENANTS.c.tenant).where(
            *([TENANTS.c.tenant > after_tenant] if after_tenant is not None else [])).order_by(TENANTS.c.tenant)
            .limit(FILL_TENANTS)).scalars())
        for tenant in tenants:
            after = 0
            while True:
                got, after = _fill_batch(c, tenant, after, FILL_BATCH)
                filled += got
                if got < FILL_BATCH:
                    break
        if len(tenants) < FILL_TENANTS:
            return filled
        after_tenant = tenants[-1]


def _fill_batch(c, tenant, after, batch):
    """One bounded read of the fill: the next batch of the tenant's lines after the seq given that have nothing
    written, filled. Returns (how many, the last seq read)."""
    rows = list(c.execute(
        select(EVENTS.c.seq, EVENTS.c.line).select_from(EVENTS.outerjoin(EVENT_FIELDS, and_(
            EVENT_FIELDS.c.tenant == EVENTS.c.tenant, EVENT_FIELDS.c.seq == EVENTS.c.seq)))
        .where(EVENTS.c.tenant == tenant, EVENTS.c.seq > after, EVENT_FIELDS.c.seq.is_(None))
        .order_by(EVENTS.c.seq).limit(batch)))
    if rows:
        c.execute(insert(EVENT_FIELDS), [_fields(tenant, row.seq, bytes(row.line)) for row in rows])
    return len(rows), rows[-1].seq if rows else after


def taken(line):
    """ADR-0016 decision 1: the five things read from a kept line's bytes by the engine's own form, and nothing else -
    {rule, level, techniques, time, program}, each None where the line does not hold it in that form (not read: said
    and searched so, never as empty). rule: rule.id, of the rule's form (RULE_FORM, at most RULE_MOST); level:
    severity, one of LEVELS; techniques: rule.attack, the engine's ids none twice, between commas as declared
    (DECLARED_NONE where it declared none; at most REASON bytes); time: the engine's own, a real instant of the one
    written form in ASCII digits (TIME_FORM, A-2);
    program: subject.image, a text of at most NAME bytes with no control character. A line that is no JSON object of
    ASCII, or came as its digest alone, has none read. The line stays the evidence."""
    got = dict.fromkeys(FIELDS)
    if isinstance(line, str):
        line = line.encode("utf-8", "surrogatepass")
    try:
        obj = json.loads(line.decode("ascii")) if isinstance(line, bytes) and line else None
    except (UnicodeDecodeError, ValueError, RecursionError):
        obj = None
    if not isinstance(obj, dict):
        return got
    rule = obj.get("rule") if isinstance(obj.get("rule"), dict) else {}
    rid = rule.get("id")
    if isinstance(rid, str) and len(rid) <= RULE_MOST and RULE_FORM.match(rid):
        got["rule"] = rid
    level = obj.get("severity")
    if isinstance(level, str) and level in LEVELS:
        got["level"] = level
    attack = rule.get("attack")
    if isinstance(attack, list) and all(isinstance(a, str) and TECHNIQUE.match(a) for a in attack) and (
            len(set(attack)) == len(attack)):
        text = "," + ",".join(attack) + "," if attack else DECLARED_NONE
        got["techniques"] = text if len(text) <= REASON else None
    time_ = obj.get("time")
    if isinstance(time_, str) and TIME_FORM.match(time_) and event.instant(time_):   # A-2: ASCII digits alone
        got["time"] = time_
    subject = obj.get("subject") if isinstance(obj.get("subject"), dict) else {}
    image = subject.get("image")
    if isinstance(image, str) and _printable(image, NAME):
        got["program"] = image
    return got


def _printable(text, bound):
    """A text of 1 to bound bytes of UTF-8 with no control character (none below 32, nor 127) and no lone half of a
    pair: what a database of every kind keeps as it is."""
    try:
        size = len(text.encode("utf-8"))
    except UnicodeEncodeError:
        return False
    return 0 < size <= bound and not any(ord(ch) < 32 or ord(ch) == 127 for ch in text)


def _fields(tenant, seq, raw):
    """The row of EVENT_FIELDS of a kept line (ADR-0016 decision 1)."""
    got = taken(raw)
    return {"tenant": tenant, "seq": seq, "rule_id": got["rule"], "level": got["level"],
            "techniques": got["techniques"], "engine_time": got["time"], "program": got["program"]}


def _summary(row, source):
    """ADR-0016 decision 3: the text a search's words are looked for in - a kept line's summary, read from its line at
    the search (it is not taken out: the line stays the evidence), or a server's finding's detail; "" where none."""
    if source != "lines":
        return row.detail or ""
    try:
        obj = json.loads(bytes(row.line).decode("ascii"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        return ""
    return obj["summary"] if isinstance(obj, dict) and isinstance(obj.get("summary"), str) else ""


def techniques_of(text):
    """ADR-0016 decision 6: the techniques kept of a line (EVENT_FIELDS.techniques) as a list - [] where its engine
    declared none - or None: not read from the line."""
    if text is None:
        return None
    return [t for t in text.split(",") if t]


def chain_value(before, digest):
    """ADR-0009 decisions 3 and 4: a run's chain value after one line more (before: its value, CHAIN_FIRST at its
    start; digest: the engine's digest of the line). The value after a count names every line of it, in order."""
    return hashlib.sha256(("%s %s" % (before, digest)).encode("ascii")).hexdigest()


def _guard(work):
    try:
        return work()
    except StoreError:
        raise
    except PoolTimeout:   # ADR-0023 decision 5: no connection of its store came within its wait
        raise Busy(BUSY_SAID) from None
    except SQLAlchemyError as exc:
        raise _with_words(StoreError("the database failed (%s)" % type(exc).__name__), exc) from None


def _form(engine):
    """The form of the store the engine reaches, read alone: Empty where it holds none of the store's tables; refused
    where it holds some and no version, where a copy's mark is on it (A-4), or where it is newer than this code."""
    names = set(inspect(engine).get_table_names())
    if DIRECTORY.name in names:   # ADR-0023: the directory's form is its own (_directory_form)
        raise StoreError("the database holds an installation's directory, not a store")
    if SCHEMA.name not in names:
        if names & {table.name for table in metadata.sorted_tables}:
            raise StoreError("the database holds tables of the store but no schema version")
        raise Empty("the database holds no store")
    with engine.connect() as c:
        rows = list(c.execute(select(SCHEMA.c.version, SCHEMA.c.copying)))
    if len(rows) != 1:
        raise StoreError("the schema's version table holds %d rows, not one" % len(rows))
    version, copying = rows[0]
    if copying is not None:
        raise StoreError("the database is marked as being copied into, and the copy did not end agreeing: "
                         "refused (copy again into an empty database)")
    if version > VERSION:
        raise Newer("the schema is version %d, newer than this store knows (%d): refused" % (version, VERSION))
    return version


class Newer(StoreError):
    """A store of a form newer than this code: no opening and no move takes it."""


def _schema(engine, make, mark=False):
    """Decision 5: the schema's version, made (make) where the database holds none of the store's tables; a
    database marked as being copied into is refused (A-4). ADR-0017 A-1: a store of an older form is refused here
    (Older), in words that name the one command that moves it (move())."""
    def work():
        ours = {table.name for table in metadata.sorted_tables}
        try:
            version = _form(engine)
        except Empty:
            if not make:
                raise
            with engine.begin() as c:
                metadata.create_all(c)
                c.execute(insert(SCHEMA).values(one=1, version=VERSION, copying=MARK if mark else None))
            return VERSION
        if version < VERSION:
            raise Older("the store is of the form %d, older than this number's (%d): nothing was changed. It is moved "
                        "forward by `%s` alone, which says each step; the move cannot be undone" % (
                            version, VERSION, MOVE_COMMAND))
        missing = ours - set(inspect(engine).get_table_names())
        if missing:
            raise StoreError("the schema is version %d but %d of the store's tables are not there" % (
                version, len(missing)))
        return version
    return _guard(work)


# --- what is given ---------------------------------------------------------------------------------------------

def _text(value, bound, what):
    try:
        size = len(value.encode("utf-8")) if isinstance(value, str) else 0
    except UnicodeEncodeError:
        size = 0
    if not 0 < size <= bound:
        raise StoreError("%s: a text of 1 to %d bytes of UTF-8" % (what, bound))
    return value


def _instant_text(ms):
    """ADR-0016 A-2: a millisecond since 1970 in the one written form, by the civil calendar worked by hand (no
    clock): the text the store compares, made by the store, never shaped by a request."""
    days, rest = divmod(ms, DAY)
    z = days + 719468
    era = z // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    day, month = doy - (153 * mp + 2) // 5 + 1, mp + 3 if mp < 10 else mp - 9
    year = yoe + era * 400 + (month <= 2)
    return "%04d-%02d-%02dT%02d:%02d:%02d.%03dZ" % (year, month, day, rest // HOUR, rest % HOUR // 60000,
                                                  rest % 60000 // 1000, rest % 1000)


def _typed_time(value, what):
    """ADR-0016 A-2: a time a caller gives for a span - only the one written form in ASCII digits (TIME_FORM), and a
    real instant; anything else refused in words that do not say it back."""
    if not isinstance(value, str) or not TIME_FORM.match(value) or not event.instant(value):
        raise StoreError("%s: a time in the one written form, of ASCII digits, as 2026-11-28T10:00:00.000Z" % what)
    return value


def _time(value, what):
    if not isinstance(value, str) or not event.instant(value):
        raise StoreError("%s: a time in the one written form, as 2026-11-28T10:00:00.000Z" % what)
    return value


def _tenant(tenant):
    if not isinstance(tenant, str) or not TENANT_ID.match(tenant):
        raise StoreError("tenant: an id of 32 hexadecimal digits (new_tenant_id)")
    return tenant


_ZONES = []   # decision 11: the zones this server knows, read once from the system's own data (zoneinfo)


def _zones():
    if not _ZONES:
        _ZONES.append(frozenset(zoneinfo.available_timezones()))
    return _ZONES[0]


def _zone(zone):
    """ADR-0018 decision 11: a zone's name in the common list that this server knows (UTC always); else refused in
    words that do not say it back - and, where the system holds no data of zones, every zone but UTC."""
    if zone == ZONE_UTC:
        return zone
    if not isinstance(zone, str) or not ZONE_FORM.match(zone) or zone not in _zones():
        if not _zones():
            raise StoreError("zone: this server's system holds no data of time zones: UTC alone is taken here")
        raise StoreError("zone: a zone's name in the common list that this server knows, as Asia/Muscat")
    return zone


def _week(week):
    if isinstance(week, bool) or not isinstance(week, int) or not 0 <= week <= 6:
        raise StoreError("week: the day a week begins, 0 (Monday) to 6 (Sunday)")
    return week


def _hex(value, what):
    if not isinstance(value, str) or not HEX.match(value):
        raise StoreError("%s: 32 to 64 hexadecimal digits" % what)
    return value


def _secret(kdf, salt, digest):
    _text(kdf, WORD, "kdf"), _hex(salt, "salt"), _hex(digest, "digest")


def _suffix(suffix):
    """ADR-0008 decision 1: None, or a suffix of SUFFIX that is not the operators' own."""
    if suffix is not None and (not isinstance(suffix, str) or not SUFFIX.match(suffix) or suffix == PROVIDER_SUFFIX):
        raise StoreError("suffix: 1 to 32 small letters, digits and hyphens, not beginning or ending with one, and not "
                         "the word %s" % PROVIDER_SUFFIX)
    return suffix


def _output_settings(settings):
    """ADR-0011 decisions 1, 6: an output's settings as the store keeps them, each judged; anything else refused."""
    names = {"address", "token", "index", "source", "sourcetype", "trust", "enabled", "beginning",
             "form", "kind", "path"}   # ADR-0019 decisions 1 and 7
    if not isinstance(settings, dict) or set(settings) != names:
        raise StoreError("settings: %s, and nothing else" % ", ".join(sorted(names)))
    address = settings["address"]
    found = OUTPUT_ADDRESS.match(address) if isinstance(address, str) else None
    if found is None or not 1 <= int(found.group(2)) <= 65535 or len(address) > NAME:
        raise StoreError("address: https://, a host name or an address, and a port from 1 to 65535; no path")
    if settings["token"] is not None:
        _sealed(settings["token"])
    for name in ("index", "source", "sourcetype"):
        value = settings[name]
        if value is not None and (not isinstance(value, str) or not OUTPUT_FIELD_TEXT.match(value)):
            raise StoreError("%s: None, or 1 to %d letters, digits and _ . : / -" % (name, OUTPUT_FIELD))
    trust = settings["trust"]
    if trust is not None and (not isinstance(trust, str) or not trust.startswith(TRUST_BEGIN) or not trust.isascii()
                              or len(trust) > TRUST_MOST):
        raise StoreError("trust: None, or the text of PEM certificates, at most %d bytes" % TRUST_MOST)
    for name in ("enabled", "beginning"):
        if not isinstance(settings[name], bool):
            raise StoreError("%s: a yes or a no" % name)
    if settings["form"] not in OUTPUT_FORMS:
        raise StoreError("form: one of %s" % ", ".join(OUTPUT_FORMS))
    if settings["kind"] not in DESTINATION_KINDS:
        raise StoreError("kind: one of %s" % ", ".join(DESTINATION_KINDS))
    path = settings["path"]
    if settings["kind"] == KIND_COLLECTOR and path is not None:
        raise StoreError("path: none for a collector (its path is the sender's own)")
    if settings["kind"] == KIND_RECEIVER and (not isinstance(path, str) or len(path) > NAME or not (
            path == "/" or OUTPUT_PATH.match(path))):
        raise StoreError("path: a receiver's path - / and parts of letters, digits and . _ ~ -, never . or ..")
    return dict(settings)


def unchecked_of(said):
    """ADR-0022 Amendment A-17: of a collection's words, why the alarm lines the server holds were not checked - the
    reasons of its word "alarms unchecked" - or None where they were checked (or it is in hand)."""
    for entry in said if isinstance(said, list) else []:
        if isinstance(entry, dict) and entry.get("word") == "alarms unchecked":
            return list(entry.get("why") or ["bound"])
    return None


def _break_glass_where(tenant):
    """ADR-0022 Amendment A-2: the one test of break-glass, as conditions of ACCOUNT_WAYS joined to ACCOUNTS."""
    return [ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.way == "break-glass", ACCOUNTS.c.role == "administrator",
            ACCOUNTS.c.factor_key.is_not(None)]


def subject_of(iss, sub):
    """ADR-0022 decision 12: the key an account is bound by - the digest of its issuer and its sub together."""
    return digest_of(json.dumps([iss, sub], ensure_ascii=True))


def _sso_settings(settings):
    """ADR-0022: a single sign-on setting as the store takes it (see Store.sso_set), each part of its form."""
    if not isinstance(settings, dict):
        raise StoreError("settings: a mapping")
    out = {}
    for key, bound in (("issuer", REASON), ("client_id", NAME), ("name_claim", NAME), ("scopes", NAME)):
        out[key] = _text(settings.get(key), bound, key)
    out["group_claim"] = _text(settings["group_claim"], NAME, "group_claim") if settings.get("group_claim") else None
    secret = settings.get("secret")
    out["secret"] = _sealed(secret) if secret is not None else None
    trust = settings.get("trust")
    if trust is not None and (not isinstance(trust, str) or not trust.startswith(TRUST_BEGIN) or len(
            trust.encode("utf-8")) > TRUST_MOST):
        raise StoreError("trust: None, or certificates' text")
    out["trust"] = trust
    out["enabled"] = bool(settings.get("enabled"))
    found = settings.get("found")
    if found is not None:
        if not isinstance(found, dict) or found.get("auth") not in SSO_AUTHS:
            raise StoreError("found: the addresses a person confirmed")
        found = {"authorization": _text(found.get("authorization"), REASON, "authorization"),
                 "token": _text(found.get("token"), REASON, "token"), "keys": _text(found.get("keys"), REASON, "keys"),
                 "iss_sent": bool(found.get("iss_sent")), "auth": found["auth"]}
    out["found"] = found
    roles = settings.get("roles")
    if roles is not None:
        roles = [(_text(value, NAME, "a role's value"), role) for value, role in roles]
        if any(role not in ROLES for _v, role in roles) or len({v for v, _r in roles}) != len(roles) or len(
                roles) > BATCH:
            raise StoreError("roles: [(value, role)], each value once")
    out["roles"] = roles
    return out


def _told(held, form, given):
    """ADR-0019 decision 6: the destination before a change of the output's address, form, kind of destination,
    path or trust (A-8), or its turning off (TOLD: its secret sealed as it was held) - None where there is nothing to tell: no
    output before, an output that was off (nothing was being sent there), or another change."""
    if held is None or form is None or not held.enabled:
        return None
    changed = (given["address"], given["form"], given["kind"], given["path"], given["trust"]) != (
        held.address, form.form, form.kind, form.path, held.trust)   # A-8: a change of the trust is told too
    if not changed and given["enabled"]:
        return None
    return {"address": held.address, "kind": form.kind, "form": form.form, "path": form.path, "token": held.token,
            "trust": held.trust, "index": held.target_index, "source": held.source, "sourcetype": held.sourcetype}


def _sent_findings(tenant, after):
    """ADR-0011 C-1: the findings the output sends - the server's own past the mark, but those that speak of the
    output itself, which it never sends."""
    return (FINDINGS.c.tenant == tenant, FINDINGS.c.seq > after, FINDINGS.c.kind.not_in(OUTPUT_KINDS))


def _sent_events(tenant, after):
    """A-3: the events the output sends - an alarm's line (the agent's list, alarm: true, or no event) or a break."""
    return (EVENTS.c.tenant == tenant, EVENTS.c.seq > after,
            or_(EVENTS.c.alarm == 1, EVENTS.c.broken.is_not(None), EVENTS.c.kind.is_(None),
                EVENTS.c.kind.in_(wire.ALARM_KINDS)))


def _marks(marks, what):
    """ADR-0019 decision 6: (the events' mark, the findings' mark, the record's mark)."""
    if not isinstance(marks, (list, tuple)) or len(marks) != 3:
        raise StoreError("%s: (the events' mark, the findings' mark, the record's mark)" % what)
    if any(m is None or isinstance(m, bool) or not isinstance(m, int) or not 0 <= m <= BIGGEST for m in marks):
        raise StoreError("%s: (the events' mark, the findings' mark, the record's mark), each a seq" % what)
    return tuple(marks)


def _open_code(at):
    """A-6: a first-run code not taken, not withdrawn, and not ended at at."""
    ends = FIRST_RUN.c.ends.is_(None) if at is None else or_(FIRST_RUN.c.ends.is_(None), FIRST_RUN.c.ends > at)
    return FIRST_RUN.c.used.is_(None), FIRST_RUN.c.withdrawn.is_(None), ends


def _step(step):
    if isinstance(step, bool) or not isinstance(step, int) or not 0 <= step <= BIGGEST:
        raise StoreError("step: a time step of the second factor")
    return step


def _sealed(key):
    """C-7: only what has the sealing's own form and length - a Fernet token: version 0x80, its time, its IV, a
    ciphertext of whole blocks and its HMAC (57 bytes and 16 for each block, one block at least)."""
    if not isinstance(key, str) or not SEALED.match(key):
        raise StoreError("key: a sealed key, as the console seals it (A-5: never a key in plain)")
    try:
        raw = base64.urlsafe_b64decode(key.encode("ascii"))
    except (ValueError, binascii.Error):
        raw = b""
    if len(raw) < 57 + 16 or raw[0] != 0x80 or (len(raw) - 57) % 16:
        raise StoreError("key: a sealed key, as the console seals it (A-5: never a key in plain)")
    return key


def _factor_begin(c, table, where, key, at):
    _sealed(key), _time(at, "at")
    held = c.execute(select(table.c.factor_key).where(where)).first()
    if held is None:
        raise Unknown("no such account")
    if held.factor_key is not None:
        raise StoreError("the second factor is on already; nothing was changed")
    c.execute(update(table).where(where).values(factor_pending=key, factor_pending_at=at))


def _factor_confirm(c, table, where, step, spare, at):
    _step(step), _time(at, "at")
    spare = list(spare)
    if len(spare) != SPARE_CODES or not all(isinstance(d, str) and HEX.match(d) for d in spare):
        raise StoreError("spare: the digests of %d codes" % SPARE_CODES)
    held = c.execute(select(table.c.factor_pending, table.c.factor_pending_at, table.c.factor_key)
                     .where(where)).first()
    if held is None or held.factor_pending is None or held.factor_key is not None or (
            held.factor_pending_at is None or millis(at) - millis(held.factor_pending_at) > PENDING_MOST * 1000):
        raise StoreError("no key waits to be confirmed (one is kept ten minutes); nothing was changed")
    c.execute(update(table).where(where).values(factor_key=held.factor_pending, factor_pending=None,
                                                factor_pending_at=None, factor_step=step,
                                                factor_spare=json.dumps(spare)))


def _factor_off(c, table, where):
    """A-2: the second factor taken away - its key, a key waiting, its step and its spare codes. Returns whether
    one was on."""
    held = c.execute(select(table.c.factor_key).where(where)).first()
    if held is None:
        raise Unknown("no such account")
    c.execute(update(table).where(where).values(factor_key=None, factor_pending=None, factor_pending_at=None,
                                                factor_step=None, factor_spare=None))
    return held.factor_key is not None



def _factor_use(c, table, where, step, spare):
    held = c.execute(select(table.c.factor_key, table.c.factor_step, table.c.factor_spare).where(where)).first()
    if held is None or held.factor_key is None:
        return False
    if step is not None:
        _step(step)
        if held.factor_step is not None and step <= held.factor_step:
            return False   # never twice: a code of a step at or before the last taken is refused
        c.execute(update(table).where(where).values(factor_step=step))
        return True
    if not isinstance(spare, str) or not HEX.match(spare):
        return False
    kept = json.loads(held.factor_spare or "[]")
    found = [d for d in kept if hmac.compare_digest(d.encode("ascii"), spare.encode("ascii"))]
    if not found:
        return False
    kept.remove(found[0])
    c.execute(update(table).where(where).values(factor_spare=json.dumps(kept)))
    return True


def _entry(entry):
    """The line of the administrators' record given beside an act: (who, what)."""
    if not isinstance(entry, (list, tuple)) or len(entry) != 2:
        raise StoreError("entry: (who, what), the act's line of the administrators' record")
    who, what = entry
    _text(who, NAME, "who")
    if not isinstance(what, str) or not what:
        raise StoreError("what: a text")
    return who, what


def _entry_said(entry):
    """ADR-0024: the line of the record given beside an act whose words wait for what its write finds: (who, what),
    what a function of it."""
    if not isinstance(entry, (list, tuple)) or len(entry) != 2 or not callable(entry[1]):
        raise StoreError("entry: (who, what), what a function of what the act's write finds")
    _text(entry[0], NAME, "who")
    return entry[0], entry[1]


def _past(keys, after):
    """ADR-0010 B-10: the rows whose key comes after the key given, by plain comparisons, column by column - (a > x)
    OR (a = x AND b > y) ... - not by a comparison of row values, which a database named may not take."""
    terms = [and_(*[keys[j] == after[j] for j in range(i)], keys[i] > after[i]) for i in range(len(keys))]
    return terms[0] if len(terms) == 1 else or_(*terms)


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
        try:
            line = line.encode("utf-8")
        except UnicodeEncodeError:
            raise StoreError("line: one line, as text or bytes") from None
    if not isinstance(line, bytes):
        raise StoreError("line: one line, as text or bytes")
    if line.endswith(b"\n"):
        line = line[:-1]
    return event.bare(line)


def _counted(counted, gap):
    """ADR-0009 decision 2: what travels in a line's place - {sha256, prev, host, run, n (or not)}, judged; for a
    gap, {sha256} alone."""
    if not isinstance(counted, dict) or not isinstance(counted.get("sha256"), str) or not SHA256.match(
            counted["sha256"]):
        raise StoreError("counted: a line's digest, sha256 of its bytes")
    if gap:
        return {"sha256": counted["sha256"]}
    prev, n = counted.get("prev"), counted.get("n")
    if not isinstance(prev, str) or not (prev == event.FIRST or SHA256.match(prev)):
        raise StoreError("counted: its prev, the chain's own")
    for part in ("host", "run"):
        _text(counted.get(part), NAME, part)
    if n is not None and (isinstance(n, bool) or not isinstance(n, int) or not 0 <= n <= wire.N_MOST):
        raise StoreError("counted: its n, a number")
    return {"sha256": counted["sha256"], "prev": prev, "host": counted["host"], "run": counted["run"], "n": n}


def _reason(text):
    data = text.encode("utf-8", "replace")[:REASON]
    return data.decode("utf-8", "ignore")


def _read_line(raw):
    """(its host, run, n, prev, a JSON object or None, why it is no event of a run or None) of a line's bytes."""
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError:
        return None, None, None, None, None, "not ASCII"
    if not text:
        return None, None, None, None, None, "empty"
    if "\n" in text:
        return None, None, None, None, None, "not one line"
    try:
        obj = json.loads(text)
    except (ValueError, RecursionError):
        obj = None
    if not isinstance(obj, dict):
        return None, None, None, None, None, "not a JSON object"
    watch = obj.get("watch") if isinstance(obj.get("watch"), dict) else {}
    host, run = watch.get("host"), watch.get("run")
    try:
        sized = isinstance(host, str) and isinstance(run, str) and (
            0 < len(host.encode("utf-8")) <= NAME and 0 < len(run.encode("utf-8")) <= NAME)
    except UnicodeEncodeError:
        sized = False
    if not sized:
        problems = event.check(obj)
        return None, None, None, None, obj, _reason("; ".join(problems) if problems else
                                                  "no watch.host and watch.run of 1 to %d bytes" % NAME)
    n = obj.get("n")
    n = n if isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= wire.N_MOST else None   # A-6
    prev = obj.get(event.PREV)
    prev = prev if isinstance(prev, str) and 0 < len(prev) <= DIGEST else None
    return host, run, n, prev, obj, None


def _link(head, raw, obj):
    """(None, None) where the line continues its run as the store holds it (head: the bytes of the run's last line
    held, or None); else (the break's word, its reason): "none" (no prev: the reason is the engine's word for such
    a run, not chained or taken out), "prev" (a prev not of its shape), "names" (it names a line that is not the
    run's last held, or the run's first held line names one before it). The walk is the engine's own,
    raqib.event.chains(), over the last line held and the line."""
    rows = ([head] if head is not None else []) + [raw]
    at = len(rows)
    got = event.chains(rows)
    if event.PREV not in obj:
        state = got[-1]["state"] if got else None
        return "none", state if state in (event.UNCHAINED, event.TAKEN) else "no prev"
    for run in got:
        for problem in run["problems"]:
            if problem.get("line") == at:
                return problem["why"], problem["why"]
            if problem.get("again") == at:
                return "names", "names a line again"
        if head is None and run["late"] == at:
            return "names", "the run's first line held names a line before it"
    return None, None


def _identity(identity):
    """ADR-0007: what an endpoint said of itself, as the API judged it (api.identity_of): a dict of its shape, kept as
    its JSON, at most IDENTITY_MOST bytes; or None."""
    if identity is None:
        return None
    if not isinstance(identity, dict) or not isinstance(identity.get("interfaces"), list) or not isinstance(
            identity.get("system"), str) or len(json.dumps(identity, ensure_ascii=True)) > IDENTITY_MOST:
        raise StoreError("identity: what the endpoint said of itself, of its shape")
    for entry in identity["interfaces"]:
        if not isinstance(entry, dict) or not all(isinstance(entry.get(k), list) for k in ("ipv4", "ipv6")):
            raise StoreError("identity: an interface of its shape")
    if identity.get("host") is not None:
        _text(identity["host"], NAME, "identity's host")
    _text(identity["system"], WORD, "identity's system")
    return identity


def _origin(origin):
    return None if origin is None else _text(origin, NAME, "origin")


def _left(left):
    """A-4: the server's own words of what was left out of an identity: texts."""
    left = list(left or ())
    for text in left:
        _text(text, REASON, "left")
    return left


def _universal(identity):
    """A-5: the hardware addresses an identity names that are not locally administered (the second-least-
    significant bit of the first octet clear), each once, in its order."""
    found = []
    for entry in identity.get("interfaces", []):
        mac = entry.get("mac")
        if isinstance(mac, str) and len(mac) >= 2 and not int(mac[:2], 16) & 0x02 and mac not in found:
            found.append(mac)
    return found


def _searched(identity, origin, local=None):
    """What Fleet's search reads of an endpoint: its host name, system, version, interfaces' names, hardware
    addresses and addresses, and where the console heard it from - lower case, one text."""
    words_ = [origin or "", local or ""]
    if identity:
        words_ += [identity.get("host") or "", identity.get("system") or "", identity.get("version") or ""]
        for entry in identity.get("interfaces", []):
            words_ += [entry.get("name") or "", entry.get("mac") or ""] + entry.get("ipv4", []) + entry.get("ipv6", [])
    return " ".join(w for w in words_ if w).lower()


def _listed(values, most=4):
    values = sorted(values)
    shown = ", ".join(values[:most]) or "none"
    return shown + (" and %d more" % (len(values) - most) if len(values) > most else "")


def _cut(text):
    return text.encode("utf-8")[:REASON].decode("utf-8", "ignore")


GROUP_ID = re.compile(r"[0-9a-f]{32}\Z")


def _group(group):
    """ADR-0012: a group's id - 32 hexadecimal digits, ALL among them."""
    if not isinstance(group, str) or not GROUP_ID.match(group):
        raise StoreError("group: a group's id, 32 hexadecimal digits")
    return group


def _document(document):
    """Decisions 2, 3: a policy's document as the store keeps it - its fixed bytes as ASCII text: one JSON object,
    its keys sorted, no space between its parts, at most POLICY_MOST bytes. What it holds is judged before (the
    console's policy.py and the engine); the store holds that its bytes are of the one fixed order."""
    if not isinstance(document, str) or not document.isascii() or not 0 < len(document) <= POLICY_MOST:
        raise StoreError("document: a policy's document, ASCII, at most %d bytes" % POLICY_MOST)
    try:
        held = json.loads(document)
    except (ValueError, RecursionError):
        held = None
    if not isinstance(held, dict) or json.dumps(held, sort_keys=True, separators=(",", ":"),
                                                ensure_ascii=True) != document:
        raise StoreError("document: a policy's document in its one fixed order (sorted keys, no space)")
    return document


def group_key(name):
    """ADR-0012 A-7: the key a group's name is held unique on - the digest of the name with its letters' case
    folded, so that names that differ in case alone are one."""
    return digest_of(name.casefold())


def policy_word(number, document):
    """Decision 3: a policy's word - its number in its group and the first twelve hexadecimal digits of the SHA-256
    of its document's bytes, as p<number>-<digits>: the word an endpoint says back names the very bytes it holds."""
    if isinstance(number, bool) or not isinstance(number, int) or not 1 <= number <= BIGGEST:
        raise StoreError("number: a policy's number in its group, from 1")
    return "p%d-%s" % (number, hashlib.sha256(_document(document).encode("ascii")).hexdigest()[:12])


def _said(said):
    """Decision 6, A-3: what an endpoint's agent said of its policy beside the word it holds, as the API took it -
    None (it says nothing of policies: an agent older than ADR-0012), or {off: None (it said no list) or [{rule, why,
    cut}] (at most SAID_OFF_MOST; a reason at most SAID_WHY_MOST bytes, cut: it was cut), more: the rules it said past
    the bound or not of their form, refused: None or {policy, why, cut}}."""
    if said is None:
        return None
    if not isinstance(said, dict) or set(said) != {"off", "more", "refused"}:
        raise StoreError("said: {off, more, refused}, what an endpoint said of its policy")
    off = said["off"]
    if off is not None:
        if not isinstance(off, (list, tuple)) or len(off) > SAID_OFF_MOST:
            raise StoreError("said: at most %d rules off" % SAID_OFF_MOST)
        off = [{"rule": _text(e.get("rule"), WORD, "rule"), "why": _text(e.get("why"), SAID_WHY_MOST, "why"),
                "cut": e.get("cut") is True} if isinstance(e, dict) and set(e) == {"rule", "why", "cut"} else
               _bad_said() for e in off]
    more = said["more"]
    if isinstance(more, bool) or not isinstance(more, int) or not 0 <= more <= BIGGEST:
        raise StoreError("said: more, a count")
    refused = said["refused"]
    if refused is not None:
        if not isinstance(refused, dict) or set(refused) != {"policy", "why", "cut"}:
            raise StoreError("said: a refusal is {policy, why, cut}")
        refused = {"policy": _text(refused["policy"], WORD, "policy"), "why": _text(refused["why"], REASON, "why"),
                   "cut": refused["cut"] is True}
    return {"off": off, "more": more, "refused": refused}


def _notices(notices):
    """ADR-0015 decision 7: what an endpoint said it told the person at the machine, as the API took it - None (its
    beat said nothing of it), or {made, policy, nobody: counts; since: its service's start, a time in the written form
    or None}."""
    if notices is None:
        return None
    if not isinstance(notices, dict) or set(notices) != {"made", "policy", "nobody", "since", "before", "road"}:
        raise StoreError("notices: {made, policy, nobody, since, before, road}, what an endpoint told its person")
    for key in ("made", "policy", "nobody", "before"):
        if notices[key] is None and key == "before":
            continue
        if isinstance(notices[key], bool) or not isinstance(notices[key], int) or not 0 <= notices[key] <= BIGGEST:
            raise StoreError("notices: %s, a count" % key)
    if notices["since"] is not None:
        _time(notices["since"], "since")
    road = notices["road"]
    if road is not None and (not isinstance(road, dict) or set(road) != set(ROAD_COUNTS) or any(
            isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= BIGGEST for v in road.values())):
        raise StoreError("notices: road, {%s}, counts alone" % ", ".join(ROAD_COUNTS))
    out = {k: v for k, v in notices.items() if k != "road"}
    out.update({"road_%s" % key: (road or {}).get(key) for key in ROAD_COUNTS})
    return out


def _places(places):
    """ADR-0014 E-4: what an endpoint's agent said of its protected places, as the API took it - None (its beat said
    nothing of them: an agent before P4.3, or one that takes no policy), or {places: None (no list) or [{label, state
    (PLACE_STATES), why (None where watched), cut}] (at most PLACES_SAID_MOST; a label at most PLACE_LABEL_MOST bytes,
    a reason at most SAID_WHY_MOST bytes, cut: it was cut), more: those past the bound or not of their form, other: of
    another system, passed over}."""
    if places is None:
        return None
    if not isinstance(places, dict) or set(places) != {"places", "more", "other"}:
        raise StoreError("places: {places, more, other}, what an endpoint said of its protected places")
    listed = places["places"]
    if listed is not None:
        if not isinstance(listed, (list, tuple)) or len(listed) > PLACES_SAID_MOST:
            raise StoreError("places: at most %d places" % PLACES_SAID_MOST)
        kept = []
        for e in listed:
            if not isinstance(e, dict) or set(e) != {"label", "state", "why", "cut"} or e["state"] not in PLACE_STATES:
                raise StoreError("places: a place is {label, state, why, cut}")
            kept.append({"label": _text(e["label"], PLACE_LABEL_MOST, "label"), "state": e["state"],
                         "why": None if e["why"] is None else _text(e["why"], SAID_WHY_MOST, "why"),
                         "cut": e["cut"] is True})
        listed = kept
    for key in ("more", "other"):
        if isinstance(places[key], bool) or not isinstance(places[key], int) or not 0 <= places[key] <= BIGGEST:
            raise StoreError("places: %s, a count" % key)
    return {"places": listed, "more": places["more"], "other": places["other"]}


def changed_by_another(why):
    """ADR-0013 decision 9: whether a refusal an endpoint says is its saying that its engine's rules were changed by
    another (ADR-0012 C-4) - in the agent's own words, CATALOG_SAID then ANOTHER_SAID; ADR-0014 B-0: never its saying
    that the rules in force are not its policy's (not_the_policys), which an agent of 0.20.0 said in those words."""
    return isinstance(why, str) and why.startswith(CATALOG_SAID) and ANOTHER_SAID in why and not not_the_policys(why)


def not_the_policys(why):
    """ADR-0014 B-0 (P4.4): whether what an endpoint says in its refusal's place is its saying that the rules in force
    are not its policy's - in this agent's words (NOT_POLICY_SAID), or in those of an agent of 0.20.0
    (NOT_POLICY_BEFORE)."""
    return isinstance(why, str) and (why.startswith(NOT_POLICY_SAID) or why.startswith(NOT_POLICY_BEFORE))


def _bad_said():
    raise StoreError("said: a rule off is {rule, why, cut}")


def _case_number(number):
    if isinstance(number, bool) or not isinstance(number, int) or not 1 <= number <= BIGGEST:
        raise StoreError("number: a case's number")
    return number


def _seqs(given, what):
    """ADR-0017 decision 2: the seqs one adding names of a kind - each a seq, at most CASE_ADD_MOST; one named twice
    is one."""
    if not isinstance(given, (list, tuple)) or len(given) > CASE_ADD_MOST or any(
            isinstance(q, bool) or not isinstance(q, int) or not 1 <= q <= BIGGEST for q in given):
        raise StoreError("%s: at most %d seqs" % (what, CASE_ADD_MOST))
    return list(dict.fromkeys(given))


def _runs_named(given):
    """ADR-0017 decision 2: the runs one adding names - (an endpoint's name, a run's id), at most CASE_ADD_MOST; one
    named twice is one."""
    if not isinstance(given, (list, tuple)) or len(given) > CASE_ADD_MOST or any(
            not isinstance(r, (list, tuple)) or len(r) != 2 or not _printable(r[0], NAME)
            or not isinstance(r[1], str) or not RUN_ID.match(r[1]) for r in given):
        raise StoreError("runs: at most %d of (an endpoint's name, a run's id)" % CASE_ADD_MOST)
    return list(dict.fromkeys((r[0], r[1]) for r in given))


def _chunks(values):
    values = list(values)
    return [values[i:i + IN_MOST] for i in range(0, len(values), IN_MOST)]


def _by_endpoint(runs):
    got = {}
    for name, run in runs:
        got.setdefault(name_key(name), set()).add(run)
    return got


def _seq_ref(seq):
    return "%020d" % seq


def _run_ref(endpoint_key, run):
    return "%s %s" % (endpoint_key, run)


def _shown_fits(text, bound, allowed=""):
    """ADR-0017 A-6: a text a case shows as a person wrote it - 1 to bound bytes of UTF-8, no control character but
    those allowed (none below 32, none from 127 to 159) and none of the characters that reorder what is read."""
    try:
        size = len(text.encode("utf-8")) if isinstance(text, str) else 0
    except UnicodeEncodeError:
        return False
    return 0 < size <= bound and not any((ord(ch) < 32 and ch not in allowed) or 127 <= ord(ch) <= 159 or
                                         ch in REORDERING for ch in text)


def _note_fits(text):
    """ADR-0017 decision 1, A-6: a note - 1 to NOTE_MOST bytes, a tab and a line's end its only controls."""
    return _shown_fits(text, NOTE_MOST, "\t\r\n")


def reason_fits(text):
    """ADR-0021 decision 3: a collection's reason - COLLECT_REASON_LEAST to COLLECT_REASON_MOST characters, the controls
    and the characters that reorder what is read refused as a note refuses them (ADR-0017 A-6)."""
    return isinstance(text, str) and COLLECT_REASON_LEAST <= len(text) <= COLLECT_REASON_MOST and _shown_fits(
        text, 4 * COLLECT_REASON_MOST, "\t\r\n")


def folded_digest(raw):
    """ADR-0021 decision 7: the digest a run's fold took of a line given (as the agent sends it, its newline aside) -
    the agent's own digest of a line that travels as its digest (wire.digest_entry), else the line's bytes'."""
    entry = wire.digest_entry(raw)
    return entry["sha256"] if entry is not None else event.digest(raw)


def _line_read(raw):
    """ADR-0021 decision 15: the engine's time and kind of a collected line, by the engine's own form (None: not
    read)."""
    time_ = taken(raw)["time"]
    try:
        obj = json.loads(raw.decode("ascii"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        obj = None
    kind_ = obj.get("kind") if isinstance(obj, dict) else None
    return time_, kind_ if isinstance(kind_, str) and kind_ in LINE_KINDS else None


def _case_name_fits(name):
    """ADR-0017 decision 1, A-6: a case's name - 1 to NAME bytes, no control, nothing that reorders what is read."""
    return _shown_fits(name, NAME)


def _finding_said(tenant, row):
    """ADR-0017 decision 12: what a finding of the server's own said, made again from its row as _finding() made it -
    the object its line holds, prev aside."""
    said = {"tenant": tenant, "n": row["seq"], "at": row["at"], "kind": row["kind"]}
    for word in ("endpoint", "heard", "beat", "detail"):
        if row[word] is not None:
            said[word] = row[word]
    return said


def _guarded(method):
    @functools.wraps(method)
    def guarded(self, *args, **kwargs):
        return _guard(lambda: method(self, *args, **kwargs))
    return guarded


def _written(method):
    """A-1: a write - a key or a lock the database refused now is a Conflict (nothing written: ask again). ADR-0024
    C-5: a failure at the commit itself - the answer of it lost, perhaps - is of the same kind, its words and its mark
    (unsure) that it is not known whether the write was taken; a key refused at a commit is known: nothing written."""
    @functools.wraps(method)
    def written(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except StoreError:
            raise
        except PoolTimeout:   # ADR-0023 decision 5: no connection of its store came within its wait
            raise Busy(BUSY_SAID) from None
        except (IntegrityError, OperationalError) as exc:
            if _at_commit(exc) and not isinstance(exc, IntegrityError):
                raise _not_known(Conflict, exc) from None
            raise _with_words(Conflict(
                "the database did not take the write now (%s): another wrote at the same moment, or it was busy; "
                "nothing of it was written - ask again" % type(exc).__name__), exc) from None
        except SQLAlchemyError as exc:
            if _at_commit(exc):
                raise _not_known(StoreError, exc) from None
            raise _with_words(StoreError("the database failed (%s)" % type(exc).__name__), exc) from None
    written.writes = True
    return written


@contextlib.contextmanager
def _transaction(engine):
    """A write's transaction, as engine.begin() gives it - a failure at its commit itself marked (_at_commit)."""
    begun = engine.begin()
    c = begun.__enter__()
    try:
        yield c
    except BaseException as exc:
        if not begun.__exit__(type(exc), exc, exc.__traceback__):
            raise
    else:
        try:
            begun.__exit__(None, None, None)
        except SQLAlchemyError as exc:
            exc.raqib2_at_commit = True
            raise


def _at_commit(exc):
    return getattr(exc, "raqib2_at_commit", False)


def _not_known(kind, exc):
    """ADR-0024 C-5: the failure of a commit, of the kind it always had, in words that say what is known of it."""
    said = kind("the database failed at the commit of a write (%s): it is not known whether the write was taken - look "
                "at the record, or at what the write changes, before asking again" % type(exc).__name__)
    said.unsure = True
    return _with_words(said, exc)


def _paged(table, where, after, before, newest, limit):
    """A bounded read of a table by seq: after and before bound it, newest runs it from the newest down."""
    if after:
        where.append(table.c.seq > after)
    if before is not None:
        where.append(table.c.seq < before)
    order = table.c.seq.desc() if newest else table.c.seq
    return select(table).where(*where).order_by(order).limit(limit)


def _by_name(table, where, after):
    """After a name, in the order of (name, key): exact on every product, whatever its comparing of text."""
    if after is not None:
        _text(after, NAME, "after")
        where.append(or_(table.c.name > after, and_(table.c.name == after, table.c.key > name_key(after))))
    return where


def _past_place(stands, place, back=False):
    """ADR-0029 L-3: past a place in the order of endpoints(at=...) - (a word of ENDPOINTS_FIRST, a name) - or,
    back, ahead of it: by (stands, name, key), exact on every product as _by_name is."""
    if not isinstance(place, tuple) or len(place) != 2 or place[0] not in ENDPOINTS_FIRST:
        raise StoreError("a place in the order: (one of %s, a name)" % ", ".join(ENDPOINTS_FIRST))
    nth, name = ENDPOINTS_FIRST.index(place[0]), _text(place[1], NAME, "a place's name")

    def past(column, value):
        return column < value if back else column > value
    return or_(past(stands, nth), and_(stands == nth, or_(past(ENDPOINTS.c.name, name), and_(
        ENDPOINTS.c.name == name, past(ENDPOINTS.c.key, name_key(name))))))


# --- the store -------------------------------------------------------------------------------------------------

class Store:
    """The store over one database. Made by open() or make(); Source by open_source(), Target by open_empty().
    close() when done."""

    def __init__(self, engine, version):
        self._engine = engine
        self.version = version
        self.kind = engine.dialect.name

    @property
    def read_only(self):
        return False

    @property
    def copying(self):
        return False

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()

    def close(self):
        """Let go of the database's connections; reads and writes nothing."""
        self._engine.dispose()

    def _write(self):
        return _transaction(self._engine)

    def _read(self):
        return self._engine.connect()

    @staticmethod
    def _lock(c, tenant):
        """A-1: the first statement of a tenant's write - its own row written, changing nothing: a row lock on
        every product, and SQLite's write lock."""
        done = c.execute(update(TENANTS).where(TENANTS.c.tenant == tenant).values(made=TENANTS.c.made))
        if done.rowcount != 1:
            raise Unknown("no such tenant")

    @staticmethod
    def _lock_installation(c):
        """The first statement of a write of the installation's own: the schema's one row, unchanged."""
        c.execute(update(SCHEMA).where(SCHEMA.c.one == 1).values(version=SCHEMA.c.version))

    @staticmethod
    def _held_tenant(c, tenant):
        return c.execute(select(TENANTS.c.tenant).where(TENANTS.c.tenant == tenant)).first() is not None

    # the installation's own questions (INSTALLATION, ADR-0003 A-2 and B-1): the only methods without a tenant

    @_guarded
    def provider_tenants(self):
        """The provider's own list of tenants: their ids, in order. The web layer never calls it."""
        with self._read() as c:
            return list(c.execute(select(TENANTS.c.tenant).order_by(TENANTS.c.tenant)).scalars())

    @_guarded
    def timer_tenants(self, after=None, limit=BATCH):
        """ADR-0004 decision 5: the walk over tenants the server's timer alone makes (D-10: tenant by tenant, no
        query across tenants) - their ids, in order, after the id given, at most limit. No page calls it."""
        _limit(limit)
        where = [TENANTS.c.tenant > _tenant(after)] if after is not None else []
        with self._read() as c:
            return list(c.execute(select(TENANTS.c.tenant).where(*where).order_by(TENANTS.c.tenant)
                                  .limit(limit)).scalars())

    @_written
    def tenant_add(self, tenant, name, at, code=None, suffix=None):
        """Hold a new tenant under the id given (new_tenant_id()) and a name no other tenant holds, compared
        exactly (A-3); an id or a name held already is refused, unchanged. code: the digest of the installation's
        first-run code, kept beside this tenant (`raqib2 server init`); refused where one is kept already.
        suffix: its sign-in suffix (ADR-0008 decision 1), one in the installation - refused where held; where
        None, made from its name (suffix_of), and a number added where that one is held."""
        _tenant(tenant), _text(name, NAME, "name"), _time(at, "at")
        if code is not None:
            _hex(code, "code")
        _suffix(suffix)
        with self._write() as c:
            self._lock_installation(c)
            if code is not None and c.execute(select(FIRST_RUN.c.tenant).where(FIRST_RUN.c.first == 1)
                                              .limit(1)).first() is not None:
                raise StoreError("the installation's first-run code is kept already; nothing was changed")
            self._tenant_put(c, tenant, name, at, suffix)
            if code is not None:
                c.execute(insert(FIRST_RUN).values(tenant=tenant, digest=code, made=at, used=None, first=1))

    def _tenant_put(self, c, tenant, name, at, suffix):
        if self._held_tenant(c, tenant):
            raise StoreError("a tenant of that id is held already; nothing was changed")
        if c.execute(select(TENANTS.c.tenant).where(TENANTS.c.key == name_key(name))).first() is not None:
            raise StoreError("a tenant of that name is held already; nothing was changed")
        held = lambda s: c.execute(select(TENANTS.c.tenant).where(TENANTS.c.suffix == s)).first() is not None
        if suffix is not None:
            if held(suffix):
                raise StoreError("a tenant of that suffix is held already; nothing was changed")
        else:
            base = suffix_of(name)
            suffix, n = base, 1
            while held(suffix):
                n += 1
                suffix = "%s-%d" % (base[:28].strip("-"), n)
        c.execute(insert(TENANTS).values(tenant=tenant, key=name_key(name), name=name, made=at, suffix=suffix,
                                         factor=0))
        return suffix

    @_written
    def customer_add(self, tenant, name, suffix, at, code, ends):
        """ADR-0008 decision 4, the master page's: a new customer (as tenant_add) and the digest of the one-time code
        of its first administrator, kept beside it, good until ends (A-6). Returns its suffix."""
        _tenant(tenant), _text(name, NAME, "name"), _time(at, "at"), _hex(code, "code"), _suffix(suffix)
        _time(ends, "ends")
        with self._write() as c:
            self._lock_installation(c)
            made = self._tenant_put(c, tenant, name, at, suffix)
            c.execute(insert(FIRST_RUN).values(tenant=tenant, digest=code, made=at, used=None, first=0, ends=ends))
        return made

    @_guarded
    def customer_code(self, tenant):
        """A-6: the tenant's first administrator's code - {made, ends, used, withdrawn} - or None: none was made. used
        alone: taken by its giving; withdrawn alone: by an operator; both, of one time (ADR-0024 E-1): closed by the
        console, because an account stood; neither: open until ends."""
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(FIRST_RUN.c.made, FIRST_RUN.c.ends, FIRST_RUN.c.used, FIRST_RUN.c.withdrawn)
                            .where(FIRST_RUN.c.tenant == tenant)).first()
        return dict(row._mapping) if row is not None else None

    @_written
    def customer_code_make(self, tenant, code, at, ends, entry):
        """A-6: another code for the tenant's first administrator, good until ends, with entry in its record;
        refused where its first administrator was made."""
        _tenant(tenant), _hex(code, "code"), _time(at, "at"), _time(ends, "ends")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            row = c.execute(select(FIRST_RUN.c.used).where(FIRST_RUN.c.tenant == tenant)).first()
            if row is not None and row.used is not None:
                raise StoreError("its first administrator was made; nothing was changed")
            if c.execute(select(ACCOUNTS.c.key).where(ACCOUNTS.c.tenant == tenant).limit(1)).first() is not None:
                raise StoreError("it holds accounts; nothing was changed")
            c.execute(delete(FIRST_RUN).where(FIRST_RUN.c.tenant == tenant))
            c.execute(insert(FIRST_RUN).values(tenant=tenant, digest=code, made=at, used=None, first=0, ends=ends))
            self._record_entry(c, tenant, who, what, at)

    @_written
    def customer_code_withdraw(self, tenant, at, entry):
        """A-6: the tenant's open first-administrator code withdrawn, with entry in its record; Unknown where it
        holds none open."""
        _tenant(tenant), _time(at, "at")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            done = c.execute(update(FIRST_RUN).where(FIRST_RUN.c.tenant == tenant, FIRST_RUN.c.used.is_(None),
                                                     FIRST_RUN.c.withdrawn.is_(None)).values(withdrawn=at))
            if done.rowcount != 1:
                raise Unknown("no open code of this tenant")
            self._record_entry(c, tenant, who, what, at)

    @_guarded
    def tenant_signing(self, suffix=None):
        """ADR-0008 decisions 1 and 2: the tenant a sign-in names - by its suffix; with none, the one tenant where
        the installation holds one alone (ADR-0003 C-1) - or None. One read, whatever is found; no name of one
        organisation is tested against another's."""
        if suffix is not None and (not isinstance(suffix, str) or not SUFFIX.match(suffix)):
            suffix = PROVIDER_SUFFIX   # held by no tenant: the same one read, answered None
        with self._read() as c:
            if suffix is None:
                rows = list(c.execute(select(TENANTS.c.tenant).order_by(TENANTS.c.tenant).limit(2)).scalars())
                return rows[0] if len(rows) == 1 else None
            return c.execute(select(TENANTS.c.tenant).where(TENANTS.c.suffix == suffix)).scalar()

    @_guarded
    def directory(self, after=None, limit=BATCH, search=None):
        """ADR-0008 decision 4: the installation's directory of customers, by name - {tenant, name, suffix} - after
        the name given, at most limit; where search is given, those whose name or suffix holds it, whatever its
        case. It reads the directory alone, never a customer's data: the master page reads each customer's own
        through that customer's own calls (D-10)."""
        _limit(limit)
        where = _by_name(TENANTS, [], after)
        if search is not None:
            text = _text(search, NAME, "search").lower()
            where.append(or_(func.lower(TENANTS.c.name).contains(text, autoescape=True),
                             TENANTS.c.suffix.contains(text, autoescape=True)))
        with self._read() as c:
            rows = c.execute(select(TENANTS.c.tenant, TENANTS.c.name, TENANTS.c.suffix).where(*where)
                             .order_by(TENANTS.c.name, TENANTS.c.key).limit(limit))
            return [dict(row._mapping) for row in rows]

    # the provider's operators (ADR-0008 decisions 3, 5 and 6): the installation's own, of no organisation

    @_guarded
    def provider(self, code=None):
        """Decision 3: None where the installation was made without a provider; else {open: the first operator's
        code not yet taken, same: code (a digest) given is that code and it is open}."""
        if code is not None:
            _hex(code, "code")
        with self._read() as c:
            row = c.execute(select(PROVIDER.c.digest, PROVIDER.c.used)).first()
        if row is None:
            return None
        open_ = row.used is None
        return {"open": open_, "same": bool(open_ and code is not None and hmac.compare_digest(
            row.digest.encode("ascii"), code.encode("ascii")))}

    @_written
    def provider_add(self, code, at):
        """`raqib2 server init --provider`: the installation has a provider, and the digest of its first operator's
        one-time code is kept; refused where it has one."""
        _hex(code, "code"), _time(at, "at")
        with self._write() as c:
            self._lock_installation(c)
            if c.execute(select(PROVIDER.c.one)).first() is not None:
                raise StoreError("the installation has a provider already; nothing was changed")
            c.execute(insert(PROVIDER).values(one=1, digest=code, made=at, used=None))

    @_written
    def provider_take(self, code, name, kdf, salt, digest, at, line=None):
        """Decision 3, once: where the provider's code is not taken and its digest is code, make the first operator
        and void the code - and (ADR-0024 D-1) add line, (who, what), to the installation's record: one write. Any other
        case is one refusal, which says nothing of why."""
        _hex(code, "code"), _text(name, NAME, "name"), _secret(kdf, salt, digest), _time(at, "at")
        refused = NotOpen("no first run is open with that code; nothing was changed")
        with self._write() as c:
            self._lock_installation(c)
            row = c.execute(select(PROVIDER.c.digest).where(PROVIDER.c.used.is_(None))).first()
            if row is None or not hmac.compare_digest(row.digest.encode("ascii"), code.encode("ascii")):
                raise refused
            c.execute(update(PROVIDER).values(used=at))
            self._operator_put(c, name, kdf, salt, digest, at, name)
            if line is not None:
                self._installation_entry(c, *_entry(line), at)

    @staticmethod
    def _operator_put(c, name, kdf, salt, digest, at, maker):
        if c.execute(select(OPERATORS.c.key).where(OPERATORS.c.key == name_key(name))).first() is not None:
            raise NameHeld("an operator of that name is held already; nothing was changed")
        c.execute(insert(OPERATORS).values(key=name_key(name), name=name, kdf=kdf, salt=salt, digest=digest, made=at,
                                           maker=maker))

    @_written
    def operator_add(self, name, kdf, salt, digest, at, maker):
        """Decision 3: an operator made by an operator on the master page; a name held already is refused."""
        _text(name, NAME, "name"), _secret(kdf, salt, digest), _time(at, "at"), _text(maker, NAME, "maker")
        with self._write() as c:
            self._lock_installation(c)
            if c.execute(select(PROVIDER.c.one)).first() is None:
                raise StoreError("the installation has no provider; nothing was changed")
            self._operator_put(c, name, kdf, salt, digest, at, maker)

    @_guarded
    def operator(self, name):
        """The operator of exactly that name, with its kdf, salt, digest and second factor, or None."""
        _text(name, NAME, "name")
        with self._read() as c:
            row = c.execute(select(OPERATORS).where(OPERATORS.c.key == name_key(name))).first()
        return dict(row._mapping) if row is not None else None

    @_guarded
    def operators(self, after=None, limit=BATCH):
        """The operators by name, {name, made, maker, factor}: no salt, no digest, no key."""
        _limit(limit)
        where = _by_name(OPERATORS, [], after)
        with self._read() as c:
            rows = c.execute(select(OPERATORS.c.name, OPERATORS.c.made, OPERATORS.c.maker, OPERATORS.c.factor_key)
                             .where(*where).order_by(OPERATORS.c.name, OPERATORS.c.key).limit(limit))
            return [{"name": r.name, "made": r.made, "maker": r.maker, "factor": r.factor_key is not None}
                    for r in rows]

    @_written
    def operator_session_add(self, digest, operator, form, at, used_since, made_since, pending=False, checked=None,
                             line=None):
        """An operator's session, as session_add makes an account's (ADR-0003 B-10), bound to no customer. The
        sweep and the cap end sessions bound to no customer alone (A-1): an entered one ends by its leaving. ADR-0024
        B-2, B-3: checked, the digest its sign-in's password was checked against, is read again here, in the session's
        own write: an operator removed, or removed and its name made again, or whose second factor was turned on since
        (its session would be whole without its code) - Unknown, and nothing is written. D-6: line, the sign-in's entry
        of the installation's record, is of this same write."""
        _hex(digest, "digest"), _text(operator, NAME, "operator"), _text(form, WORD, "form"), _time(at, "at")
        _time(used_since, "used_since"), _time(made_since, "made_since")
        if checked is not None:
            _hex(checked, "checked")
        okey = name_key(operator)
        mine = OPERATOR_SESSIONS.c.operator_key == okey
        with self._write() as c:
            self._lock_installation(c)
            held = c.execute(select(OPERATORS.c.digest, OPERATORS.c.factor_key).where(OPERATORS.c.key == okey)).first()
            if held is None:
                raise Unknown("no operator of that name")
            if checked is not None and not hmac.compare_digest(str(held.digest), checked):
                raise Unknown("what the sign-in rested on no longer stands: another operator of that name")
            if checked is not None and held.factor_key is not None and not pending:
                raise Unknown("what the sign-in rested on no longer stands: a second factor is on since it was checked")
            free = OPERATOR_SESSIONS.c.tenant.is_(None)   # A-1: a session bound to a customer is never swept here
            c.execute(delete(OPERATOR_SESSIONS).where(mine, free, or_(OPERATOR_SESSIONS.c.used < used_since,
                                                                       OPERATOR_SESSIONS.c.made < made_since)))
            c.execute(insert(OPERATOR_SESSIONS).values(digest=digest, operator_key=okey, operator=operator, form=form,
                                                       made=at, used=at, pending=1 if pending else 0))
            kept = list(c.execute(select(OPERATOR_SESSIONS.c.digest).where(mine, free).order_by(
                OPERATOR_SESSIONS.c.made.desc(), OPERATOR_SESSIONS.c.digest)).scalars())
            for old in kept[SESSIONS_MOST:]:
                c.execute(delete(OPERATOR_SESSIONS).where(OPERATOR_SESSIONS.c.digest == old, free))
            if line is not None:
                self._installation_entry(c, *_entry(line), at)

    @_guarded
    def operator_session(self, digest):
        """The operator's session of that digest - {operator, form, made, used, pending, tenant, role, reason,
        factor} - or None where there is none or its operator is not there."""
        _hex(digest, "digest")
        s = OPERATOR_SESSIONS
        query = (select(s.c.operator, s.c.form, s.c.made, s.c.used, s.c.pending, s.c.tenant, s.c.role, s.c.reason,
                        OPERATORS.c.factor_key)
                 .select_from(s.join(OPERATORS, OPERATORS.c.key == s.c.operator_key)).where(s.c.digest == digest))
        with self._read() as c:
            row = c.execute(query).first()
        if row is None:
            return None
        out = dict(row._mapping)
        out["factor"] = out.pop("factor_key") is not None
        return out

    @_written
    def operator_session_used(self, digest, at, confirm=False, anew=None, line=None):
        """Mark the operator's session used at at. confirm: its code was given - it is pending no more, and it is
        named anew by the digest anew (A-3), only where it was pending. ADR-0024 D-6: line, the entry of the sign-in its
        code ends, is of this same write."""
        _hex(digest, "digest"), _time(at, "at")
        if line is not None and not confirm:
            raise StoreError("line: a sign-in's, of the write that makes its session whole")
        where = [OPERATOR_SESSIONS.c.digest == digest]
        values = {"used": at}
        if confirm:
            values.update(pending=0, digest=_hex(anew, "anew"))
            where.append(OPERATOR_SESSIONS.c.pending == 1)
        with self._write() as c:
            self._lock_installation(c)
            done = c.execute(update(OPERATOR_SESSIONS).where(*where).values(**values))
            if done.rowcount != 1:
                raise Unknown("no such session")
            if line is not None:
                self._installation_entry(c, *_entry(line), at)

    @_written
    def operator_session_end(self, digest):
        """End the operator's session of that digest, where it is bound to no customer (A-1: an entered session
        is left first, its leaving written); returns how many ended (0 or 1)."""
        _hex(digest, "digest")
        with self._write() as c:
            self._lock_installation(c)
            return c.execute(delete(OPERATOR_SESSIONS).where(OPERATOR_SESSIONS.c.digest == digest,
                                                             OPERATOR_SESSIONS.c.tenant.is_(None))).rowcount

    @_written
    def operator_enter(self, digest, expected, tenant, role=None, reason=None):
        """Decision 5 and A-1: move the operator's session from the customer expected (None: none) to tenant by one
        role (auditor or administrator) and the reason given; tenant None leaves. One write that names the
        customer it expects: where the session is not bound to it now, nothing is changed and False is returned.
        The entry and the leaving are written by the caller in that customer's own record, through its own call
        (D-10: never a write across them) - a leaving before the binding is taken away, an entry before it is
        given."""
        _hex(digest, "digest")
        if expected is not None:
            _tenant(expected)
        if tenant is not None:
            _tenant(tenant)
            if role not in ("auditor", "administrator"):
                raise StoreError("role: auditor or administrator")
            if reason is not None:
                _text(reason, REASON, "reason")
            values = {"tenant": tenant, "role": role, "reason": reason}
        else:
            values = {"tenant": None, "role": None, "reason": None}
        now_ = OPERATOR_SESSIONS.c.tenant.is_(None) if expected is None else OPERATOR_SESSIONS.c.tenant == expected
        with self._write() as c:
            self._lock_installation(c)
            done = c.execute(update(OPERATOR_SESSIONS).where(OPERATOR_SESSIONS.c.digest == digest, now_,
                                                             OPERATOR_SESSIONS.c.pending == 0).values(**values))
            return done.rowcount == 1

    @_written
    def operator_leave(self, digest, at, who, whats, end=False, lapsed=None):
        """ADR-0008 C-2: the session of that digest leaves the customer it is in, as the binding is read in this one
        write - the leaving's line (whats[role]) in that customer's record, written by who, and the binding taken
        away - and, end, the session ended. Returns {tenant, role} of the customer it left, or None: in none.
        lapsed (used_before, made_before): D-1, a lapse's ending - whether the session is lapsed still (last used
        before used_before, or made before made_before) is read in this write; where it is not - used since, or gone
        - nothing is written, the session is left as it is, and False is returned."""
        _hex(digest, "digest"), _time(at, "at"), _text(who, NAME, "who")
        if lapsed is not None:
            used_before, made_before = lapsed
            _time(used_before, "used_before"), _time(made_before, "made_before")
        s = OPERATOR_SESSIONS
        with self._write() as c:
            self._lock_installation(c)
            row = c.execute(select(s.c.tenant, s.c.role, s.c.used, s.c.made).where(s.c.digest == digest)).first()
            if lapsed is not None and (row is None or not (row.used < used_before or row.made < made_before)):
                return False
            left = None
            if row is not None and row.tenant is not None:
                self._lock(c, row.tenant)
                self._record_entry(c, row.tenant, who, whats[row.role], at)
                left = {"tenant": row.tenant, "role": row.role}
            if end:
                c.execute(delete(s).where(s.c.digest == digest))
            elif left is not None:
                c.execute(update(s).where(s.c.digest == digest).values(tenant=None, role=None, reason=None))
        return left

    @_written
    def operator_enter_one(self, digest, operator, tenant, role, reason, at, who, entered, whats):
        """ADR-0008 C-2: entering is one write - every session of the operator in a customer (this one too) left,
        each leaving's line (whats[role]) in its customer's record; then the entry's line (entered) in tenant's
        record and the session bound to it by role and reason. False where the session is not the operator's
        confirmed one (nothing written)."""
        _hex(digest, "digest"), _text(operator, NAME, "operator"), _tenant(tenant), _time(at, "at")
        _text(who, NAME, "who")
        if role not in ("auditor", "administrator"):
            raise StoreError("role: auditor or administrator")
        if reason is not None:
            _text(reason, REASON, "reason")
        s = OPERATOR_SESSIONS
        with self._write() as c:
            self._lock_installation(c)
            if c.execute(select(s.c.digest).where(s.c.digest == digest, s.c.operator_key == name_key(operator),
                                                  s.c.pending == 0)).first() is None:
                return False
            for row in c.execute(select(s.c.digest, s.c.tenant, s.c.role).where(
                    s.c.operator_key == name_key(operator), s.c.tenant.is_not(None)).order_by(s.c.digest)).fetchall():
                self._lock(c, row.tenant)
                self._record_entry(c, row.tenant, who, whats[row.role], at)
                c.execute(update(s).where(s.c.digest == row.digest).values(tenant=None, role=None, reason=None))
            self._lock(c, tenant)
            self._record_entry(c, tenant, who, entered, at)
            c.execute(update(s).where(s.c.digest == digest).values(tenant=tenant, role=role, reason=reason))
        return True

    @_guarded
    def operator_entries(self, operator):
        """A-1: the operator's sessions bound to a customer now - [{digest, tenant, role}] - so that entering one
        ends every other entry first."""
        _text(operator, NAME, "operator")
        s = OPERATOR_SESSIONS
        with self._read() as c:
            rows = c.execute(select(s.c.digest, s.c.tenant, s.c.role).where(
                s.c.operator_key == name_key(operator), s.c.tenant.is_not(None)).order_by(s.c.digest))
            return [dict(row._mapping) for row in rows]

    @_guarded
    def operator_sessions_lapsed(self, used_before, made_before, limit=BATCH):
        """A-1, the server's timer's: sessions bound to a customer that lapsed - last used before used_before, or
        made before made_before - [{digest, operator, tenant, role}], at most limit."""
        _time(used_before, "used_before"), _time(made_before, "made_before"), _limit(limit)
        s = OPERATOR_SESSIONS
        with self._read() as c:
            rows = c.execute(select(s.c.digest, s.c.operator, s.c.tenant, s.c.role).where(
                s.c.tenant.is_not(None), or_(s.c.used < used_before, s.c.made < made_before))
                .order_by(s.c.digest).limit(limit))
            return [dict(row._mapping) for row in rows]

    @_guarded
    def copy_entered(self, limit=BATCH_MOST):
        """ADR-0008 C-4, the copy's: who is entered in which customer now - [{operator, tenant, role}] - so that the
        copy writes each one's leaving where it arrives (the sessions themselves are not copied)."""
        _limit(limit)
        s = OPERATOR_SESSIONS
        with self._read() as c:
            rows = c.execute(select(s.c.operator, s.c.tenant, s.c.role).where(s.c.tenant.is_not(None))
                             .order_by(s.c.digest).limit(limit))
            return [dict(row._mapping) for row in rows]

    @_written
    def operator_remove(self, name, by):
        """A-2: the operator of that name removed by another (by), with its sessions; refused where it is the
        last, where by is itself, or where a session of it is still bound to a customer (A-1: it is left first,
        its leaving written)."""
        _text(name, NAME, "name"), _text(by, NAME, "by")
        key = name_key(name)
        with self._write() as c:
            self._lock_installation(c)
            if name_key(by) == key:
                raise StoreError("an operator does not remove itself; nothing was changed")
            if c.execute(select(OPERATORS.c.key).where(OPERATORS.c.key == key)).first() is None:
                raise Unknown("no operator of that name")
            if c.execute(select(func.count()).select_from(OPERATORS)).scalar_one() < 2:
                raise StoreError("the last operator is not removed; nothing was changed")
            if c.execute(select(OPERATOR_SESSIONS.c.digest).where(OPERATOR_SESSIONS.c.operator_key == key,
                                                                  OPERATOR_SESSIONS.c.tenant.is_not(None))
                         .limit(1)).first() is not None:
                raise StoreError("a session of it is in a customer: it leaves first; nothing was changed")
            c.execute(delete(OPERATOR_SESSIONS).where(OPERATOR_SESSIONS.c.operator_key == key))
            c.execute(delete(OPERATORS).where(OPERATORS.c.key == key))

    @_written
    def operator_factor_off(self, name):
        """A-2: the operator's second factor taken away (by itself, guarded; by another; by the server's own
        command). Returns whether one was on."""
        _text(name, NAME, "name")
        with self._write() as c:
            self._lock_installation(c)
            return _factor_off(c, OPERATORS, OPERATORS.c.key == name_key(name))

    @_written
    def operator_factor_pending_clear(self, before):
        """A-5, the server's timer's: operators' keys made before before and not confirmed, cleared. Returns how
        many."""
        _time(before, "before")
        with self._write() as c:
            self._lock_installation(c)
            return c.execute(update(OPERATORS).where(OPERATORS.c.factor_pending.is_not(None),
                                                     OPERATORS.c.factor_pending_at < before)
                             .values(factor_pending=None, factor_pending_at=None)).rowcount

    @_written
    def operator_code_add(self, code, at, ends, maker):
        """A-2: a one-time code for a new operator, who chooses its own name and password with it; kept as its
        digest, good until ends. Refused where the installation has no provider."""
        _hex(code, "code"), _time(at, "at"), _time(ends, "ends"), _text(maker, NAME, "maker")
        with self._write() as c:
            self._lock_installation(c)
            if c.execute(select(PROVIDER.c.one)).first() is None:
                raise StoreError("the installation has no provider; nothing was changed")
            c.execute(insert(OPERATOR_CODES).values(digest=code, made=at, ends=ends, maker=maker, used=None,
                                                    taker=None))

    @_guarded
    def operator_code_open(self, code, at):
        """A-2: whether a code of that digest makes an operator at at."""
        _hex(code, "code"), _time(at, "at")
        with self._read() as c:
            return c.execute(select(OPERATOR_CODES.c.digest).where(
                OPERATOR_CODES.c.digest == code, OPERATOR_CODES.c.used.is_(None), OPERATOR_CODES.c.ends > at)
                ).first() is not None

    @_written
    def operator_code_take(self, code, name, kdf, salt, digest, at, line=None):
        """A-2, once: the operator a code makes, of the name and the password its taker chose; the code void - and
        (ADR-0024 D-1) line, (who, what(the name of the operator who made the code)), in the installation's record: one
        write. Returns the name of the operator who made the code. Any other case is one refusal."""
        _hex(code, "code"), _text(name, NAME, "name"), _secret(kdf, salt, digest), _time(at, "at")
        with self._write() as c:
            self._lock_installation(c)
            row = c.execute(select(OPERATOR_CODES.c.maker).where(
                OPERATOR_CODES.c.digest == code, OPERATOR_CODES.c.used.is_(None), OPERATOR_CODES.c.ends > at)).first()
            if row is None:
                raise NotOpen("no first run is open with that code; nothing was changed")
            self._operator_put(c, name, kdf, salt, digest, at, row.maker)
            c.execute(update(OPERATOR_CODES).where(OPERATOR_CODES.c.digest == code).values(used=at, taker=name))
            if line is not None:
                self._installation_entry(c, *_entry((line[0], line[1](row.maker))), at)
        return row.maker

    @_guarded
    def operator_codes(self, limit=BATCH, skip=0):
        """ADR-0008 B-5: the new operators' codes, newest first, at most limit - each {digest, made, ends, maker,
        used, taker}: taken where used and taker are said, withdrawn where used is said and taker is not; the first
        skip passed (C-7: the master page's paging)."""
        _limit(limit)
        if isinstance(skip, bool) or not isinstance(skip, int) or not 0 <= skip <= BIGGEST:
            raise StoreError("skip: a count of codes")
        with self._read() as c:
            return [dict(row._mapping) for row in c.execute(select(
                OPERATOR_CODES.c.digest, OPERATOR_CODES.c.made, OPERATOR_CODES.c.ends, OPERATOR_CODES.c.maker,
                OPERATOR_CODES.c.used, OPERATOR_CODES.c.taker).order_by(OPERATOR_CODES.c.made.desc(),
                                                                         OPERATOR_CODES.c.digest).offset(skip).limit(limit))]

    @_guarded
    def operator_code_withdraw(self, code, at):
        """ADR-0008 B-5: a new operator's code not taken, withdrawn at at (its use ended with no taker); Unknown
        where no code of that digest is open."""
        _hex(code, "code"), _time(at, "at")
        with self._write() as c:
            self._lock_installation(c)
            done = c.execute(update(OPERATOR_CODES).where(
                OPERATOR_CODES.c.digest == code, OPERATOR_CODES.c.used.is_(None), OPERATOR_CODES.c.ends > at)
                .values(used=at, taker=None))
            if done.rowcount != 1:
                raise Unknown("no open code of that digest")

    # the installation's own record (A-7): chained as a tenant's record is, apart from every tenant's

    @_written
    def installation_record_add(self, who, what, at):
        """A-7: one entry of the installation's own record, chained as a tenant's record is. Returns {seq, prev,
        digest, line}."""
        _text(who, NAME, "who"), _time(at, "at")
        if not isinstance(what, str) or not what:
            raise StoreError("what: a text")
        with self._write() as c:
            self._lock_installation(c)
            return self._installation_entry(c, who, what, at)

    @staticmethod
    def _installation_line(seq, at, who, what, prev):
        return event.line(event.chained({"record": "installation", "n": seq, "at": at, "who": who, "what": what},
                                        prev))

    def _installation_entry(self, c, who, what, at):
        last = c.execute(select(INSTALLATION_RECORD.c.seq, INSTALLATION_RECORD.c.digest)
                         .order_by(INSTALLATION_RECORD.c.seq.desc()).limit(1)).first()
        seq = last.seq + 1 if last is not None else 1
        prev = last.digest if last is not None else event.FIRST
        line = self._installation_line(seq, at, who, what, prev)
        digest = event.digest(line)
        c.execute(insert(INSTALLATION_RECORD).values(seq=seq, at=at, who=who, what=what, prev=prev, digest=digest,
                                                     line=line))
        return {"seq": seq, "prev": prev, "digest": digest, "line": line}

    @_written
    def installation_record_reading(self, who, what, at, kinds, most, refused, refused_kind, probe=False):
        """ADR-0018 A-6: one line of an operator's reading (the provider's report made or taken) in the installation's
        own record, under the same bound of an hour as a tenant's readings (record_reading): past it nothing of the
        reading is written, and the refusal's line once that hour; probe judges the bound before a making. One write,
        the installation locked first. Returns {written, refused, until}."""
        _text(who, NAME, "who"), _time(at, "at")
        if not isinstance(what, str) or not what:
            raise StoreError("what: a text")
        if not isinstance(kinds, (tuple, list)) or not kinds or not all(isinstance(k, str) and k for k in kinds) or (
                not isinstance(refused_kind, str) or not refused_kind or not callable(refused)):
            raise StoreError("kinds: the texts a reading's line begins with; refused: its refusal's line")
        if isinstance(most, bool) or not isinstance(most, int) or not 1 <= most <= BATCH_MOST:
            raise StoreError("most: a number of lines from 1 to %d" % BATCH_MOST)
        hour = millis(at) // HOUR * HOUR
        since, until = _instant_text(hour), _instant_text(hour + HOUR)
        t = INSTALLATION_RECORD
        mine = and_(t.c.who == who, t.c.at >= since, t.c.at < until)
        with self._write() as c:
            self._lock_installation(c)
            count = c.execute(select(func.count()).select_from(t).where(mine, or_(
                *[t.c.what.startswith(k, autoescape=True) for k in kinds]))).scalar_one()
            if count < most:
                if not probe:
                    self._installation_entry(c, who, what, at)
                return {"written": not probe, "refused": False, "until": until}
            if c.execute(select(t.c.seq).where(mine, t.c.what.startswith(refused_kind, autoescape=True))
                         .limit(1)).first() is None:
                self._installation_entry(c, who, refused(until), at)
            return {"written": False, "refused": True, "until": until}

    @_guarded
    def installation_record(self, after=0, limit=BATCH, newest=False, before=None):
        """A-7: the installation's own record, as record() reads a tenant's."""
        _limit(limit), _seq(after, "after"), _seq(before, "before")
        if after is None:
            raise StoreError("after: a seq")
        with self._read() as c:
            return [dict(row._mapping) for row in c.execute(_paged(INSTALLATION_RECORD, [], after, before, newest,
                                                                   limit))]

    @_guarded
    def installation_record_check(self, after=0, limit=None):
        """A-7: the problems of the installation's own record, as record_check finds a tenant's."""
        _seq(after, "after")
        if after is None or after < 0:
            raise StoreError("after: a seq")
        if limit is not None:
            _limit(limit)
        problems, seq, head, left = [], after, event.FIRST, limit
        if after:
            with self._read() as c:
                head = c.execute(select(INSTALLATION_RECORD.c.digest).where(INSTALLATION_RECORD.c.seq == after)).scalar()
            if head is None:
                problems.append("entry %d: not there" % after)
        while left is None or left > 0:
            rows = self.installation_record(after=seq, limit=BATCH if left is None else min(BATCH, left))
            for row in rows:
                seq += 1
                line = self._installation_line(row["seq"], row["at"], row["who"], row["what"], row["prev"])
                if row["seq"] != seq:
                    problems.append("entry %d: numbered %d" % (seq, row["seq"]))
                    seq = row["seq"]
                if head is not None and row["prev"] != head:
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

    @_written
    def operator_factor_begin(self, name, key, at):
        """Decision 6: a key shown to the operator, sealed (A-5), waiting for a code before it counts."""
        _text(name, NAME, "name")
        with self._write() as c:
            self._lock_installation(c)
            _factor_begin(c, OPERATORS, OPERATORS.c.key == name_key(name), key, at)

    @_written
    def operator_factor_confirm(self, name, step, spare, at, entry=None):
        """Decision 6: the waiting key confirmed by a code of step, within ten minutes of its making (A-5): it
        counts from now, with the spare codes' digests - and (ADR-0024 D-9) entry in the installation's record, in the
        same write."""
        _text(name, NAME, "name")
        with self._write() as c:
            self._lock_installation(c)
            _factor_confirm(c, OPERATORS, OPERATORS.c.key == name_key(name), step, spare, at)
            if entry is not None:
                self._installation_entry(c, *_entry(entry), at)

    @_written
    def operator_factor_use(self, name, step=None, spare=None):
        """Decision 6: a code taken - of the time step given, only after the last taken; or a spare code's digest,
        once. Returns whether it was taken."""
        _text(name, NAME, "name")
        with self._write() as c:
            self._lock_installation(c)
            return _factor_use(c, OPERATORS, OPERATORS.c.key == name_key(name), step, spare)

    @_guarded
    def tenant_named(self, name):
        """The id of the tenant of exactly that name, or None: how a sign-in finds the organisation it names."""
        try:
            _text(name, NAME, "name")
        except StoreError:
            return None
        with self._read() as c:
            return c.execute(select(TENANTS.c.tenant).where(TENANTS.c.key == name_key(name))).scalar()

    @_guarded
    def first_run_open(self, code=None, at=None):
        """Whether the installation's first run is still open: a first-run code is kept that can be taken at at
        (ADR-0024 F-1: the one reading of it, _open_code's - never taken, never withdrawn, not ended); with code (a
        digest) given, whether it is that code (ADR-0003 B-8: checked before any password's digest)."""
        if code is None:
            return self._first_open(at)
        _hex(code, "code")   # ADR-0008: a customer's first administrator's code is a first run of its own
        if at is not None:   # A-6: a customer's code ends (at None: a code with no end alone); a withdrawn one is none
            _time(at, "at")
        with self._read() as c:
            row = c.execute(select(FIRST_RUN.c.digest).where(FIRST_RUN.c.digest == code, *_open_code(at))
                            .limit(1)).first()
        return row is not None and hmac.compare_digest(row.digest.encode("ascii"), code.encode("ascii"))

    def _first_open(self, at):
        if at is not None:
            _time(at, "at")
        with self._read() as c:
            return c.execute(select(FIRST_RUN.c.tenant).where(*_open_code(at), FIRST_RUN.c.first == 1)
                             .limit(1)).first() is not None

    @_written
    def first_run_take(self, code, admin, kdf, salt, digest, at, entry):
        """The first run, once: where the first-run code is not taken and its digest is code, make the first
        tenant's first administrator (admin: its password's kdf, salt and digest), void the code and add entry
        (who, what) to that tenant's administrators' record - all of it or nothing. Returns {tenant, name}, the
        first tenant's; any other case is one refusal, which says nothing of why."""
        _hex(code, "code"), _text(admin, NAME, "admin"), _secret(kdf, salt, digest), _time(at, "at")
        who, what = _entry(entry)
        refused = StoreError("no first run is open with that code; nothing was changed")
        with self._write() as c:
            self._lock_installation(c)
            row = c.execute(select(FIRST_RUN).where(FIRST_RUN.c.digest == code, *_open_code(at)).limit(1)).first()
            if row is None or not hmac.compare_digest(row.digest.encode("ascii"), code.encode("ascii")):
                raise refused
            self._lock(c, row.tenant)
            done = c.execute(update(FIRST_RUN).where(FIRST_RUN.c.tenant == row.tenant, FIRST_RUN.c.used.is_(None))
                             .values(used=at))
            if done.rowcount != 1:
                raise refused
            held = c.execute(select(TENANTS.c.name, TENANTS.c.suffix).where(TENANTS.c.tenant == row.tenant)).first()
            c.execute(insert(ACCOUNTS).values(tenant=row.tenant, key=name_key(admin), name=admin, role=ROLES[0],
                                              kdf=kdf, salt=salt, digest=digest, made=at, maker=who))
            self._record_entry(c, row.tenant, who, what, at)
        return {"tenant": row.tenant, "name": held.name, "suffix": held.suffix}

    @staticmethod
    def _attempt_keys(source, organisation, name, api=False):
        """The keys of an attempt's counts; an API request's apart from a sign-in's (ADR-0004 A-1)."""
        for value, what in ((source, "source"), (organisation, "organisation"), (name, "name")):
            if not isinstance(value, str):
                raise StoreError("%s: a text" % what)
        side = "api " if api else ""
        return {"source": digest_of(side + "source\0" + source),
                "account": digest_of(side + "account\0" + json.dumps([organisation, name], ensure_ascii=True))}

    @_written
    def attempt(self, source, organisation, name, at, since, judge, api=False):
        """ADR-0003 B-1: one attempt to sign in, counted in the step that reads its wait, before its password is
        looked at; attempts at once are one after another. The counts are the installation's and hold digests
        alone: of the source's address, and of the organisation's and the account's names as typed - known or
        not, the same reads and the same writes. judge(side, failed, last) gives the wait, in seconds, a count
        asks ("source" or "account"); where one asks a wait the attempt is not counted. Otherwise both are counted
        (a count whose last is before since begins again), and every row whose last is before since is swept.
        Returns {"source": seconds, "account": seconds}. api: an API request's, counted apart (ADR-0004 A-1)."""
        keys = self._attempt_keys(source, organisation, name, api)
        _time(at, "at"), _time(since, "since")
        with self._write() as c:
            self._lock_installation(c)
            rows = {side: c.execute(select(ATTEMPTS.c.failed, ATTEMPTS.c.last).where(ATTEMPTS.c.key == key)).first()
                    for side, key in keys.items()}
            waits = {side: judge(side, row.failed, row.last) if row is not None and row.last >= since else 0
                     for side, row in rows.items()}
            if any(waits.values()):
                return waits
            c.execute(delete(ATTEMPTS).where(ATTEMPTS.c.last < since))
            for side, key in keys.items():
                row = rows[side]
                if row is None or row.last < since:
                    c.execute(insert(ATTEMPTS).values(key=key, failed=1, last=at))
                else:
                    c.execute(update(ATTEMPTS).where(ATTEMPTS.c.key == key).values(
                        failed=min(row.failed + 1, 2 ** 31 - 1), last=at))
        return waits

    @_written
    def attempt_passed(self, source, organisation, name):
        """An attempt that signed in: the count of its names is forgotten, and the source's is one less."""
        keys = self._attempt_keys(source, organisation, name)
        with self._write() as c:
            self._lock_installation(c)
            c.execute(delete(ATTEMPTS).where(ATTEMPTS.c.key == keys["account"]))
            c.execute(update(ATTEMPTS).where(ATTEMPTS.c.key == keys["source"], ATTEMPTS.c.failed > 0)
                      .values(failed=ATTEMPTS.c.failed - 1))

    # tenants

    @_guarded
    def tenant(self, tenant):
        """The tenant's own row ({tenant, name, made, suffix, factor}), or None."""
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(TENANTS.c.tenant, TENANTS.c.name, TENANTS.c.made, TENANTS.c.suffix,
                                   TENANTS.c.factor).where(TENANTS.c.tenant == tenant)).first()
        return dict(row._mapping) if row is not None else None

    @_written
    def tenant_factor(self, tenant, required, at, entry):
        """ADR-0008 decision 6 (D-20): the organisation's setting - every account of it must have a second factor
        (required) or not - with entry in its record."""
        _tenant(tenant), _time(at, "at")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            c.execute(update(TENANTS).where(TENANTS.c.tenant == tenant).values(factor=1 if required else 0))
            self._record_entry(c, tenant, who, what, at)

    @_guarded
    def open_alarms(self, tenant):
        """ADR-0008 decision 4: the tenant's alarms held, by counts of its own - its events whose line says alarm:
        true, and the server's findings that carry one - {events, findings}."""
        _tenant(tenant)
        with self._read() as c:
            return {"events": c.execute(select(func.count()).select_from(EVENTS).where(
                        EVENTS.c.tenant == tenant, EVENTS.c.alarm == 1)).scalar_one(),
                    "findings": c.execute(select(func.count()).select_from(FINDINGS).where(
                        FINDINGS.c.tenant == tenant, FINDINGS.c.alarm == 1)).scalar_one()}

    # ADR-0011: the output to a collector, the tenant's one

    @_guarded
    def output(self, tenant):
        """Decisions 1, 4, 5: the tenant's output to a collector - its row, the token as it is held (sealed, never in
        plain) - and what waits past its marks ({events, findings}); None where none was ever set."""
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(OUTPUTS).where(OUTPUTS.c.tenant == tenant)).first()
            if row is None:
                return None
            form = c.execute(select(OUTPUT_FORM).where(OUTPUT_FORM.c.tenant == tenant)).first()
            if form is None:   # ADR-0019 decision 11: every output has its row from the tenth form's step on
                raise StoreError("the output's form is not kept: the store is moved forward by %s" % MOVE_COMMAND)
            out = dict(row._mapping)
            out.update({k: v for k, v in form._mapping.items() if k != "tenant"})
            out["told"] = json.loads(form.told) if form.told else None
            out["waiting"] = None if not row.enabled else {   # A-7: while off, what waits is not counted
                "events": c.execute(select(func.count()).select_from(EVENTS).where(
                    *_sent_events(tenant, row.events_mark))).scalar_one(),
                "findings": c.execute(select(func.count()).select_from(FINDINGS).where(
                    *_sent_findings(tenant, row.findings_mark))).scalar_one(),
                "record": c.execute(select(func.count()).select_from(RECORD).where(   # ADR-0019 decision 6
                    RECORD.c.tenant == tenant, RECORD.c.seq > form.record_mark)).scalar_one()}
        return out

    @_guarded
    def output_events(self, tenant, after=0, limit=BATCH):
        """A-3: the tenant's events the output sends, in order, after the seq given, at most limit: the lines that
        carry an alarm - of the agent's one list of kinds, saying alarm: true, or no event at all - and the breaks
        of a chain. A line of another kind that an older store holds whole is not among them."""
        _tenant(tenant), _limit(limit)
        if _seq(after, "after") is None:
            raise StoreError("after: a seq")
        with self._read() as c:
            return [self._event_row(row) for row in c.execute(
                select(EVENTS).where(*_sent_events(tenant, after)).order_by(EVENTS.c.seq).limit(limit))]

    @_guarded
    def output_findings(self, tenant, after=0, limit=BATCH):
        """ADR-0011 C-1: the tenant's findings of the server's own the output sends, in order, after the seq given, at
        most limit - every kind but those that speak of the output itself (OUTPUT_KINDS)."""
        _tenant(tenant), _limit(limit)
        if _seq(after, "after") is None:
            raise StoreError("after: a seq")
        with self._read() as c:
            return [dict(row._mapping) for row in c.execute(
                select(FINDINGS).where(*_sent_findings(tenant, after)).order_by(FINDINGS.c.seq).limit(limit))]

    @_guarded
    def output_record(self, tenant, after=0, limit=BATCH, upto=None):
        """ADR-0019 decision 6: the tenant's administrators' record as the output sends it, in order, after the seq
        given (and at most upto, where given), at most limit - each line's order, when, who, what, its digest and the
        digest before it; never its chained line, which names the store's own number of the organisation."""
        _tenant(tenant), _limit(limit), _seq(upto, "upto")
        if _seq(after, "after") is None:
            raise StoreError("after: a seq")
        where = [RECORD.c.tenant == tenant, RECORD.c.seq > after] + ([RECORD.c.seq <= upto] if upto is not None else [])
        with self._read() as c:
            return [dict(row._mapping) for row in c.execute(
                select(RECORD.c.seq, RECORD.c.at, RECORD.c.who, RECORD.c.what, RECORD.c.digest, RECORD.c.prev)
                .where(*where).order_by(RECORD.c.seq).limit(limit))]

    @_written
    def output_aside(self, tenant, count, detail, at):
        """ADR-0011 C-1: the events set aside in one pass of the output, said in one finding of its own (detail: their
        count and the first of them named, in the caller's words) - a finding the output never sends."""
        _tenant(tenant), _time(at, "at"), _text(detail, REASON, "detail")
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise StoreError("count: the events set aside, one or more")
        with self._write() as c:
            self._lock(c, tenant)
            return self._finding(c, tenant, OUTPUT_ASIDE, None, at, detail=detail)

    @_written
    def output_set(self, tenant, settings, at, entry):
        """Decisions 1, 2, 4: the tenant's output, set by its administrator, with entry in its record (which never
        holds the token). settings: address (OUTPUT_ADDRESS), token (sealed by the console; None keeps the one held),
        index, source, sourcetype (None or OUTPUT_FIELD_TEXT), trust (None: the system's store; else certificates'
        text), enabled, beginning. Turned on from off it sends what lies past the last line held now - or from the
        first where beginning - and is tried at once. ADR-0019: form, kind and path too (decisions 1, 7), and the
        record's mark beside the others (decision 6); a change of the address, form, kind or path, or the turning off,
        of an output that was on keeps the destination before (TOLD) and this act's record line, for the timer's next
        pass to tell first - and a second such change while one waits is Waits, nothing written. Returns output()."""
        _tenant(tenant), _time(at, "at")
        who, what = _entry(entry)
        given = _output_settings(settings)
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(OUTPUTS).where(OUTPUTS.c.tenant == tenant)).first()
            if given["token"] is None and held is None:
                raise StoreError("token: an output is first set with its token")
            none = given["token"] is None and not held.token   # ADR-0029 AK-3: none given, and none held
            if none and given["enabled"]:   # AL-2: never left on so; turned off, or kept off, it may be
                raise TokenNone("token: none was given, and the output holds none")
            form = c.execute(select(OUTPUT_FORM).where(OUTPUT_FORM.c.tenant == tenant)).first()
            if held is not None and form is None:
                raise StoreError("the output's form is not kept: the store is moved forward by %s" % MOVE_COMMAND)
            if held is not None and given["token"] is None and (   # ADR-0019 A-4: the secret entered again
                    given["address"], given["kind"], given["path"], given["trust"]) != (
                    held.address, form.kind, form.path, held.trust):
                raise (TokenNone if none else SecretNeeded)(
                    "a change of the address, the kind of destination or the trust, with no secret")
            told = _told(held, form, given)   # ADR-0019 decision 6: the destination before, where it is to be told
            if told is not None and form.told is not None:
                raise Waits("a change of the output's destination waits to be told to the destination before")
            values = {"address": given["address"], "target_index": given["index"], "source": given["source"],
                      "sourcetype": given["sourcetype"], "trust": given["trust"], "set_at": at, "set_by": who,
                      "enabled": 1 if given["enabled"] else 0, "next_try": 0,
                      "settings": (held.settings + 1) if held is not None else 1}
            if given["token"] is not None:
                values.update(token=given["token"], token_at=at)
            was = held is not None and held.enabled
            kept = {}
            if given["enabled"] and not was:
                top = {table: 0 if given["beginning"] else (
                    c.execute(select(func.max(table.c.seq)).where(table.c.tenant == tenant)).scalar() or 0)
                    for table in (EVENTS, FINDINGS)}
                values.update(events_mark=top[EVENTS], findings_mark=top[FINDINGS], failures=0, failing_since=None,
                              said=0)
                kept = dict(record_mark=0 if given["beginning"] else (   # ADR-0019 decision 6: the record's mark
                    c.execute(select(func.max(RECORD.c.seq)).where(RECORD.c.tenant == tenant)).scalar() or 0),
                    counted_since=at, **dict.fromkeys(OUTPUT_COUNTS, 0))
            elif not given["enabled"] and was:
                if held.failures:   # A-7: said as what it is, never as well
                    self._finding(c, tenant, OUTPUT_OFF, None, at, alarm=1, detail=_cut(
                        "the output to the collector was turned off while failing, at %s; failing since %s, %d "
                        "tries in a row; the last: %s" % (at, held.failing_since, held.failures, held.failure)))
                values.update(failures=0, failing_since=None, said=0)
            if held is None:
                values.update(tenant=tenant, failed_at=None, failure=None, sent_at=None, trial_asked=None,
                              trial_by=None, trial_at=None, trial_answer=None)
                values.setdefault("events_mark", 0), values.setdefault("findings_mark", 0)
                values.setdefault("failures", 0), values.setdefault("said", 0)
                c.execute(insert(OUTPUTS).values(**values))
            else:
                c.execute(update(OUTPUTS).where(OUTPUTS.c.tenant == tenant).values(**values))
            if form is not None and given["form"] != form.form:   # A-8: the counts begin again at a change of form
                kept = dict(kept, counted_since=at, **dict.fromkeys(OUTPUT_COUNTS, 0))
            line = self._record_entry(c, tenant, who, what, at)
            shape = {"form": given["form"], "kind": given["kind"], "path": given["path"]}
            if told is not None:   # decision 6: told first, by the timer's next pass, as this act's own line
                shape.update(told=json.dumps(told, sort_keys=True), told_seq=line["seq"])
            if form is None:
                c.execute(insert(OUTPUT_FORM).values(**dict(_form_row(tenant, given["form"], given["kind"],
                                                                      given["path"], 0), **dict(shape, **kept))))
            else:
                c.execute(update(OUTPUT_FORM).where(OUTPUT_FORM.c.tenant == tenant).values(**shape, **kept))
        return self.output(tenant)

    @_written
    def output_sent(self, tenant, marks, to, at, settings, aside=None, counts=None):
        """Decision 4: the collector said success for the whole batch read past marks ((events, findings), as
        output() gave them) under the settings counted (A-7): the marks move to `to`, where they and the settings
        are those still and the output is on (else nothing moves: False). Its failures in a row end; where its
        failing was written, a finding says it is well again. An event the collector refused for what it is passes
        the mark the same way (A-1); it stays in the store, and the pass says it in one finding - aside: (its count,
        its words), written in this same write before the marks move (ADR-0012 C-13). ADR-0019: the marks are three -
        the events', the findings' and the record's (decision 6); counts adds to OUTPUT_COUNTS what the batch carried
        (decision 9); nothing moves while a change waits to be told."""
        _tenant(tenant), _time(at, "at"), _seq(settings, "settings")
        marks, to = _marks(marks, "marks"), _marks(to, "to")
        if any(t < m for t, m in zip(to, marks)):
            raise StoreError("to: marks at or past the marks the batch was read from")
        counts = dict(counts or {})
        if set(counts) - set(OUTPUT_COUNTS) or any(
                isinstance(n, bool) or not isinstance(n, int) or not 0 <= n <= BIGGEST for n in counts.values()):
            raise StoreError("counts: of %s, each a count" % ", ".join(OUTPUT_COUNTS))
        if aside is not None:
            count, detail = aside
            _text(detail, REASON, "detail")
            if isinstance(count, bool) or not isinstance(count, int) or count < 1:
                raise StoreError("aside: the events set aside, one or more, and their words")
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(OUTPUTS).where(OUTPUTS.c.tenant == tenant)).first()
            form = c.execute(select(OUTPUT_FORM).where(OUTPUT_FORM.c.tenant == tenant)).first()
            if held is None or form is None or not held.enabled or (
                    held.events_mark, held.findings_mark, form.record_mark) != marks or (
                    held.settings != settings) or form.told is not None:
                return False
            if aside is not None:   # C-13: the finding first, in the write that moves the marks past them
                self._finding(c, tenant, OUTPUT_ASIDE, None, at, detail=aside[1])
            if held.said:
                self._finding(c, tenant, OUTPUT_WELL, None, at, alarm=0, detail=_cut(
                    "the output to the collector is well again at %s; it was failing since %s" % (
                        at, held.failing_since)))
            c.execute(update(OUTPUTS).where(OUTPUTS.c.tenant == tenant).values(
                events_mark=to[0], findings_mark=to[1], failures=0, failing_since=None, said=0, next_try=0,
                sent_at=at))
            c.execute(update(OUTPUT_FORM).where(OUTPUT_FORM.c.tenant == tenant).values(
                record_mark=to[2], **{k: getattr(form, k) + counts.get(k, 0) for k in OUTPUT_COUNTS}))
            return True

    @_written
    def output_told(self, tenant, seq, at, answer, taken):
        """ADR-0019 decision 6: the change of the output at the record's line seq was sent to the destination before
        by the timer's one bounded pass - taken, or not (answer: what came of it, in plain words of this tenant's own).
        The destination before is let go either way, so that the change takes effect; where it was not taken, an alarm
        of the server's own says so (OUTPUT_UNTOLD), and it leaves by the output as it is now. No record line is
        written (no pass of sending writes one). Returns False where that change waits no more."""
        _tenant(tenant), _seq(seq, "seq"), _time(at, "at"), _text(answer, REASON, "answer")
        with self._write() as c:
            self._lock(c, tenant)
            form = c.execute(select(OUTPUT_FORM).where(OUTPUT_FORM.c.tenant == tenant)).first()
            if form is None or form.told is None or form.told_seq != seq:
                return False
            if not taken:
                before = json.loads(form.told)
                self._finding(c, tenant, OUTPUT_UNTOLD, None, at, alarm=1, detail=_cut(   # A-1: the answer
                    "the change of the output in the record's line %d was not taken by the destination before: %s; "
                    "the change took effect all the same (the destination before: %s %s%s, in the form %s)" % (
                        seq, answer, before["kind"], before["address"], before["path"] or "", before["form"])))
#                   first, whole: a cut falls on the address, which holds no credential
            c.execute(update(OUTPUT_FORM).where(OUTPUT_FORM.c.tenant == tenant).values(
                told=None, told_seq=None, told_at=at, told_answer=answer))
            return True

    @_written
    def output_failed(self, tenant, failure, at):
        """Decision 5: a try that did not end in the collector's success, said in words of this tenant's own
        (failure: plain text, bounded): counted in a row, its time and words kept, the next try after a wait that
        grows (OUTPUT_WAITS); failing OUTPUT_FAILING_AFTER seconds or more, a finding of the server's own, once.
        The marks do not move: nothing is dropped. Returns {failures, next_try, said}, or None where it is off."""
        _tenant(tenant), _time(at, "at"), _text(failure, REASON, "failure")
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(OUTPUTS).where(OUTPUTS.c.tenant == tenant)).first()
            if held is None or not held.enabled:
                return None
            failures = held.failures + 1
            since = held.failing_since or at
            moment = millis(at)
            next_try = moment + 1000 * OUTPUT_WAITS[min(failures, len(OUTPUT_WAITS)) - 1]
            said = held.said
            if not said and moment - millis(since) >= 1000 * OUTPUT_FAILING_AFTER:
                self._finding(c, tenant, OUTPUT_FAILING, None, at, detail=_cut(
                    "the output to the collector is failing since %s: %d tries in a row; the last: %s" % (
                        since, failures, failure)))
                said = 1
            c.execute(update(OUTPUTS).where(OUTPUTS.c.tenant == tenant).values(
                failures=failures, failing_since=since, failed_at=at, failure=failure, next_try=next_try,
                said=said))
            return {"failures": failures, "next_try": next_try, "said": bool(said)}

    @_written
    def output_failing(self, tenant, at):
        """A-6, the timer's tick: where the output has been failing OUTPUT_FAILING_AFTER seconds or more at at and
        its failing is not written, the finding of the server's own, once. Returns whether it was written."""
        _tenant(tenant), _time(at, "at")
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(OUTPUTS).where(OUTPUTS.c.tenant == tenant)).first()
            if (held is None or not held.enabled or held.said or held.failing_since is None
                    or millis(at) - millis(held.failing_since) < 1000 * OUTPUT_FAILING_AFTER):
                return False
            self._finding(c, tenant, OUTPUT_FAILING, None, at, detail=_cut(
                "the output to the collector is failing since %s: %d tries in a row; the last: %s" % (
                    held.failing_since, held.failures, held.failure)))
            c.execute(update(OUTPUTS).where(OUTPUTS.c.tenant == tenant).values(said=1))
            return True

    @_written
    def output_trial_ask(self, tenant, at, entry):
        """A-2: a trial asked on the page, for the timer to send - at most one waiting; with entry in the record.
        Returns False where one waits already, or no output is set. ADR-0019 A-2: Waits where a change of the
        output waits to be told - nothing, a trial among it, goes by the new settings before; nothing is written."""
        _tenant(tenant), _time(at, "at")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(OUTPUTS.c.trial_asked).where(OUTPUTS.c.tenant == tenant)).first()
            if held is None or held.trial_asked is not None:
                return False
            if c.execute(select(OUTPUT_FORM.c.told).where(OUTPUT_FORM.c.tenant == tenant)).scalar() is not None:
                raise Waits("a change of the output waits to be told to the destination before")
            c.execute(update(OUTPUTS).where(OUTPUTS.c.tenant == tenant).values(trial_asked=at, trial_by=who))
            self._record_entry(c, tenant, who, what, at)
            return True

    @_written
    def output_trial_done(self, tenant, asked, answer, at, what):
        """A-2, A-5: the trial asked at asked was sent (or not) by the timer: its answer kept for the page, and a
        line in the record by who asked it saying what happened (what). Returns False where that one waits no more."""
        _tenant(tenant), _time(asked, "asked"), _time(at, "at"), _text(answer, REASON, "answer")
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(OUTPUTS.c.trial_asked, OUTPUTS.c.trial_by).where(
                OUTPUTS.c.tenant == tenant)).first()
            if held is None or held.trial_asked != asked:
                return False
            c.execute(update(OUTPUTS).where(OUTPUTS.c.tenant == tenant).values(
                trial_asked=None, trial_at=at, trial_answer=answer))
            self._record_entry(c, tenant, held.trial_by, what, at)
            return True

    @_guarded
    def output_private(self, tenant):
        """A-4: whether the provider's operator allowed a private network's address for this customer's output."""
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(OUTPUT_PRIVATE.c.allowed).where(OUTPUT_PRIVATE.c.tenant == tenant)).first()
        return bool(row and row.allowed)

    @_written
    def output_private_set(self, tenant, allowed, at, entry):
        """A-4: the provider's operator's word for this customer - a private network's address taken (allowed) or
        not - with entry in the customer's record."""
        _tenant(tenant), _time(at, "at")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            values = {"allowed": 1 if allowed else 0, "at": at, "by": who}
            if c.execute(select(OUTPUT_PRIVATE.c.tenant).where(OUTPUT_PRIVATE.c.tenant == tenant)).first() is None:
                c.execute(insert(OUTPUT_PRIVATE).values(tenant=tenant, **values))
            else:
                c.execute(update(OUTPUT_PRIVATE).where(OUTPUT_PRIVATE.c.tenant == tenant).values(**values))
            self._record_entry(c, tenant, who, what, at)

    # ADR-0012: groups, an endpoint's group, policies

    def _act(self, c, tenant, who, what, at, endpoint=None, alarm=0):
        """Decision 5, A-4: an act on a group, a policy or an endpoint's group - its line in the tenant's record,
        whole, and a finding of the server's own, which leaves by the output where the output is on: "by WHO: " and
        the line, and where that passes REASON bytes, cut with the cut said (CUT); an alarm where alarm is given."""
        self._record_entry(c, tenant, who, what, at)
        detail = "by %s: %s" % (who, what)
        if len(detail.encode("utf-8")) > REASON:
            detail = detail.encode("utf-8")[:REASON - len(CUT)].decode("utf-8", "ignore") + CUT
        self._finding(c, tenant, POLICY, endpoint, at, detail=detail, alarm=1 if alarm else 0)

    @staticmethod
    def _in_force(c, tenant):
        """{group's id: (number, word, made)} of every group of the tenant that had a policy: the one in force."""
        top = (select(POLICIES.c.group_id, func.max(POLICIES.c.number).label("number"))
               .where(POLICIES.c.tenant == tenant).group_by(POLICIES.c.group_id).subquery())
        query = (select(POLICIES.c.group_id, POLICIES.c.number, POLICIES.c.word, POLICIES.c.made)
                 .select_from(POLICIES.join(top, and_(POLICIES.c.group_id == top.c.group_id,
                                                      POLICIES.c.number == top.c.number)))
                 .where(POLICIES.c.tenant == tenant))
        return {row.group_id: (row.number, row.word, row.made) for row in c.execute(query)}

    def _group_rows(self, c, tenant):
        """Every group of the tenant - `all` first, then by name - with its policy in force ({id, name, made, maker,
        number, word, policy_made}; number 0 and the word none: never one)."""
        made = c.execute(select(TENANTS.c.made).where(TENANTS.c.tenant == tenant)).scalar()
        if made is None:
            return []
        rows = [{"id": ALL, "name": ALL_NAME, "made": made, "maker": None}] + [
            dict(row._mapping) for row in c.execute(
                select(GROUPS.c.id, GROUPS.c.name, GROUPS.c.made, GROUPS.c.maker).where(GROUPS.c.tenant == tenant)
                .order_by(GROUPS.c.name, GROUPS.c.key).limit(GROUPS_MOST))]
        force = self._in_force(c, tenant)
        for row in rows:
            row["number"], row["word"], row["policy_made"] = force.get(row["id"], (0, NO_POLICY, None))
        return rows

    def _groups(self, c, tenant):
        """Every group of the tenant (_group_rows) with its endpoints' count (endpoints)."""
        rows = self._group_rows(c, tenant)
        counts = {row.group_id: row.count for row in c.execute(
            select(MEMBERS.c.group_id, func.count().label("count")).where(MEMBERS.c.tenant == tenant)
            .group_by(MEMBERS.c.group_id))}
        total = c.execute(select(func.count()).select_from(ENDPOINTS).where(ENDPOINTS.c.tenant == tenant)).scalar_one()
        for row in rows:   # an endpoint in a group not kept is counted in none (A-6)
            row["endpoints"] = (total - sum(n for g, n in counts.items() if g != ALL)) if row["id"] == ALL else (
                counts.get(row["id"], 0))
        return rows

    @staticmethod
    def _group_held(c, tenant, group):
        return group == ALL or c.execute(select(GROUPS.c.id).where(GROUPS.c.tenant == tenant,
                                                                     GROUPS.c.id == group)).first() is not None

    @staticmethod
    def _name_held(c, tenant, name, other=None):
        """A-7: a name held whatever its letters' case - `all`, in any case, the first group's alone."""
        if group_key(name) == group_key(ALL_NAME):
            return True
        where = [GROUPS.c.tenant == tenant, GROUPS.c.key == group_key(name)]
        if other is not None:
            where.append(GROUPS.c.id != other)
        return c.execute(select(GROUPS.c.id).where(*where)).first() is not None

    @_guarded
    def group_list(self, tenant):
        """Decision 1: the tenant's groups, `all` first and then by name, at most GROUPS_MOST: {id, name, made,
        maker (None for `all`), endpoints, number, word, policy_made} - the policy in force, or number 0 and none."""
        _tenant(tenant)
        with self._read() as c:
            return self._groups(c, tenant)

    @_written
    def group_add(self, tenant, group, name, at, entry):
        """Decision 1: a new group of the tenant, of an id (random, 32 hexadecimal digits, never ALL) and a name no
        other of its groups holds (nor `all`), with entry in the record; at most GROUPS_MOST groups, `all` among
        them."""
        _tenant(tenant), _group(group), _text(name, NAME, "name"), _time(at, "at")
        who, what = _entry(entry)
        if group == ALL:
            raise StoreError("group: the id of `all` is not a new group's")
        with self._write() as c:
            self._lock(c, tenant)
            if c.execute(select(func.count()).select_from(GROUPS).where(GROUPS.c.tenant == tenant)).scalar_one() >= (
                    GROUPS_MOST - 1):
                raise StoreError("the tenant holds %d groups, the most; nothing was changed" % GROUPS_MOST)
            if self._name_held(c, tenant, name):
                raise StoreError("a group of that name is held in this tenant already; nothing was changed")
            if self._group_held(c, tenant, group) or c.execute(select(POLICIES.c.number).where(
                    POLICIES.c.tenant == tenant, POLICIES.c.group_id == group).limit(1)).first() is not None:
                raise Conflict("a group of that id was held; ask again with another")
            c.execute(insert(GROUPS).values(tenant=tenant, id=group, key=group_key(name), name=name, made=at,
                                            maker=who))
            self._act(c, tenant, who, what, at)

    @_written
    def group_rename(self, tenant, group, name, at, entry):
        """Decision 1: the tenant's group named anew (never `all`), with entry in the record; Unknown where it holds
        no such group."""
        _tenant(tenant), _group(group), _text(name, NAME, "name"), _time(at, "at")
        who, what = _entry(entry)
        if group == ALL:
            raise StoreError("the group all keeps its name; nothing was changed")
        with self._write() as c:
            self._lock(c, tenant)
            if not self._group_held(c, tenant, group):
                raise Unknown("no such group in this tenant")
            if self._name_held(c, tenant, name, other=group):
                raise StoreError("a group of that name is held in this tenant already; nothing was changed")
            c.execute(update(GROUPS).where(GROUPS.c.tenant == tenant, GROUPS.c.id == group).values(
                key=group_key(name), name=name))
            self._act(c, tenant, who, what, at)

    @_written
    def group_remove(self, tenant, group, at, entry):
        """Decision 1: the tenant's group removed where it holds no endpoint (never `all`), with entry in the
        record; its policies stay held, under its id. Unknown where it holds no such group."""
        _tenant(tenant), _group(group), _time(at, "at")
        who, what = _entry(entry)
        if group == ALL:
            raise StoreError("the group all is never removed; nothing was changed")
        with self._write() as c:
            self._lock(c, tenant)
            if not self._group_held(c, tenant, group):
                raise Unknown("no such group in this tenant")
            if c.execute(select(MEMBERS.c.endpoint_key).where(MEMBERS.c.tenant == tenant, MEMBERS.c.group_id == group)
                         .limit(1)).first() is not None:
                raise StoreError("the group holds endpoints: a group is removed when it holds none; nothing was "
                                 "changed")
            c.execute(delete(GROUPS).where(GROUPS.c.tenant == tenant, GROUPS.c.id == group))
            self._act(c, tenant, who, what, at)

    @_written
    def endpoint_move(self, tenant, name, group, at, entry):
        """Decision 1: the tenant's endpoint of that name moved to one of its groups (`all` too), with entry in the
        record; Unknown where it holds no such endpoint or group; refused where it is in that group already."""
        _tenant(tenant), _text(name, NAME, "name"), _group(group), _time(at, "at")
        who, what = _entry(entry)
        key = name_key(name)
        with self._write() as c:
            self._lock(c, tenant)
            if c.execute(select(ENDPOINTS.c.key).where(ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.key == key)
                         ).first() is None or not self._group_held(c, tenant, group):
                raise Unknown("no such endpoint or group in this tenant")
            where = and_(MEMBERS.c.tenant == tenant, MEMBERS.c.endpoint_key == key)
            held = c.execute(select(MEMBERS.c.group_id).where(where)).scalar()
            if (held or ALL) == group:
                raise StoreError("the endpoint is in that group already; nothing was changed")
            if held is None:
                c.execute(insert(MEMBERS).values(tenant=tenant, endpoint_key=key, group_id=group, moved=at, mover=who))
            else:
                c.execute(update(MEMBERS).where(where).values(group_id=group, moved=at, mover=who))
            self._act(c, tenant, who, what, at, endpoint=name)

    @_guarded
    def group_endpoints(self, tenant, group, after=None, limit=BATCH):
        """Decision 1: the names of the tenant's endpoints in one of its groups, by name, after the name given, at
        most limit."""
        _tenant(tenant), _group(group), _limit(limit)
        joined = ENDPOINTS.outerjoin(MEMBERS, and_(MEMBERS.c.tenant == ENDPOINTS.c.tenant,
                                                   MEMBERS.c.endpoint_key == ENDPOINTS.c.key))
        where = _by_name(ENDPOINTS, [ENDPOINTS.c.tenant == tenant], after)
        where.append(or_(MEMBERS.c.group_id.is_(None), MEMBERS.c.group_id == ALL) if group == ALL else
                     MEMBERS.c.group_id == group)
        with self._read() as c:
            return list(c.execute(select(ENDPOINTS.c.name).select_from(joined).where(*where)
                                  .order_by(ENDPOINTS.c.name, ENDPOINTS.c.key).limit(limit)).scalars())

    @_written
    def policy_add(self, tenant, group, number, document, at, entry, reason=None, offs=None, kind="change",
                   from_word=None, alarm=False):
        """Decisions 2, 3, 5: the group's next policy - number, the one after the policy in force the change was
        judged against (Stale where another was made since: nothing kept) - holding document (its fixed bytes,
        judged before), with entry in the record; reason: the words given (None: none); offs: {rule: the reason
        it was turned off} of the rules its document turns off; kind and from_word: a change, a way back or a copy,
        and the word of the policy whose document it holds; alarm (A-4): its finding carries one - it turns a rule
        off or removes one. Returns {number, word}."""
        _tenant(tenant), _group(group), _document(document), _time(at, "at")
        word = policy_word(number, document)
        who, what = _entry(entry)
        if reason is not None:
            _text(reason, REASON, "reason")
        offs = dict(offs or {})
        if any(not isinstance(k, str) or not isinstance(v, str) for k, v in offs.items()):
            raise StoreError("offs: {rule: the reason it was turned off}")
        if kind not in POLICY_KINDS or (from_word is None) != (kind == "change"):
            raise StoreError("kind: one of %s; from_word given for a way back or a copy alone" % ", ".join(
                POLICY_KINDS))
        if from_word is not None and not (from_word == NO_POLICY or POLICY_WORD.match(from_word)):
            raise StoreError("from_word: a policy's word")
        with self._write() as c:
            self._lock(c, tenant)
            if not self._group_held(c, tenant, group):
                raise Unknown("no such group in this tenant")
            held = self._in_force(c, tenant).get(group, (0, NO_POLICY, None))
            if held[0] != number - 1:
                raise Stale("the group's policy was made anew since the one this change was judged against; nothing "
                            "was kept")
            c.execute(insert(POLICIES).values(
                tenant=tenant, group_id=group, number=number, word=word, document=document,
                digest=hashlib.sha256(document.encode("ascii")).hexdigest(), made=at, maker=who, reason=reason,
                offs=json.dumps(offs, sort_keys=True, ensure_ascii=True), kind=kind, from_word=from_word))
            self._act(c, tenant, who, what, at, alarm=alarm)
        return {"number": number, "word": word}

    @_guarded
    def policies(self, tenant, group, before=None, limit=BATCH):
        """Decision 3: the history of one of the tenant's groups, newest first, before the number given, at most
        limit: {number, word, made, maker, reason, kind, from_word} - no document."""
        _tenant(tenant), _group(group), _limit(limit), _seq(before, "before")
        where = [POLICIES.c.tenant == tenant, POLICIES.c.group_id == group]
        if before is not None:
            where.append(POLICIES.c.number < before)
        with self._read() as c:
            return [dict(row._mapping) for row in c.execute(
                select(POLICIES.c.number, POLICIES.c.word, POLICIES.c.made, POLICIES.c.maker, POLICIES.c.reason,
                       POLICIES.c.kind, POLICIES.c.from_word).where(*where)
                .order_by(POLICIES.c.number.desc()).limit(limit))]

    @_guarded
    def policy(self, tenant, group, number=None):
        """Decisions 2, 3: one policy of one of the tenant's groups - of that number, or the one in force - whole:
        {group_id, number, word, document, digest, made, maker, reason, offs (a dict), kind, from_word}; or None."""
        _tenant(tenant), _group(group), _seq(number, "number")
        where = [POLICIES.c.tenant == tenant, POLICIES.c.group_id == group]
        if number is not None:
            where.append(POLICIES.c.number == number)
        with self._read() as c:
            row = c.execute(select(POLICIES).where(*where).order_by(POLICIES.c.number.desc()).limit(1)).first()
        if row is None:
            return None
        out = dict(row._mapping)
        out.pop("tenant")
        out["offs"] = json.loads(out["offs"])
        return out

    @staticmethod
    def _state(member, group, said, endpoint=None, places=None):
        """Decisions 6, 7, A-6: one endpoint's group and the policy in force there, and what it said of its own. A
        group not kept is said so (kept False), with no policy: nothing falls back to `all`. ADR-0014 E-4: places -
        what it last said of its protected places: None where it never said a beat this store kept them of (no row),
        else {places: None (its last beat said no list: not said) or [{label, state, why, cut}], more, other, at}."""
        out = {"group": member.group_id if member is not None else ALL, "kept": group is not None,
               "group_name": group["name"] if group is not None else None,
               "number": group["number"] if group is not None else 0,
               "word": group["word"] if group is not None else None,
               "made": group["policy_made"] if group is not None else None,
               "moved": member.moved if member is not None else None,
               "heard": endpoint.heard if endpoint is not None else None,
               "quiet": endpoint.quiet if endpoint is not None else None,
               "said": None if said is None else {
                   "takes": bool(said.takes), "word": said.word, "since": said.since, "at": said.at,
                   "off": json.loads(said.off) if said.off is not None else None, "more": said.more,
                   "refused_word": said.refused_word, "refused": said.refused, "refused_cut": bool(said.refused_cut)},
               "places": None if places is None else {
                   "places": json.loads(places.places) if places.places is not None else None, "more": places.more,
                   "other": places.other, "at": places.at}}
        return out

    @_guarded
    def policy_states(self, tenant, names):
        """Decisions 6, 7: of each of the tenant's endpoints named (at most BATCH_MOST), its group and the policy in
        force there, and what it said of its own: {name: {group, kept, group_name, number, word, made, moved, heard,
        quiet, said}} - said None where it never said it takes policies, else {takes, word, since, at, off (None: it
        said no list), more, refused_word, refused, refused_cut}; a group not kept (A-6): kept False, no word. A name
        the tenant holds no endpoint of is not in it."""
        _tenant(tenant)
        names = list(names)
        if len(names) > BATCH_MOST:
            raise StoreError("names: at most %d" % BATCH_MOST)
        keys = {name_key(_text(n, NAME, "name")): n for n in names}
        if not keys:
            return {}
        with self._read() as c:
            held = {row.key: row for row in c.execute(select(ENDPOINTS.c.key, ENDPOINTS.c.name, ENDPOINTS.c.heard,
                                                             ENDPOINTS.c.quiet).where(
                ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.key.in_(list(keys))))}
            members = {row.endpoint_key: row for row in c.execute(select(MEMBERS).where(
                MEMBERS.c.tenant == tenant, MEMBERS.c.endpoint_key.in_(list(held))))}
            said = {row.endpoint_key: row for row in c.execute(select(POLICY_SAID).where(
                POLICY_SAID.c.tenant == tenant, POLICY_SAID.c.endpoint_key.in_(list(held))))}
            places = {row.endpoint_key: row for row in c.execute(select(PLACES_SAID).where(
                PLACES_SAID.c.tenant == tenant, PLACES_SAID.c.endpoint_key.in_(list(held))))}
            groups = {g["id"]: g for g in self._group_rows(c, tenant)}
        out = {}
        for key, row in held.items():
            member = members.get(key)
            out[row.name] = self._state(member, groups.get(member.group_id if member is not None else ALL), said.get(
                key), row, places.get(key))
        return out

    @_guarded
    def places_overview(self, tenant, group=None, after=None, limit=BATCH):
        """ADR-0014 E-4, E-5, G-5 (P4.4): of the tenant's endpoints - of one of its groups where given - by name, after
        the name given, at most limit: {name, group, os (the system it said of itself, or None), engine (its engine's
        version, as it said it), places (None where it never said its places, or its last beat said no list of them;
        else what it last said, [{label, state, why, cut}]), more, other, held (P4.4b, I-4: the word of the policy it
        says it holds; None where it says nothing of policies), refused (the word of a policy it says it refused)} -
        from what each said, never from what the console sent."""
        _tenant(tenant), _limit(limit)
        if group is not None:
            _group(group)
        joined = ENDPOINTS.outerjoin(MEMBERS, and_(MEMBERS.c.tenant == ENDPOINTS.c.tenant,
                                                   MEMBERS.c.endpoint_key == ENDPOINTS.c.key)).outerjoin(
            PLACES_SAID, and_(PLACES_SAID.c.tenant == ENDPOINTS.c.tenant, PLACES_SAID.c.endpoint_key == ENDPOINTS.c.key)
        ).outerjoin(POLICY_SAID, and_(POLICY_SAID.c.tenant == ENDPOINTS.c.tenant,
                                      POLICY_SAID.c.endpoint_key == ENDPOINTS.c.key))
        where = _by_name(ENDPOINTS, [ENDPOINTS.c.tenant == tenant], after)
        if group is not None:
            where.append(or_(MEMBERS.c.group_id.is_(None), MEMBERS.c.group_id == ALL) if group == ALL else
                         MEMBERS.c.group_id == group)
        with self._read() as c:
            rows = list(c.execute(select(ENDPOINTS.c.name, ENDPOINTS.c.os, ENDPOINTS.c.engine, MEMBERS.c.group_id,
                                         PLACES_SAID.c.places, PLACES_SAID.c.more, PLACES_SAID.c.other,
                                         POLICY_SAID.c.takes, POLICY_SAID.c.word, POLICY_SAID.c.refused_word)
                                  .select_from(joined).where(*where)
                                  .order_by(ENDPOINTS.c.name, ENDPOINTS.c.key).limit(limit)))
        return [{"name": r.name, "group": r.group_id or ALL, "os": r.os, "engine": r.engine,
                 "places": json.loads(r.places) if r.places is not None else None, "more": r.more or 0,
                 "other": r.other or 0, "held": r.word if r.takes else None,
                 "refused": r.refused_word if r.takes else None} for r in rows]

    @_guarded
    def endpoint_policy(self, tenant, name):
        """A-6: one endpoint's group and the policy in force there, read for that endpoint alone (its beat, the
        document's road) - as policy_states gives one, but heard, quiet and said none; None where the tenant holds no
        endpoint of that name."""
        _tenant(tenant), _text(name, NAME, "name")
        key = name_key(name)
        with self._read() as c:
            if c.execute(select(ENDPOINTS.c.key).where(ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.key == key)
                         ).first() is None:
                return None
            member = c.execute(select(MEMBERS).where(MEMBERS.c.tenant == tenant, MEMBERS.c.endpoint_key == key)).first()
            gid = member.group_id if member is not None else ALL
            group = None
            if self._group_held(c, tenant, gid):
                name_ = ALL_NAME if gid == ALL else c.execute(select(GROUPS.c.name).where(
                    GROUPS.c.tenant == tenant, GROUPS.c.id == gid)).scalar()
                row = c.execute(select(POLICIES.c.number, POLICIES.c.word, POLICIES.c.made).where(
                    POLICIES.c.tenant == tenant, POLICIES.c.group_id == gid).order_by(POLICIES.c.number.desc())
                    .limit(1)).first()
                group = {"id": gid, "name": name_, "number": row.number if row is not None else 0,
                         "word": row.word if row is not None else NO_POLICY,
                         "policy_made": row.made if row is not None else None}
        return self._state(member, group, None)

    @_guarded
    def policy_worded(self, tenant, word, group=None):
        """A-6: the tenant's policy of a word (an endpoint's, as it said it) - of the group given where that group
        holds one of the word, else the latest made of any - {group_id, number, word, offs, made}; None where the
        tenant keeps none of that word."""
        _tenant(tenant), _text(word, WORD, "word")
        if group is not None:
            _group(group)
        with self._read() as c:
            rows = list(c.execute(select(POLICIES.c.group_id, POLICIES.c.number, POLICIES.c.word, POLICIES.c.offs,
                                         POLICIES.c.made).where(POLICIES.c.tenant == tenant, POLICIES.c.word == word)
                                  .order_by(POLICIES.c.made.desc(), POLICIES.c.group_id).limit(BATCH)))
        if not rows:
            return None
        row = next((r for r in rows if r.group_id == group), rows[0])
        return {"group_id": row.group_id, "number": row.number, "word": row.word, "offs": json.loads(row.offs),
                "made": row.made}

    @_written
    def console_finding(self, tenant, detail, at, kind=CONSOLE):
        """ADR-0013 decisions 5, 7: a start of the console that fell back from its settings - or (A-4, kind
        CONSOLE_ENDING) the pair in force ended or ending - a finding of the organisation's (the installation holds
        it alone), with an alarm (detail: the server's words). ADR-0022: or a break-glass sign-in while single sign-on
        is on (SSO_LOCAL), or a provider's sign-in refused as an alarm (SSO_REFUSED). Its number."""
        _tenant(tenant), _text(detail, REASON, "detail"), _time(at, "at")
        if kind not in (CONSOLE, CONSOLE_ENDING, SSO_LOCAL, SSO_REFUSED, SSO_BOUND):   # ADR-0022 decisions 11, 12, A-8
            raise StoreError("kind: a finding of the console's own settings")
        with self._write() as c:
            self._lock(c, tenant)
            return self._finding(c, tenant, kind, None, at, detail=detail, alarm=1)

    @_written
    def judging_ended(self, tenant, detail, at):
        """A-1: a judging of the tenant's policy ended by the server at its bound - a finding of the tenant's, of no
        alarm (detail: the server's words). Returns its number."""
        _tenant(tenant), _text(detail, REASON, "detail"), _time(at, "at")
        with self._write() as c:
            self._lock(c, tenant)
            return self._finding(c, tenant, JUDGING, None, at, detail=detail, alarm=0)

    # endpoints

    @_written
    def endpoint_heard(self, tenant, name, engine, policy, blind, at, beat=None, waiting=None, more=False,
                       file=None, identity=None, origin=None, identity_digest=None, local=None, left=(), said=None,
                       places=None, notices=None):
        """The tenant's endpoint by the name it gave: its engine's and policy's versions, what it cannot see (a
        list of texts), when the server heard it (at, the server's clock) and the beat it said, in seconds (None:
        it said none now - the beat it said last is kept, BEAT where it never said one); held, or held anew. The
        moment after which it is silent is written with it (A-5). ADR-0012 decision 6: said - what its agent said of
        its policy beside its word (_said: it takes policies, the rules its engine reported off, a refusal), kept
        whole in place of the last; None: its agent says nothing of policies (taking none). ADR-0014 E-4: places -
        what it said of its protected places (_places), kept in place of the last; None: its beat said nothing of
        them, kept as not said where it said them before (a row of an endpoint that never did is not made).
        ADR-0015 decision 7: notices - the counts of what it told the person at the machine (_notices), kept in place of
        the last; None: its beat said nothing of them, and the last it said is kept."""
        _tenant(tenant), _text(name, NAME, "name"), _text(engine, WORD, "engine"), _text(policy, WORD, "policy")
        _time(at, "at")
        beat = _beat(beat)
        if not isinstance(blind, (list, tuple)) or not all(isinstance(x, str) and x for x in blind):
            raise StoreError("blind: a list of texts, what the endpoint cannot see")
        if file is not None:
            if file:
                _text(file, REASON, "file")
            else:
                file = ""
        if waiting is not None and (isinstance(waiting, bool) or not isinstance(waiting, int) or not 0 <= waiting <= (
                BIGGEST)):
            raise StoreError("waiting: a number of lines")
        identity, origin, local = _identity(identity), _origin(origin), _origin(local)
        if identity_digest is not None:
            _hex(identity_digest, "identity_digest")
        said, places, notices = _said(said), _places(places), _notices(notices)
        with self._write() as c:
            self._lock(c, tenant)
            self._hear(c, tenant, name, at, engine=engine, policy=policy, blind=blind, beat=beat, waiting=waiting,
                       more=1 if more else 0, file=file, identity=identity, origin=origin,
                       identity_digest=identity_digest, local=local, left=_left(left))
            self._said_put(c, tenant, name, policy, at, said)
            self._places_put(c, tenant, name, at, places)
            self._notices_put(c, tenant, name, at, notices)
            self._group_kept(c, tenant, name, at)

    def _notices_put(self, c, tenant, name, at, notices):
        """ADR-0015 decision 7, inside a tenant's write: what the endpoint said it told its person, in place of the last
        (the moment alone where it did not change); None: nothing said now, the last kept."""
        if notices is None:
            return
        where = and_(NOTICES_SAID.c.tenant == tenant, NOTICES_SAID.c.endpoint_key == name_key(name))
        held = c.execute(select(NOTICES_SAID).where(where)).first()
        values = dict(notices, at=at)
        if held is None:
            c.execute(insert(NOTICES_SAID).values(tenant=tenant, endpoint_key=name_key(name), **values))
        else:
            c.execute(update(NOTICES_SAID).where(where).values(**values))

    @_guarded
    def notices_said(self, tenant, name):
        """ADR-0015 decision 7: what one of the tenant's endpoints last said it told the person at the machine -
        {made, policy, nobody, since, at, before (A-7), road (A-4: its counts, or None)} - or None where it never said
        it."""
        _tenant(tenant), _text(name, NAME, "name")
        with self._read() as c:
            row = c.execute(select(NOTICES_SAID).where(NOTICES_SAID.c.tenant == tenant,
                                                       NOTICES_SAID.c.endpoint_key == name_key(name))).first()
        if row is None:
            return None
        road = {key: getattr(row, "road_%s" % key) for key in ROAD_COUNTS}
        return {"made": row.made, "policy": row.policy, "nobody": row.nobody, "since": row.since, "at": row.at,
                "before": row.before, "road": None if any(v is None for v in road.values()) else road}

    @_guarded
    def notices_unsaid(self, tenant, group):
        """ADR-0015 decision 2, as ADR-0014 G-5: the count of a group's endpoints that never said what they told their
        people (an agent of 0.21.0 or before), by one count of the database's."""
        _tenant(tenant), _group(group)
        joined = ENDPOINTS.outerjoin(MEMBERS, and_(MEMBERS.c.tenant == ENDPOINTS.c.tenant,
                                                   MEMBERS.c.endpoint_key == ENDPOINTS.c.key)).outerjoin(
            NOTICES_SAID, and_(NOTICES_SAID.c.tenant == ENDPOINTS.c.tenant,
                               NOTICES_SAID.c.endpoint_key == ENDPOINTS.c.key))
        where = [ENDPOINTS.c.tenant == tenant, NOTICES_SAID.c.endpoint_key.is_(None),
                 or_(MEMBERS.c.group_id.is_(None), MEMBERS.c.group_id == ALL) if group == ALL else
                 MEMBERS.c.group_id == group]
        with self._read() as c:
            return int(c.execute(select(func.count()).select_from(joined).where(*where)).scalar() or 0)

    def _places_put(self, c, tenant, name, at, places):
        """ADR-0014 E-4, inside a tenant's write: what the endpoint said of its protected places, in place of the last,
        written again only where it changed (the moment alone else). A beat that says nothing of them after one that
        did is kept as not said (places None); an endpoint that never said them has no row: shown as not having
        said."""
        where = and_(PLACES_SAID.c.tenant == tenant, PLACES_SAID.c.endpoint_key == name_key(name))
        held = c.execute(select(PLACES_SAID).where(where)).first()
        values = {"places": None, "more": 0, "other": 0, "at": at} if places is None else {
            "places": json.dumps(places["places"], ensure_ascii=True, sort_keys=True)
            if places["places"] is not None else None, "more": places["more"], "other": places["other"], "at": at}
        if held is None:
            if places is not None:
                c.execute(insert(PLACES_SAID).values(tenant=tenant, endpoint_key=name_key(name), **values))
            return
        whole = held._mapping
        if all(whole[key] == value for key, value in values.items() if key != "at"):
            c.execute(update(PLACES_SAID).where(where).values(at=at))
        else:
            c.execute(update(PLACES_SAID).where(where).values(**values))

    def _group_kept(self, c, tenant, name, at):
        """A-6, inside a tenant's write: where the endpoint's group is not one the store keeps, a finding with an
        alarm, once for each move that put it there - nothing falls back to `all`."""
        member = c.execute(select(MEMBERS.c.group_id, MEMBERS.c.moved).where(
            MEMBERS.c.tenant == tenant, MEMBERS.c.endpoint_key == name_key(name))).first()
        if member is None or self._group_held(c, tenant, member.group_id):
            return
        if c.execute(select(FINDINGS.c.seq).where(
                FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key == name_key(name), FINDINGS.c.kind == GROUP_LOST,
                FINDINGS.c.moment >= millis(member.moved)).limit(1)).first() is None:
            self._finding(c, tenant, GROUP_LOST, name, at, alarm=1, detail=_cut(
                "it was moved at %s to a group this store does not keep: it is given no policy, and no group's "
                "policy is taken for it" % member.moved))

    def _said_put(self, c, tenant, name, word, at, said):
        """ADR-0012 decision 6, inside a tenant's write: what the endpoint said of its policy, in place of the last;
        since when it says its word is kept while the word is the same. An agent that says nothing of policies after
        one that did is taking none again (takes 0); one that never did has no row."""
        where = and_(POLICY_SAID.c.tenant == tenant, POLICY_SAID.c.endpoint_key == name_key(name))
        held = c.execute(select(POLICY_SAID.c.takes, POLICY_SAID.c.word, POLICY_SAID.c.since,
                                POLICY_SAID.c.refused_word, POLICY_SAID.c.refused).where(where)).first()
        if said is None:
            if held is not None and held.takes:
                c.execute(update(POLICY_SAID).where(where).values(takes=0, at=at))
            return
        refused = said["refused"]
        if refused is not None and (changed_by_another(refused["why"]) or not_the_policys(refused["why"])) and (
                held is None or not held.takes or (held.refused_word, (held.refused or "")[:SAYING_CUT]) != (
                    refused["policy"], refused["why"][:SAYING_CUT])):   # ADR-0014 I-8: once, judged on its cut form
            if not_the_policys(refused["why"]):   # ADR-0014 B-0: an alarm of its own, once each time said
                self._said_not_policy(c, tenant, name, at, refused["why"])
            else:
                self._said_another(c, tenant, name, at, refused["why"])   # ADR-0013 decision 9: once each time said
        values = {"takes": 1, "word": word, "at": at, "more": said["more"],
                  "off": json.dumps(said["off"], ensure_ascii=True) if said["off"] is not None else None,
                  "since": held.since if held is not None and held.takes and held.word == word else at,
                  "refused_word": refused["policy"] if refused else None,
                  "refused": refused["why"] if refused else None,
                  "refused_cut": 1 if refused and refused["cut"] else 0}
        if held is None:
            c.execute(insert(POLICY_SAID).values(tenant=tenant, endpoint_key=name_key(name), **values))
            return
        whole = c.execute(select(POLICY_SAID).where(where)).first()._mapping   # ADR-0012 C-13: what it said is
        if all(whole[key] == value for key, value in values.items() if key != "at"):   # written again only where it
            c.execute(update(POLICY_SAID).where(where).values(at=at))                # changed; the moment alone else
        else:
            c.execute(update(POLICY_SAID).where(where).values(**values))

    def _said_another(self, c, tenant, name, at, why):
        """ADR-0013 decision 9, inside a tenant's write: an endpoint says its engine's rules were changed by another -
        a finding with an alarm, under the bound of the findings an endpoint's own sending causes (A-5)."""
        detail = ("its engine's rules were changed by another: it brought them to the catalog as it comes, and says "
                  "so: %s" % why)
        if len(detail.encode("utf-8")) > REASON:
            detail = detail.encode("utf-8")[:REASON - len(CUT)].decode("utf-8", "ignore") + CUT
        self._endpoint_finding(c, tenant, ANOTHER, name, at, detail, alarm=1)

    def _said_not_policy(self, c, tenant, name, at, why):
        """ADR-0014 B-0 (P4.4), inside a tenant's write: an endpoint says that the rules in force are not its policy's
        (its engine's folder not its service's own, or open to others; it takes no policy while that stands) - a
        finding of its own with an alarm, under the bound of the findings an endpoint's own sending causes (A-5)."""
        detail = ("the rules its engine judges with are not its policy's: its engine's folder is not its service's "
                  "own, or is open to others, and it takes no policy while that stands; it says: %s" % why)
        if len(detail.encode("utf-8")) > REASON:
            detail = detail.encode("utf-8")[:REASON - len(CUT)].decode("utf-8", "ignore") + CUT
        self._endpoint_finding(c, tenant, NOT_POLICY, name, at, detail, alarm=1)

    def _hear(self, c, tenant, name, at, engine=None, policy=None, blind=None, beat=None, waiting=None, more=None,
              file=None, identity=None, origin=None, judge=True, identity_digest=None, local=None, left=()):
        """ADR-0004 decisions 3 and 5, inside a tenant's write: the endpoint heard at at - held anew, or made where
        engine is given - and where the line of its silence was written, the line that it is heard again. Returns
        whether that line was written."""
        key = name_key(name)
        where = and_(ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.key == key)
        held = c.execute(select(ENDPOINTS.c.beat, ENDPOINTS.c.silent, ENDPOINTS.c.heard, ENDPOINTS.c.file,
                                ENDPOINTS.c.identity, ENDPOINTS.c.origin, ENDPOINTS.c.address, ENDPOINTS.c.hardware)
                         .where(where)).first()
        if held is None and engine is None:
            raise Unknown("no endpoint of that name in this tenant")
        beat = beat if beat is not None else held.beat if held is not None else BEAT
        row = {"heard": at, "beat": beat, "quiet": millis(at) + SILENT_BEATS * beat * 1000, "silent": 0}
        if file is not None:
            row["file"] = file or None
        for column, value in (("engine", engine), ("policy", policy), ("waiting", waiting), ("more", more)):
            if value is not None:
                row[column] = value
        if blind is not None:
            row["blind"] = json.dumps(list(blind), ensure_ascii=True)
        before = json.loads(held.identity) if held is not None and held.identity else None
        hardware = None
        if identity is not None:
            row.update(identity=json.dumps(identity, sort_keys=True, ensure_ascii=True), identity_at=at,
                       host=identity["host"], os=identity["system"], identity_digest=identity_digest)
            named = _universal(identity)
            if named:   # A-5: a beat that names none changes nothing
                known = json.loads(held.hardware) if held is not None and held.hardware else []
                hardware = (named, known)
                row["hardware"] = json.dumps((named + [m for m in known if m not in named])[:HARDWARE_MOST])
        if origin is not None:
            row.update(origin=origin, origin_at=at)
        if local is not None:
            row["address"] = local
        if identity is not None or origin is not None or local is not None:
            row["said"] = _searched(identity or before, origin or (held.origin if held is not None else None),
                                    local or (held.address if held is not None else None))
        if held is None:
            row.setdefault("policy", NO_POLICY)
            row.setdefault("blind", "[]")
            row.setdefault("waiting", 0)
            c.execute(insert(ENDPOINTS).values(tenant=tenant, key=key, name=name, breaks=0, **row))
            if left:
                self._identity_finding(c, tenant, IDENTITY_LEFT, name, at, "; ".join(left), alarm=0)
            return False
        c.execute(update(ENDPOINTS).where(where).values(**row))
        if left:   # A-4: what was left out is said, with no alarm; the beat goes on
            self._identity_finding(c, tenant, IDENTITY_LEFT, name, at, "; ".join(left), alarm=0)
        if judge and identity is not None and before is not None:   # ADR-0007 decision 3
            self._identity_findings(c, tenant, name, at, before, identity, hardware)
        if file is not None and (file or None) != held.file:   # A-2: said once, and again when it changes
            self._endpoint_finding(c, tenant, GAP if file else FILE, name, at,
                                   file or "the engine's file is read again", alarm=1 if file else 0)
        if held.silent:
            self._finding(c, tenant, HEARD_AGAIN, name, at, heard=held.heard, beat=held.beat)
            return True
        return False

    def _identity_findings(self, c, tenant, name, at, before, now_, hardware):
        """ADR-0007 decision 3 and A-5: hardware addresses not locally administered, where there were some before
        and are some now and none is shared - another machine sending with this credential - a finding with an
        alarm; a host name or addresses that changed, one with none, at most once an hour."""
        if hardware is not None and hardware[1] and not set(hardware[0]) & set(hardware[1]):
            self._identity_finding(c, tenant, OTHER_MACHINE, name, at, _cut(
                "its hardware addresses (not locally administered) were %s; now %s - none the same: another machine "
                "sends with this credential, or every interface of it was replaced" % (
                    _listed(hardware[1]), _listed(hardware[0]))), alarm=1)
            return
        if c.execute(select(func.count()).select_from(FINDINGS).where(
                FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key == name_key(name),
                FINDINGS.c.kind == IDENTITY_CHANGED, FINDINGS.c.moment > millis(at) - HOUR)).scalar_one():
            return   # A-5: a change is said at most once an hour; the page shows the last said
        said = []
        if before.get("host") != now_.get("host"):
            said.append("its host name was %s; now %s" % (before.get("host"), now_.get("host")))
        both = [{a for i in s.get("interfaces", []) for a in i.get("ipv4", []) + i.get("ipv6", [])}
                for s in (before, now_)]
        if both[0] != both[1]:
            said.append("its addresses were %s; now %s" % (_listed(both[0]), _listed(both[1])))
        if said:
            self._identity_finding(c, tenant, IDENTITY_CHANGED, name, at, _cut("; ".join(said)), alarm=0)

    def _identity_finding(self, c, tenant, kind, name, at, detail, alarm):
        """A-5: an identity finding, under a bound of its own (IDENTITY_AN_HOUR an hour for an endpoint), apart from
        the one kept for gaps; past it, counted, and said by the next that is written."""
        key = name_key(name)
        where = and_(ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.key == key)
        held = c.execute(select(func.count()).select_from(FINDINGS).where(
            FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key == key, FINDINGS.c.kind.in_(IDENTITY_KINDS),
            FINDINGS.c.moment > millis(at) - HOUR)).scalar_one()
        if held >= IDENTITY_AN_HOUR:
            c.execute(update(ENDPOINTS).where(where).values(identity_unwritten=ENDPOINTS.c.identity_unwritten + 1))
            return None
        count = c.execute(select(ENDPOINTS.c.identity_unwritten).where(where)).scalar() or 0
        if count:
            detail = _cut("%d findings of its identity were not written before this one, past %d in an hour; %s" % (
                count, IDENTITY_AN_HOUR, detail))
            c.execute(update(ENDPOINTS).where(where).values(identity_unwritten=0))
        return self._finding(c, tenant, kind, name, at, detail=detail, alarm=alarm)

    def _endpoint_finding(self, c, tenant, kind, name, at, detail, alarm=1):
        """A-5: a finding one endpoint's sending causes, at most FINDINGS_AN_HOUR of them in an hour; past the bound
        it is counted, not written, and the next that may be written is first said by one line: how many were not.
        Returns its number, or None where it was not written."""
        key = name_key(name)
        if not self._room(c, tenant, key, at):
            c.execute(update(ENDPOINTS).where(ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.key == key)
                      .values(unwritten=ENDPOINTS.c.unwritten + 1))
            return None
        self._unwritten(c, tenant, key, name, at)
        return self._finding(c, tenant, kind, name, at, detail=detail, alarm=alarm)

    @staticmethod
    def _room(c, tenant, key, at):
        held = c.execute(select(func.count()).select_from(FINDINGS).where(
            FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key == key, FINDINGS.c.kind.in_(ENDPOINT_CAUSED),
            FINDINGS.c.moment > millis(at) - HOUR)).scalar_one()
        return held < FINDINGS_AN_HOUR

    def _unwritten(self, c, tenant, key, name, at):
        """The line that says how many of an endpoint's findings were not written, where any were (A-5)."""
        where = and_(ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.key == key)
        count = c.execute(select(ENDPOINTS.c.unwritten).where(where)).scalar() or 0
        if count:
            self._finding(c, tenant, UNWRITTEN, name, at, detail="%d findings of this endpoint were not written: "
                          "more than %d in an hour" % (count, FINDINGS_AN_HOUR))
            c.execute(update(ENDPOINTS).where(where).values(unwritten=0))

    @staticmethod
    def _finding(c, tenant, kind, name, at, heard=None, beat=None, detail=None, alarm=None):
        """One line of the server's own findings, chained as the record is (decision 5: apart from every chain of
        an endpoint's)."""
        last = c.execute(select(FINDINGS.c.seq, FINDINGS.c.digest).where(FINDINGS.c.tenant == tenant)
                         .order_by(FINDINGS.c.seq.desc()).limit(1)).first()
        seq = last.seq + 1 if last is not None else 1
        prev = last.digest if last is not None else event.FIRST
        said = {"tenant": tenant, "n": seq, "at": at, "kind": kind}
        if name is not None:
            said["endpoint"] = name
        for word, value in (("heard", heard), ("beat", beat), ("detail", detail)):
            if value is not None:
                said[word] = value
        line = event.line(event.chained(said, prev))
        if alarm is None:
            alarm = 0 if kind == HEARD_AGAIN else 1
        c.execute(insert(FINDINGS).values(tenant=tenant, seq=seq, at=at, kind=kind, moment=millis(at),
                                          endpoint_key=name_key(name) if name is not None else None,
                                          endpoint=name, heard=heard, beat=beat, detail=detail, alarm=alarm, prev=prev,
                                          digest=event.digest(line), line=line))
        return seq

    @_written
    def heard(self, tenant, endpoint, at):
        """ADR-0004 decision 3: the tenant's endpoint was heard at at, by the server's clock (every request of its
        own); where its silence was said, the line that it is heard again is written. Returns whether it was."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint"), _time(at, "at")
        with self._write() as c:
            self._lock(c, tenant)
            return self._hear(c, tenant, endpoint, at)

    @_written
    def silences(self, tenant, at):
        """ADR-0004 decision 5, the server's timer's: each of the tenant's endpoints silent at at whose silence has
        no line yet gets one - which endpoint, last heard, its beat - once for each silence; at most BATCH at a
        call. Returns how many lines were written."""
        _tenant(tenant), _time(at, "at")
        moment = millis(at)
        with self._write() as c:
            self._lock(c, tenant)
            me = c.execute(select(TENANTS.c.passed, TENANTS.c.hold).where(TENANTS.c.tenant == tenant)).first()
            mine = TENANTS.c.tenant == tenant
            if me.passed is not None and not -TICK * 1000 <= moment - millis(me.passed) <= STALE * 1000:
                hold = moment + HOLD * 1000
                self._finding(c, tenant, ABSENT, None, at, heard=me.passed, detail=(
                    "silence was not judged from %s to %s: the server was down, or its clock jumped; no silence is "
                    "judged for %d s after" % (me.passed, at, HOLD)))
                c.execute(update(TENANTS).where(mine).values(passed=at, hold=hold))
                return 0
            if me.hold is not None and moment < me.hold:
                c.execute(update(TENANTS).where(mine).values(passed=at))
                return 0
            rows = list(c.execute(select(ENDPOINTS.c.key, ENDPOINTS.c.name, ENDPOINTS.c.heard, ENDPOINTS.c.beat)
                                  .where(ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.quiet < moment,
                                         ENDPOINTS.c.silent == 0).order_by(ENDPOINTS.c.key).limit(BATCH)))
            for row in rows:
                self._finding(c, tenant, SILENT, row.name, at, heard=row.heard, beat=row.beat)
                c.execute(update(ENDPOINTS).where(ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.key == row.key)
                          .values(silent=1))
            held = list(c.execute(select(ENDPOINTS.c.key, ENDPOINTS.c.name).where(
                ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.unwritten > 0).order_by(ENDPOINTS.c.key).limit(BATCH)))
            for row in held:
                if self._room(c, tenant, row.key, at):
                    self._unwritten(c, tenant, row.key, row.name, at)
            if len(rows) < BATCH:
                c.execute(update(TENANTS).where(mine).values(passed=at))
        return len(rows)

    @_guarded
    def passed(self, tenant):
        """A-6: the time of the server's timer's last whole pass of the tenant, or None: never."""
        _tenant(tenant)
        with self._read() as c:
            return c.execute(select(TENANTS.c.passed).where(TENANTS.c.tenant == tenant)).scalar()

    @_guarded
    def findings_count(self, tenant):
        """A-5: the count of the tenant's server's findings, and of those that carry an alarm."""
        _tenant(tenant)
        count = select(func.count()).select_from(FINDINGS).where(FINDINGS.c.tenant == tenant)
        with self._read() as c:
            return {"findings": c.execute(count).scalar_one(),
                    "alarms": c.execute(count.where(FINDINGS.c.alarm == 1)).scalar_one()}

    @_guarded
    def alarms_count(self, tenant, newest=None):
        """ADR-0029 E-6: how many alarms the tenant holds, by a count alone and no line read: its events
        whose line says alarm: true, and its server's findings that carry one and are no silence (SILENT:
        that is the endpoint's own state, counted by alarms()). Where newest is given, only among the newest
        so many of each of the two lists, as events(alarmed) and findings() page them; None: over all it
        holds."""
        _tenant(tenant)
        if newest is not None:
            _limit(newest)
        events = select(EVENTS.c.seq).where(EVENTS.c.tenant == tenant, EVENTS.c.alarm == 1)
        found = select(FINDINGS.c.kind, FINDINGS.c.alarm).where(FINDINGS.c.tenant == tenant)
        if newest is not None:
            events = events.order_by(EVENTS.c.seq.desc()).limit(newest)
            found = found.order_by(FINDINGS.c.seq.desc()).limit(newest)
        events, found = events.subquery(), found.subquery()
        with self._read() as c:
            return c.execute(select(func.count()).select_from(events)).scalar_one() + c.execute(
                select(func.count()).select_from(found).where(
                    found.c.alarm == 1, found.c.kind.notin_((SILENT, HEARD_AGAIN)))).scalar_one()

    @_written
    def gap_add(self, tenant, endpoint, detail, at):
        """ADR-0004 decision 4: a gap the tenant's endpoint's agent found in the engine's file, a finding with its
        own line (rule 4). Returns its number."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint"), _time(at, "at"), _text(detail, REASON, "detail")
        with self._write() as c:
            self._lock(c, tenant)
            self._hear(c, tenant, endpoint, at)
            return self._endpoint_finding(c, tenant, GAP, endpoint, at, detail)

    @_guarded
    def findings(self, tenant, endpoint=None, after=0, limit=BATCH, newest=False, before=None):
        """The tenant's server's findings, in order, at most limit: after and before the seq given, newest first
        where newest, of one endpoint where it is named."""
        _tenant(tenant), _limit(limit), _seq(after, "after"), _seq(before, "before")
        if after is None:
            raise StoreError("after: a seq")
        where = [FINDINGS.c.tenant == tenant]
        if endpoint is not None:
            where.append(FINDINGS.c.endpoint_key == name_key(_text(endpoint, NAME, "endpoint")))
        with self._read() as c:
            return [dict(row._mapping) for row in c.execute(_paged(FINDINGS, where, after, before, newest, limit))]

    # enrolment (ADR-0004 decision 2)

    @_written
    def token_add(self, tenant, digest, ends, uses, at, entry, address=None, fetch=None):
        """An enrolment token of the tenant, kept as the digest of its random part (never the token), good until
        ends (at most TOKEN_HOURS_MOST after at) for uses enrolments (1 to TOKEN_USES_MOST); entry (who, what) is
        added to the record with it, all or nothing."""
        _tenant(tenant), _hex(digest, "digest"), _time(ends, "ends"), _time(at, "at")
        if isinstance(uses, bool) or not isinstance(uses, int) or not 1 <= uses <= TOKEN_USES_MOST:
            raise StoreError("uses: a number from 1 to %d" % TOKEN_USES_MOST)
        if not millis(at) < millis(ends) <= millis(at) + TOKEN_HOURS_MOST * 3600000:
            raise StoreError("ends: after its making, and at most %d hours after it" % TOKEN_HOURS_MOST)
        who, what = _entry(entry)
        if address is not None:
            _text(address, NAME, "address")
        if fetch is not None:
            _hex(fetch, "fetch")
        with self._write() as c:
            self._lock(c, tenant)
            if c.execute(select(TOKENS.c.digest).where(TOKENS.c.tenant == tenant, TOKENS.c.digest == digest)).first():
                raise StoreError("a token of that digest is held already; nothing was changed")
            c.execute(insert(TOKENS).values(tenant=tenant, digest=digest, made=at, maker=who, ends=ends, uses=uses,
                                            used=0, withdrawn=None, address=address, fetch=fetch, fetched=0))
            self._record_entry(c, tenant, who, what, at)

    @staticmethod
    def _good(at):
        return and_(TOKENS.c.withdrawn.is_(None), TOKENS.c.used < TOKENS.c.uses, TOKENS.c.ends > at)

    @_guarded
    def tokens(self, tenant, at=None, good=None, after=None, limit=BATCH):
        """The tenant's enrolment tokens, newest first, at most limit, after the token of the digest given: {digest,
        made, maker, ends, uses, used, withdrawn} - a digest, never a token. good (with at): only those good at at
        (True), or only those not (False); None: all (A-11: the page lists the good ones first)."""
        _tenant(tenant), _limit(limit)
        where = [TOKENS.c.tenant == tenant]
        if good is not None:
            _time(at, "at")
            where.append(self._good(at) if good else ~self._good(at))
        with self._read() as c:
            if after is not None:
                _hex(after, "after")
                made = c.execute(select(TOKENS.c.made).where(TOKENS.c.tenant == tenant,
                                                             TOKENS.c.digest == after)).scalar()
                if made is None:
                    return []
                where.append(or_(TOKENS.c.made < made, and_(TOKENS.c.made == made, TOKENS.c.digest > after)))
            rows = c.execute(select(TOKENS.c.digest, TOKENS.c.made, TOKENS.c.maker, TOKENS.c.ends, TOKENS.c.uses,
                                    TOKENS.c.used, TOKENS.c.withdrawn).where(*where)
                             .order_by(TOKENS.c.made.desc(), TOKENS.c.digest).limit(limit))
            return [dict(row._mapping) for row in rows]

    @_guarded
    def token_good(self, tenant, digest, at):
        """A-11: whether the tenant's token of that digest is good at at - by a read before any lock, one read for a
        tenant known or not. The enrolment's write judges it again."""
        _tenant(tenant), _hex(digest, "digest"), _time(at, "at")
        with self._read() as c:
            return c.execute(select(TOKENS.c.digest).where(TOKENS.c.tenant == tenant, TOKENS.c.digest == digest,
                                                           self._good(at))).first() is not None

    @_guarded
    def machine_token(self, tenant, fetch, at):
        """ADR-0007 A-6: the tenant's token for one machine whose script's address has that digest, good at at -
        {digest, address} - or None."""
        _tenant(tenant), _hex(fetch, "fetch"), _time(at, "at")
        with self._read() as c:
            row = c.execute(select(TOKENS.c.digest, TOKENS.c.address).where(
                TOKENS.c.tenant == tenant, TOKENS.c.fetch == fetch, TOKENS.c.address.is_not(None),
                self._good(at))).first()
        return dict(row._mapping) if row is not None else None

    @_guarded
    def windows_token(self, tenant, digest, at):
        """ADR-0010 F-2: the tenant's token for one Windows machine of that digest - an address and no fetch key -
        good at at: {digest, address}, or None."""
        _tenant(tenant), _hex(digest, "digest"), _time(at, "at")
        with self._read() as c:
            row = c.execute(select(TOKENS.c.digest, TOKENS.c.address).where(
                TOKENS.c.tenant == tenant, TOKENS.c.digest == digest, TOKENS.c.address.is_not(None),
                TOKENS.c.fetch.is_(None), self._good(at))).first()
        return dict(row._mapping) if row is not None else None

    @_written
    def token_fetched(self, tenant, digest, at, entry):
        """ADR-0007 A-7: one fetch more of the tenant's good token of that digest, at most FETCHES_MOST for each
        enrolment it is good for (ADR-0030 A-1), with entry in the record; Refused where it is not good or its
        fetches are spent. Returns the count of its fetches."""
        _tenant(tenant), _hex(digest, "digest"), _time(at, "at")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            done = c.execute(update(TOKENS).where(TOKENS.c.tenant == tenant, TOKENS.c.digest == digest,
                                                  TOKENS.c.fetched < FETCHES_MOST * TOKENS.c.uses, self._good(at))
                             .values(fetched=TOKENS.c.fetched + 1))
            if done.rowcount != 1:
                raise Refused("no good token of that digest with a fetch left in this tenant; nothing was changed")
            count, uses = c.execute(select(TOKENS.c.fetched, TOKENS.c.uses).where(
                TOKENS.c.tenant == tenant, TOKENS.c.digest == digest)).one()
            self._record_entry(c, tenant, who, "%s (%d of %d)" % (what, count, FETCHES_MOST * uses), at)
        return count

    @_written
    def token_withdraw(self, tenant, digest, at, entry):
        """Withdraw the tenant's token of that digest, with entry in the record; Unknown where none is held that is
        not withdrawn."""
        _tenant(tenant), _hex(digest, "digest"), _time(at, "at")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            done = c.execute(update(TOKENS).where(TOKENS.c.tenant == tenant, TOKENS.c.digest == digest,
                                                  TOKENS.c.withdrawn.is_(None)).values(withdrawn=at))
            if done.rowcount != 1:
                raise Unknown("no token of that digest, not withdrawn, in this tenant")
            self._record_entry(c, tenant, who, what, at)

    @_written
    def enrol(self, tenant, token, name, system, engine, id, digest, at, entry, identity=None, origin=None,
              identity_digest=None, left=()):
        """ADR-0004 decision 2, all of it or nothing: the tenant's token of that digest is good at at (held, not
        withdrawn, not ended, a use left) - else Refused, one answer whatever failed; no endpoint of the name is
        enrolled (a credential not withdrawn) - else Enrolled; then a use is taken, the endpoint is held (made, or
        the one of that name) and heard, its credential kept (id, and the digest of its random part) and entry
        added to the record. Returns {endpoint, id}."""
        _tenant(tenant), _hex(token, "token"), _text(name, NAME, "name"), _text(system, WORD, "system")
        _text(engine, WORD, "engine"), _hex(id, "id"), _hex(digest, "digest"), _time(at, "at")
        who, what = _entry(entry)
        identity, origin, left = _identity(identity), _origin(origin), _left(left)
        if identity_digest is not None:
            _hex(identity_digest, "identity_digest")
        key = name_key(name)
        refused = Refused("no enrolment token of this tenant is good with that value; nothing was changed")
        with self._write() as c:
            try:
                self._lock(c, tenant)
            except Unknown:
                raise refused from None
            row = c.execute(select(TOKENS).where(TOKENS.c.tenant == tenant, TOKENS.c.digest == token)).first()
            if row is None or row.withdrawn is not None or millis(row.ends) <= millis(at) or row.used >= row.uses:
                raise refused
            if c.execute(select(CREDENTIALS.c.id).where(CREDENTIALS.c.tenant == tenant, CREDENTIALS.c.endpoint_key
                                                        == key, CREDENTIALS.c.withdrawn.is_(None))).first():
                raise Enrolled("an endpoint of that name is enrolled in this tenant; nothing was changed")
            c.execute(update(TOKENS).where(TOKENS.c.tenant == tenant, TOKENS.c.digest == token)
                      .values(used=TOKENS.c.used + 1))
            self._hear(c, tenant, name, at, engine=engine, identity=identity, origin=origin, judge=False,
                       identity_digest=identity_digest, left=left)
            if c.execute(select(CREDENTIALS.c.id).where(CREDENTIALS.c.tenant == tenant,
                                                        CREDENTIALS.c.id == id)).first() is not None:
                raise Conflict("a credential of that id is held already; ask again with another")
            c.execute(insert(CREDENTIALS).values(tenant=tenant, endpoint_key=key, endpoint=name, id=id, digest=digest,
                                                 system=system, made=at, token=token, withdrawn=None))
            self._record_entry(c, tenant, who, what, at)
        return {"endpoint": name, "id": id}

    @_guarded
    def credential(self, tenant, id):
        """The tenant's credential of that id - {endpoint, digest, withdrawn} - or None: what an API request is
        bound by (decision 1)."""
        _tenant(tenant), _hex(id, "id")
        with self._read() as c:
            row = c.execute(select(CREDENTIALS.c.endpoint, CREDENTIALS.c.digest, CREDENTIALS.c.withdrawn)
                            .where(CREDENTIALS.c.tenant == tenant, CREDENTIALS.c.id == id)).first()
        return dict(row._mapping) if row is not None else None

    @_guarded
    def credential_of(self, tenant, endpoint):
        """The tenant's endpoint's enrolment - {system, made, withdrawn}, no digest: its good credential, else its
        latest - or None: never enrolled."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint")
        with self._read() as c:
            row = c.execute(select(CREDENTIALS.c.system, CREDENTIALS.c.made, CREDENTIALS.c.withdrawn).where(
                CREDENTIALS.c.tenant == tenant, CREDENTIALS.c.endpoint_key == name_key(endpoint)).order_by(
                case((CREDENTIALS.c.withdrawn.is_(None), 0), else_=1), CREDENTIALS.c.made.desc(),
                CREDENTIALS.c.id).limit(1)).first()
        return dict(row._mapping) if row is not None else None

    @_guarded
    def enrolled_since(self, tenant, since):
        """ADR-0029 J-1: the tenant's endpoints enrolled at the time given or after it, of all it holds, each by
        its latest enrolment, the latest first, at most ENROLLED_MOST - {rows: [{name, heard, quiet, made,
        withdrawn}], more: whether there are others}; withdrawn None where its credential is good."""
        _tenant(tenant), _time(since, "since")
        good = case((CREDENTIALS.c.withdrawn.is_(None), 1), else_=0)
        key, made = CREDENTIALS.c.endpoint_key, func.max(CREDENTIALS.c.made)
        latest = select(key, made.label("made"), func.max(good).label("good"),
                        func.max(CREDENTIALS.c.withdrawn).label("withdrawn")).where(
            CREDENTIALS.c.tenant == tenant, CREDENTIALS.c.made >= since).group_by(key).order_by(
            made.desc(), key).limit(ENROLLED_MOST + 1).subquery()
        with self._read() as c:
            rows = c.execute(select(ENDPOINTS.c.name, ENDPOINTS.c.heard, ENDPOINTS.c.quiet, latest.c.made,
                                    latest.c.good, latest.c.withdrawn).select_from(latest.join(ENDPOINTS, and_(
                                        ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.key == latest.c.endpoint_key))
                                    ).order_by(latest.c.made.desc(), ENDPOINTS.c.name)).all()
        return {"rows": [{"name": r.name, "heard": r.heard, "quiet": r.quiet, "made": r.made,
                          "withdrawn": None if r.good else r.withdrawn} for r in rows[:ENROLLED_MOST]],
                "more": len(rows) > ENROLLED_MOST}

    @_written
    def credential_withdraw(self, tenant, endpoint, at, entry):
        """Withdraw the tenant's endpoint's credential, with entry in the record (decision 2); Unknown where it
        holds none that is not withdrawn."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint"), _time(at, "at")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            done = c.execute(update(CREDENTIALS).where(CREDENTIALS.c.tenant == tenant,
                                                       CREDENTIALS.c.endpoint_key == name_key(endpoint),
                                                       CREDENTIALS.c.withdrawn.is_(None)).values(withdrawn=at))
            if done.rowcount != 1:
                raise Unknown("no credential of that endpoint, not withdrawn, in this tenant")
            self._record_entry(c, tenant, who, what, at)

    @staticmethod
    def _endpoint_row(row):
        out = dict(row._mapping)
        out["blind"] = json.loads(out["blind"])
        return out

    @_guarded
    def endpoint(self, tenant, name):
        """The tenant's endpoint of exactly that name, or None."""
        _tenant(tenant), _text(name, NAME, "name")
        with self._read() as c:
            row = c.execute(select(ENDPOINTS).where(ENDPOINTS.c.tenant == tenant,
                                                    ENDPOINTS.c.key == name_key(name))).first()
        return self._endpoint_row(row) if row is not None else None

    @_guarded
    def endpoints(self, tenant, after=None, limit=BATCH, search=None, at=None, before=None, only=None,
                  group=None, count=False):
        """The tenant's endpoints by name, after the name given, at most limit; where search is given, those whose
        enrolled name, host name, addresses, hardware addresses, system or the address the console heard them from
        hold it, whatever its case (ADR-0007 decision 2).

        ADR-0029 L-3: where at is given - now, by the server's clock - those that need someone come first: the
        silent at that time, as alarms() counts them; then those that hold a break of a chain; then the rest,
        each by name; and each row says which it is (first: a word of ENDPOINTS_FIRST). after and before are
        then each a place in that order, (that word, a name): the rows past it, or the last ones ahead of it,
        in the same order. only: a word of ENDPOINTS_ONLY - the silent; those that hold a break; or those that
        said they hold another policy than the one in force in their group, and not that they refused it (as
        policy_states reads both) - nor, AR-3, that the rules in force are not their policy's: those are
        not_policy's, whatever word they hold and whether or not their group is kept, as not_the_policys reads
        what they said. group: the endpoints of one group, by its id, `all`'s among them, as group_endpoints
        reads it. L-4, count: how many they are, and no row."""
        _tenant(tenant), _limit(limit)
        if only is not None and only not in ENDPOINTS_ONLY:
            raise StoreError("only: one of %s" % ", ".join(ENDPOINTS_ONLY))
        if group is not None:
            _group(group)
        if at is None and (before is not None or only is not None):
            raise StoreError("at: the time a place in the order, or a filter, is judged at")
        source, where = ENDPOINTS, [ENDPOINTS.c.tenant == tenant]
        order, first = (ENDPOINTS.c.name, ENDPOINTS.c.key), []
        if at is None:
            where = _by_name(ENDPOINTS, where, after)
        else:
            silent = ENDPOINTS.c.quiet < millis(at)
            stands = case((silent, 0), (ENDPOINTS.c.breaks > 0, 1), else_=2)
            order, first = (stands,) + order, [stands.label("first")]
            if after is not None:
                where.append(_past_place(stands, after))
            if before is not None:
                where.append(_past_place(stands, before, back=True))
            if only == "silent":
                where.append(silent)
            elif only == "broken":
                where.append(ENDPOINTS.c.breaks > 0)
        if search is not None:
            text = _text(search, NAME, "search").lower()
            where.append(or_(func.lower(ENDPOINTS.c.name).contains(text, autoescape=True),
                             ENDPOINTS.c.said.contains(text, autoescape=True)))
        if group is not None or only == "behind":
            source = source.outerjoin(MEMBERS, and_(MEMBERS.c.tenant == ENDPOINTS.c.tenant,
                                                    MEMBERS.c.endpoint_key == ENDPOINTS.c.key))
        if group is not None:
            where.append(or_(MEMBERS.c.group_id.is_(None), MEMBERS.c.group_id == ALL) if group == ALL else
                         MEMBERS.c.group_id == group)
        if only in ("behind", "not_policy"):
            source = source.join(POLICY_SAID, and_(POLICY_SAID.c.tenant == ENDPOINTS.c.tenant,
                                                   POLICY_SAID.c.endpoint_key == ENDPOINTS.c.key))
            # AR-3: not_the_policys, asked of the database: as many first characters as an opening has, equal to it
            # letter for letter (LIKE passes over a letter's case on SQLite); 0, never NULL, where nothing is said
            opens = or_(*[func.substr(POLICY_SAID.c.refused, 1, len(said)) == said
                          for said in (NOT_POLICY_SAID, NOT_POLICY_BEFORE)])
            says = case((and_(POLICY_SAID.c.refused_word.is_not(None), opens), 1), else_=0)
            where += [POLICY_SAID.c.takes != 0, says == (1 if only == "not_policy" else 0)]
        with self._read() as c:
            if only == "behind":   # each group's word in force, from the rows policy_states reads
                words = [(func.coalesce(MEMBERS.c.group_id, ALL) == g["id"], g["word"])
                         for g in self._group_rows(c, tenant)]
                if not words:
                    return 0 if count else []
                in_force = case(*words)
                where += [POLICY_SAID.c.word != in_force,
                          or_(POLICY_SAID.c.refused_word.is_(None), POLICY_SAID.c.refused_word != in_force)]
            if count:
                return c.execute(select(func.count()).select_from(source).where(*where)).scalar_one()
            back = before is not None and after is None   # the last ones ahead of it: read from it backwards
            rows = [self._endpoint_row(row) for row in c.execute(
                select(ENDPOINTS, *first).select_from(source).where(*where).order_by(
                    *[column.desc() if back else column for column in order]).limit(limit))]
        for row in rows if first else ():
            row["first"] = ENDPOINTS_FIRST[row["first"]]
        return rows[::-1] if back else rows

    @_guarded
    def alarms(self, tenant, at):
        """ADR-0003 B-4, by counts of their own whatever page is shown: the tenant's endpoints, those silent at
        the time given, and those that hold a break of a chain - {endpoints, silent, broken}."""
        _tenant(tenant)
        moment = millis(at)
        count = select(func.count()).select_from(ENDPOINTS).where(ENDPOINTS.c.tenant == tenant)
        with self._read() as c:
            return {"endpoints": c.execute(count).scalar_one(),
                    "silent": c.execute(count.where(ENDPOINTS.c.quiet < moment)).scalar_one(),
                    "broken": c.execute(count.where(ENDPOINTS.c.breaks > 0)).scalar_one()}

    # events

    @_written
    def take(self, tenant, endpoint, line, received):
        """Take one line the tenant's endpoint sent, received at the server's time given. A line that endpoint
        sent before, byte for byte, is answered as held and taken once. Any other line is kept whole, as its
        bytes: where it does not continue its run's chain as the store holds it, it is marked a break (T-4), with
        its reason and the run's last line held beside it (after), and the endpoint's count of breaks grows.
        Returns {answer: "taken" or "held", seq, broken, after}; Conflict where the database did not take it now."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint"), _time(received, "received")
        raw = _raw(line)
        with self._write() as c:
            self._lock(c, tenant)
            got = self._take(c, tenant, endpoint, raw, received)
        got.pop("digest"), got.pop("whole")
        return got

    @_written
    def take_run(self, tenant, endpoint, run, start, line, received, gap=None, credential=None, counted=None):
        """ADR-0004 decision 3: the line numbered start (from 0) of the agent's run of that id - given whole (line), as
        its digest alone (counted: {sha256, prev, host, run, n}: ADR-0009 decision 2), or, where line is None and gap
        is said, a line the agent could not carry, said as a finding of its own and passed (counted: {sha256}) - in
        one write with the count the server holds of the run and its chain value. Where start is not that count
        nothing is taken: {answer: "moved", count}. ADR-0009: a line that carries an alarm (wire.digest_entry() says
        so) or breaks its run's chain is kept, as take() keeps it: {answer: "taken" or "held", seq, broken, after}; any
        other is counted and not stored: {answer: "counted"}; a gap {answer: "gap"} - each with the count it now holds.
        credential: the id the request was bound by; withdrawn now, nothing is taken - Withdrawn (A-3). A new run
        past RUNS_A_DAY of the endpoint in a day is not begun: {answer: "bounded", count} (A-5)."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint"), _time(received, "received"), _seq(start, "start")
        if not isinstance(run, str) or not RUN_ID.match(run):
            raise StoreError("run: an id of 1 to 64 letters, digits, - and _")
        if start is None or not 0 <= start < BIGGEST:
            raise StoreError("start: a count of lines")
        raw = _raw(line) if line is not None else None
        if raw is None and gap is not None:
            _text(gap, REASON, "gap")
            counted = _counted(counted, True) if counted is not None else None
        elif raw is None:
            counted = _counted(counted, False)
        mine = and_(RUNS.c.tenant == tenant, RUNS.c.endpoint_key == name_key(endpoint), RUNS.c.run == run)
        values = and_(RUN_VALUES.c.tenant == tenant, RUN_VALUES.c.endpoint_key == name_key(endpoint),
                      RUN_VALUES.c.run == run)
        with self._write() as c:
            self._lock(c, tenant)
            if credential is not None and c.execute(select(CREDENTIALS.c.id).where(
                    CREDENTIALS.c.tenant == tenant, CREDENTIALS.c.id == credential,
                    CREDENTIALS.c.withdrawn.is_(None))).first() is None:
                raise Withdrawn("the credential is withdrawn: nothing was taken")
            got_ = c.execute(select(RUNS.c.count, RUN_LAST.c.moment).select_from(RUNS.outerjoin(RUN_LAST, and_(
                RUN_LAST.c.tenant == RUNS.c.tenant, RUN_LAST.c.endpoint_key == RUNS.c.endpoint_key,
                RUN_LAST.c.run == RUNS.c.run))).where(mine)).first()   # A-11: the last mark read with the count
            held, last_mark = (got_.count, got_.moment) if got_ is not None else (None, None)
            count = held or 0
            if start != count:
                return {"answer": "moved", "count": count}
            if held is None and c.execute(select(func.count()).select_from(RUNS).where(
                    RUNS.c.tenant == tenant, RUNS.c.endpoint_key == name_key(endpoint),
                    RUNS.c.made > millis(received) - DAY)).scalar_one() >= RUNS_A_DAY:
                self._endpoint_finding(c, tenant, BOUNDED, endpoint, received, "a new run was not begun: the "
                                       "endpoint began %d in a day" % RUNS_A_DAY)
                return {"answer": "bounded", "count": count}
            if held is None:   # a run begins with its count: no value nor chain of a run of that id stays before it
                # ADR-0009 C-2: reached where the server holds less than the agent - its RUNS rows lost while its heads
                # stay (a database restored in part, or changed by hand; a copy carries both, C-1): held by
                # tests/test_ingest.py's test of the cursor that follows the server's count, whose run sent again is
                # one break ("again") and no line counted twice
                c.execute(delete(RUN_VALUES).where(values))
                for table in (RUN_MARKS, RUN_LAST):   # ADR-0021: its marks with them
                    c.execute(delete(table).where(table.c.tenant == tenant, table.c.endpoint_key == name_key(endpoint),
                                                  table.c.run == run))
                c.execute(update(CHAINS).where(CHAINS.c.tenant == tenant, CHAINS.c.endpoint_key == name_key(endpoint),
                                               CHAINS.c.run == run).values(run=BEGUN_AGAIN))
            if raw is None and gap is not None:
                self._hear(c, tenant, endpoint, received)
                self._endpoint_finding(c, tenant, GAP, endpoint, received, gap)
                got = {"answer": "gap", "digest": counted["sha256"] if counted else None, "whole": False}
            elif raw is not None:
                got = self._take(c, tenant, endpoint, raw, received, run=run, place=start)
            else:
                got = self._count(c, tenant, endpoint, run, counted, received, place=start)
            digest, whole = got.pop("digest"), 1 if got.pop("whole") else 0
            if held is None:
                fold = chain_value(CHAIN_FIRST, digest) if digest is not None else None
                c.execute(insert(RUNS).values(tenant=tenant, endpoint_key=name_key(endpoint), run=run, count=1,
                                              made=millis(received)))
                c.execute(insert(RUN_VALUES).values(tenant=tenant, endpoint_key=name_key(endpoint), run=run,
                                                    whole=whole, chain=fold))
            else:
                c.execute(update(RUNS).where(mine).values(count=count + 1))
                was = c.execute(select(RUN_VALUES.c.whole, RUN_VALUES.c.chain).where(values)).first()
                fold = None
                if was is not None:   # None: the run was begun before version 2 - its values are not kept
                    fold = chain_value(was.chain, digest) if was.chain is not None and digest is not None else None
                    c.execute(update(RUN_VALUES).where(values).values(whole=was.whole + whole, chain=fold))
            self._mark(c, tenant, name_key(endpoint), run, count + 1, fold, received, last_mark)
        got["count"] = count + 1
        return got

    @staticmethod
    def _mark(c, tenant, ekey, run, count, fold, received, last):
        """ADR-0021 decision 6: a mark of the run's fold where its count is a MARK_EVERY-th, or where the line is the
        first it counts in its clock hour (by the server's time) - (count, fold, time): a value, never a line. A-11:
        last, the run's last mark's moment, was read with its count: a mark costs no read more."""
        moment = millis(received)
        if count % MARK_EVERY and last is not None and last // HOUR == moment // HOUR:
            return
        c.execute(insert(RUN_MARKS).values(tenant=tenant, endpoint_key=ekey, run=run, count=count, fold=fold,
                                           at=received, moment=moment))
        where = and_(RUN_LAST.c.tenant == tenant, RUN_LAST.c.endpoint_key == ekey, RUN_LAST.c.run == run)
        if c.execute(update(RUN_LAST).where(where).values(moment=moment)).rowcount != 1:
            c.execute(insert(RUN_LAST).values(tenant=tenant, endpoint_key=ekey, run=run, moment=moment))

    @_guarded
    def runs(self, tenant, endpoint, limit=BATCH, skip=0):
        """ADR-0009 decisions 3 and 4: the tenant's endpoint's runs, newest first, at most limit - each {run, count,
        made (its millisecond), whole (the lines of it held whole), chain (its chain value)}; whole and chain None
        where the run was begun before version 2 (not kept), chain None where a gap of it came with no digest; the
        first skip passed (A-7: the page's paging)."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint"), _limit(limit)
        if isinstance(skip, bool) or not isinstance(skip, int) or not 0 <= skip <= BIGGEST:
            raise StoreError("skip: a count of runs")
        ekey = name_key(endpoint)
        joined = RUNS.outerjoin(RUN_VALUES, and_(RUN_VALUES.c.tenant == RUNS.c.tenant,
                                                 RUN_VALUES.c.endpoint_key == RUNS.c.endpoint_key,
                                                 RUN_VALUES.c.run == RUNS.c.run))
        query = (select(RUNS.c.run, RUNS.c.count, RUNS.c.made, RUN_VALUES.c.whole, RUN_VALUES.c.chain)
                 .select_from(joined).where(RUNS.c.tenant == tenant, RUNS.c.endpoint_key == ekey)
                 .order_by(RUNS.c.made.desc(), RUNS.c.run).offset(skip).limit(limit))
        with self._read() as c:
            return [dict(row._mapping) for row in c.execute(query)]

    @_guarded
    def run_count(self, tenant, endpoint, run):
        """The count of lines the server holds of the tenant's endpoint's run of that id (0: none)."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint")
        if not isinstance(run, str) or not RUN_ID.match(run):
            raise StoreError("run: an id of 1 to 64 letters, digits, - and _")
        with self._read() as c:
            return c.execute(select(RUNS.c.count).where(RUNS.c.tenant == tenant,
                                                        RUNS.c.endpoint_key == name_key(endpoint),
                                                        RUNS.c.run == run)).scalar() or 0

    def _take(self, c, tenant, endpoint, raw, received, run=None, place=None):
        """One line given whole. run None (take()): kept whole, its chain the lines held. run: the agent's run
        (take_run(), ADR-0009) - kept where it carries an alarm or breaks the chain, else counted alone."""
        digest = event.digest(raw)
        host, erun, n, prev, obj, why = _read_line(raw)
        kind_ = obj.get("kind") if obj is not None and why is None else None
        kind_ = kind_ if isinstance(kind_, str) and 0 < len(kind_) <= WORD else None
        # B-1 (ADR-0001 D-7): a line that says alarm: true is an alarm of its endpoint whatever its kind - a kind
        # not known among them, shown as a line of a kind not known (web.shown(); A-3)
        alarm = (1 if obj.get("alarm") is True else 0) if obj is not None and why is None else None
        ekey = name_key(endpoint)
        rkey = run_key(host, erun) if why is None else None
        if c.execute(select(ENDPOINTS.c.key).where(ENDPOINTS.c.tenant == tenant,
                                                   ENDPOINTS.c.key == ekey)).first() is None:
            raise Unknown("no endpoint of that name in this tenant")
        held = c.execute(select(EVENTS.c.seq, EVENTS.c.broken, EVENTS.c.after, EVENTS.c.line).where(
            EVENTS.c.tenant == tenant, EVENTS.c.endpoint_key == ekey, EVENTS.c.digest == digest)).first()
        if held is not None:
            if run is not None and rkey is not None:
                self._follow(c, tenant, endpoint, run, rkey, host, erun, prev, event.PREV in obj, received, digest)
            return {"answer": "held", "seq": held.seq, "broken": held.broken, "after": held.after, "digest": digest,
                    "whole": event.digest(bytes(held.line)) == digest}
        after = None
        if why is not None:
            broken, reason = NOT_AN_EVENT, why
        elif run is not None:
            after, broken, reason = self._linked(c, tenant, endpoint, run, rkey, host, erun, prev,
                                                 event.PREV in obj, received, raw, obj)
            self._move(c, tenant, ekey, run, rkey, digest)
            if broken is None and wire.digest_entry(raw) is not None:   # ADR-0009 decision 3: counted alone
                return {"answer": "counted", "digest": digest, "whole": False}
        else:
            last = c.execute(select(EVENTS.c.line, EVENTS.c.digest).where(
                EVENTS.c.tenant == tenant, EVENTS.c.endpoint_key == ekey, EVENTS.c.run_key == rkey)
                .order_by(EVENTS.c.seq.desc()).limit(1)).first()
            after = last.digest if last is not None else None
            broken, reason = _link(bytes(last.line) if last is not None else None, raw, obj)
            if last is None:
                self._elsewhere(c, tenant, endpoint, rkey, host, erun, received)
        seq = self._put(c, tenant, endpoint, rkey, host, erun, n, kind_, alarm, digest, prev, after, broken, reason,
                        raw, received)
        self._placed(c, tenant, endpoint, seq, run, place)
        return {"answer": "taken", "seq": seq, "broken": broken, "after": after, "digest": digest, "whole": True}

    @staticmethod
    def _placed(c, tenant, endpoint, seq, run, place):
        """ADR-0021 A-4: a line kept by an agent's run holds that run and its place in it, in the act that keeps it."""
        if run is not None and place is not None:
            c.execute(insert(EVENT_PLACES).values(tenant=tenant, seq=seq, endpoint_key=name_key(endpoint), run=run,
                                                  place=place))

    def _put(self, c, tenant, endpoint, rkey, host, erun, n, kind_, alarm, digest, prev, after, broken, reason, raw,
             received):
        ekey = name_key(endpoint)
        seq = (c.execute(select(func.max(EVENTS.c.seq)).where(EVENTS.c.tenant == tenant)).scalar() or 0) + 1
        c.execute(insert(EVENTS).values(tenant=tenant, seq=seq, endpoint_key=ekey, endpoint=endpoint,
                                        run_key=rkey, host=host, run=erun, n=n, kind=kind_, alarm=alarm,
                                        digest=digest, prev=prev, after=after, broken=broken, reason=reason,
                                        line=raw, received=received))
        c.execute(insert(EVENT_FIELDS).values(**_fields(tenant, seq, raw)))   # ADR-0016 decision 1: in the same act
        if broken is not None:
            c.execute(update(ENDPOINTS).where(ENDPOINTS.c.tenant == tenant, ENDPOINTS.c.key == ekey)
                      .values(breaks=ENDPOINTS.c.breaks + 1))
        return seq

    def _count(self, c, tenant, endpoint, run, counted, received, place=None):
        """ADR-0009 decision 2: a line that came as its digest alone, checked against the run's chain as a whole
        line is; a break is kept as a row of its digest (its bytes are on the endpoint), else nothing of it."""
        ekey, digest = name_key(endpoint), counted["sha256"]
        host, erun, prev, n = counted["host"], counted["run"], counted["prev"], counted.get("n")
        rkey = run_key(host, erun)
        if c.execute(select(ENDPOINTS.c.key).where(ENDPOINTS.c.tenant == tenant,
                                                   ENDPOINTS.c.key == ekey)).first() is None:
            raise Unknown("no endpoint of that name in this tenant")
        held = c.execute(select(EVENTS.c.seq, EVENTS.c.broken, EVENTS.c.after, EVENTS.c.line).where(
            EVENTS.c.tenant == tenant, EVENTS.c.endpoint_key == ekey, EVENTS.c.digest == digest)).first()
        if held is not None:
            self._follow(c, tenant, endpoint, run, rkey, host, erun, prev, True, received, digest)
            return {"answer": "held", "seq": held.seq, "broken": held.broken, "after": held.after, "digest": digest,
                    "whole": event.digest(bytes(held.line)) == digest}
        after, broken, reason = self._linked(c, tenant, endpoint, run, rkey, host, erun, prev, True, received)
        self._move(c, tenant, ekey, run, rkey, digest)
        if broken is None:
            return {"answer": "counted", "digest": digest, "whole": False}
        seq = self._put(c, tenant, endpoint, rkey, host, erun, n, None, None, digest, prev, after, broken,
                        _reason("%s; %s" % (reason, DIGEST_ONLY)), b"", received)
        self._placed(c, tenant, endpoint, seq, run, place)
        return {"answer": "taken", "seq": seq, "broken": broken, "after": after, "digest": digest, "whole": False}

    @staticmethod
    def _move(c, tenant, ekey, run, rkey, digest):
        """A-1: the head of the engine's run moves to the line of that digest, counted by the agent's run."""
        where = and_(CHAINS.c.tenant == tenant, CHAINS.c.endpoint_key == ekey, CHAINS.c.run_key == rkey)
        if c.execute(update(CHAINS).where(where).values(last=digest, run=run)).rowcount != 1:
            c.execute(insert(CHAINS).values(tenant=tenant, endpoint_key=ekey, run=run, run_key=rkey, last=digest))

    def _follow(self, c, tenant, endpoint, run, rkey, host, erun, prev, has_prev, received, digest):
        """A-5: a line held and come again moves its run's head only where it follows that head."""
        if self._linked(c, tenant, endpoint, run, rkey, host, erun, prev, has_prev, received)[1] is None:
            self._move(c, tenant, name_key(endpoint), run, rkey, digest)

    def _elsewhere(self, c, tenant, endpoint, rkey, host, erun, received):
        """A-7: the sign ADR-0002 A-7 left to the ingest - a run of the engine first held here and held or counted
        under another endpoint of the tenant."""
        ekey = name_key(endpoint)
        if c.execute(select(EVENTS.c.seq).where(EVENTS.c.tenant == tenant, EVENTS.c.run_key == rkey,
                                                EVENTS.c.endpoint_key != ekey).limit(1)).first() is None and (
                c.execute(select(CHAINS.c.run).where(CHAINS.c.tenant == tenant, CHAINS.c.run_key == rkey,
                                                     CHAINS.c.endpoint_key != ekey).limit(1)).first() is None):
            return
        self._endpoint_finding(c, tenant, ELSEWHERE, endpoint, received, _reason(
            "the run %s of the host %s arrives under this endpoint, and was held under another of the "
            "organisation" % (erun, host)))

    def _linked(self, c, tenant, endpoint, run, rkey, host, erun, prev, has_prev, received, raw=None, obj=None):
        """ADR-0009 decision 2 and A-1: (after, the break's word or None, its reason) of a line of the engine's run
        rkey that the agent's run counts. The engine's run has one head for the endpoint (CHAINS): the last line of
        it counted, whichever run of the agent counted it; the last row held of it serves only where no head is kept
        (lines held before version 2). Where the head is that run's own, the line follows it or breaks ("names").
        Else the line is the first of it in this run of the agent: it continues where it names the head; begins
        where it names the start and nothing of it was ever counted or held; and is otherwise a break - "again"
        (it names the start of a run counted already: sent again) or "heads" (another place: two heads). The head
        then moves to the line, so that one fork is one break."""
        ekey = name_key(endpoint)
        row = c.execute(select(CHAINS.c.last, CHAINS.c.run).where(
            CHAINS.c.tenant == tenant, CHAINS.c.endpoint_key == ekey, CHAINS.c.run_key == rkey)).first()
        if row is not None:
            head, own = row.last, row.run == run
        else:
            head, own = c.execute(select(EVENTS.c.digest).where(
                EVENTS.c.tenant == tenant, EVENTS.c.endpoint_key == ekey, EVENTS.c.run_key == rkey)
                .order_by(EVENTS.c.seq.desc()).limit(1)).scalar(), False
            if head is None:
                self._elsewhere(c, tenant, endpoint, rkey, host, erun, received)
        if not has_prev:
            state = (event.chains([raw]) or [{}])[0].get("state") if raw is not None else None
            return head, "none", state if state in (event.UNCHAINED, event.TAKEN) else "no prev"
        if not (isinstance(prev, str) and (prev == event.FIRST or SHA256.match(prev))):
            return head, "prev", "prev"
        if head is None:
            if prev == event.FIRST:
                return None, None, None
            return None, "names", "the run's first line counted names a line before it"
        if prev == head:
            return head, None, None
        if own:
            return head, "names", "names a line again" if prev == event.FIRST else "names"
        if prev == event.FIRST:
            return head, "again", "it names its run's start, and the run was counted already: the run was sent again"
        return head, "heads", "it names a line that is not the last counted of its run: its chain has two heads"

    @staticmethod
    def _event_row(row):
        out = dict(row._mapping)
        out["line"] = bytes(out["line"])
        return out

    @_guarded
    def events(self, tenant, endpoint=None, after=0, limit=BATCH, newest=False, before=None, alarmed=False,
               only=None, count=False):
        """The tenant's events in the order of receipt, at most limit: after the seq given and before the seq
        given (None: no bound); newest first where newest; of one endpoint where it is named; only those whose
        line says alarm: true where alarmed (ADR-0003 B-5).

        ADR-0029 O-5: only - a word of ALARMS_ONLY, a filter among those that say alarm: true, whether or not
        alarmed is given: alarms - all of them, a hole in capture among them, as alarms_count() counts them;
        high, medium, low - those whose level, as read when the line was kept (EVENT_FIELDS), is that one;
        holes - those of the kind hole. count: how many they are, of all whatever limit says, and no row."""
        _tenant(tenant), _limit(limit), _seq(after, "after"), _seq(before, "before")
        if after is None:
            raise StoreError("after: a seq")
        if only is not None and only not in ALARMS_ONLY:
            raise StoreError("only: one of %s" % ", ".join(ALARMS_ONLY))
        where = [EVENTS.c.tenant == tenant]
        if endpoint is not None:
            where.append(EVENTS.c.endpoint_key == name_key(_text(endpoint, NAME, "endpoint")))
        if alarmed or only is not None:
            where.append(EVENTS.c.alarm == 1)
        if only == "holes":
            where.append(EVENTS.c.kind == "hole")
        elif only in LEVELS:
            where.append(exists().where(EVENT_FIELDS.c.tenant == EVENTS.c.tenant,
                                        EVENT_FIELDS.c.seq == EVENTS.c.seq, EVENT_FIELDS.c.level == only))
        read = _paged(EVENTS, where, after, before, newest, limit)
        with self._read() as c:
            if count:   # where holds the bounds of _paged too
                return c.execute(select(func.count()).select_from(EVENTS).where(*where)).scalar_one()
            return [self._event_row(row) for row in c.execute(read)]

    # ADR-0016: investigation - an endpoint's timeline and the search; each read takes the tenant first, from the
    # caller's seat alone, and none joins, counts or unions across tenants (decision 4)

    @staticmethod
    def _lines_read():
        """The kept lines with the five things read from each (ADR-0016 decision 1); read_seq None: none was written
        for the line (said, never shown as not read)."""
        joined = EVENTS.outerjoin(EVENT_FIELDS, and_(EVENT_FIELDS.c.tenant == EVENTS.c.tenant,
                                                     EVENT_FIELDS.c.seq == EVENTS.c.seq))
        return select(EVENTS.c.seq, EVENTS.c.endpoint, EVENTS.c.received, EVENTS.c.run_key, EVENTS.c.n, EVENTS.c.kind,
                      EVENTS.c.alarm, EVENTS.c.digest, EVENTS.c.broken, EVENTS.c.reason, EVENTS.c.line,
                      EVENT_FIELDS.c.seq.label("read_seq"), EVENT_FIELDS.c.rule_id, EVENT_FIELDS.c.level,
                      EVENT_FIELDS.c.techniques, EVENT_FIELDS.c.engine_time, EVENT_FIELDS.c.program).select_from(joined)

    @staticmethod
    def _line_row(row):
        out = dict(row._mapping)
        out["line"] = bytes(out["line"])
        out["read"] = out.pop("read_seq") is not None
        return out

    @staticmethod
    def _span(since, until, days):
        """A-2: (low, high, since, until) of a span given in the one written form of ASCII digits - its ends in
        milliseconds and as the store's own texts made again from them, the texts a read compares."""
        _typed_time(since, "since"), _typed_time(until, "until")
        low, high = millis(since), millis(until)
        if not low < high <= low + days * DAY:
            raise StoreError("the span: its end after its start, and at most %d days after it" % days)
        return low, high, _instant_text(low), _instant_text(high)

    @_guarded
    def timeline(self, tenant, endpoint, since, until, limit=TIMELINE_MOST, before=None):
        """ADR-0016 decision 2: what the server holds of the tenant's endpoint of that name in the span from since
        (taken) to until (not taken) by the server's clock, at most TIMELINE_DAYS days - from bounded reads, each
        newest first and of at most limit rows (TIMELINE_MOST at most): {lines: the kept lines, each with the five
        things read from it; findings: the server's own findings of the endpoint; absences: the server's own of no
        endpoint that say it judged no silence (a blind time of every endpoint); runs: each run of sending begun in
        the span - its count and how many of it are held whole (whole None: not kept); silent_before: the endpoint's
        last silence before the span where no hearing again followed it before the span (it was silent as the span
        began), else None; bounded: {source: True where it reached its bound}}. None where the tenant holds no
        endpoint of that name. ADR-0020 decision 11: before - where a next page reads from, by each source's own key
        ({lines, findings, absences: a seq; runs: [made, run]}; a source not named reads from its newest)."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= TIMELINE_MOST:
            raise StoreError("limit: a number of rows from 1 to %d" % TIMELINE_MOST)
        low, high, since, until = self._span(since, until, TIMELINE_DAYS)
        before = before or {}
        if not isinstance(before, dict) or set(before) - {"lines", "findings", "absences", "runs"} or any(
                isinstance(before[k], bool) or not isinstance(before[k], int) for k in ("lines", "findings", "absences")
                if k in before) or ("runs" in before and not (
                    isinstance(before["runs"], list) and len(before["runs"]) == 2
                    and isinstance(before["runs"][0], int) and not isinstance(before["runs"][0], bool)
                    and isinstance(before["runs"][1], str) and len(before["runs"][1]) <= WORD)):
            raise StoreError("before: each source's key")
        cut = {k: ([t.c.seq < before[k]] if k in before else []) for k, t in (
            ("lines", EVENTS), ("findings", FINDINGS), ("absences", FINDINGS))}
        runs_cut = [or_(RUNS.c.made < before["runs"][0], and_(RUNS.c.made == before["runs"][0],
                                                              RUNS.c.run > before["runs"][1]))] if "runs" in before else []
        ekey = name_key(endpoint)
        mine = and_(FINDINGS.c.tenant == tenant, FINDINGS.c.moment >= low, FINDINGS.c.moment < high)
        with self._read() as c:
            if c.execute(select(ENDPOINTS.c.key).where(ENDPOINTS.c.tenant == tenant,
                                                       ENDPOINTS.c.key == ekey)).first() is None:
                return None
            got = {"lines": [self._line_row(r) for r in c.execute(self._lines_read().where(
                EVENTS.c.tenant == tenant, EVENTS.c.endpoint_key == ekey, EVENTS.c.received >= since,
                EVENTS.c.received < until, *cut["lines"]).order_by(EVENTS.c.seq.desc()).limit(limit + 1))],
                "findings": [dict(r._mapping) for r in c.execute(select(FINDINGS).where(
                    mine, FINDINGS.c.endpoint_key == ekey, *cut["findings"]).order_by(FINDINGS.c.seq.desc())
                    .limit(limit + 1))],
                # A-1: an absence whose blind time touches the span, whenever its finding was written - its own
                # bound; heard is the server's own text of its last pass. ADR-0017 A-8 (G-3): its blind time reaches
                # from its heard to its at and the HOLD after it, in which the timer judges no silence
                "absences": [dict(r._mapping) for r in c.execute(select(FINDINGS).where(
                    FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key.is_(None), FINDINGS.c.kind == ABSENT,
                    FINDINGS.c.moment >= low - HOLD * 1000, FINDINGS.c.heard < until, *cut["absences"])
                    .order_by(FINDINGS.c.seq.desc()).limit(limit + 1))],
                "runs": [dict(r._mapping) for r in c.execute(
                    select(RUNS.c.run, RUNS.c.count, RUNS.c.made, RUN_VALUES.c.whole, RUN_VALUES.c.chain)
                    .select_from(RUNS.outerjoin(RUN_VALUES, and_(RUN_VALUES.c.tenant == RUNS.c.tenant,
                                                                 RUN_VALUES.c.endpoint_key == RUNS.c.endpoint_key,
                                                                 RUN_VALUES.c.run == RUNS.c.run)))
                    .where(RUNS.c.tenant == tenant, RUNS.c.endpoint_key == ekey, RUNS.c.made >= low,
                           RUNS.c.made < high, *runs_cut).order_by(RUNS.c.made.desc(), RUNS.c.run).limit(limit + 1))]}
            last = c.execute(select(FINDINGS).where(
                FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key == ekey, FINDINGS.c.moment < low,
                FINDINGS.c.kind.in_((SILENT, HEARD_AGAIN))).order_by(FINDINGS.c.moment.desc(), FINDINGS.c.seq.desc())
                .limit(1)).first()   # A-10: by the index it has, from the span's start down
        got["bounded"] = {source: len(got[source]) > limit for source in ("lines", "findings", "absences", "runs")}
        for source in got["bounded"]:
            got[source] = got[source][:limit]
        got["silent_before"] = dict(last._mapping) if last is not None and last.kind == SILENT else None
        return got

    @_guarded
    def search_fleet(self, tenant, since, until, endpoint=None, kind=None, rule=None, technique=None, level=None,
               broken=None, program=None, words=None, unread=None, before=None, limit=SEARCH_PAGE, alarmed=False,
               places=True):
        """ADR-0016 decision 3: the tenant's kept lines - or, where kind is one of the server's own (FINDING_KINDS),
        its own findings - received in the span from since (taken) to until (not taken), at most SEARCH_DAYS days,
        newest first, after the seq before (not taken; None: from the newest), each field exact where it is given:
        endpoint (its name), kind (of LINE_KINDS or FINDING_KINDS), rule (of RULE_FORM), technique (of TECHNIQUE; a
        parent finds its sub-techniques), level (of LEVELS), broken (True: a break; False: none), program, unread (one
        of FIELDS: that thing was not read from the line), words (at most SEARCH_WORDS bytes: the summary holds them,
        whatever their case - a server's finding's detail). Every value is a bound parameter, or compared here; no
        expression, operator or column comes from the caller. The database is asked for at most limit + 1 rows, and
        with words for at most SEARCH_ASKED, each read until limit + 1 hold them. Returns {source: "lines" or
        "findings", rows: at most limit, more: True where more hold them past the page, read: the rows the database
        gave that were looked at, bounded: True where SEARCH_ASKED were read before the page was full, reached: the
        server's time of the last row read where bounded, next: the seq a next page reads before, or None}. A value
        that does not fit its field is refused in words that do not say it back. ADR-0020 decisions 6 and 9: alarmed -
        only the kept lines that carry an alarm; places False - the words are never looked for in the summary of a
        line of a protected place's rule (PLACE_RULES), which holds its label (T-15)."""
        _tenant(tenant)
        low, high, since, until = self._span(since, until, SEARCH_DAYS)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= SEARCH_PAGE:
            raise StoreError("limit: a number of rows from 1 to %d" % SEARCH_PAGE)
        _seq(before, "before")
        if endpoint is not None and not _printable(endpoint, NAME):
            raise StoreError("endpoint: an endpoint's name, exactly")
        if kind is not None and kind not in LINE_KINDS + FINDING_KINDS:
            raise StoreError("kind: one of the fixed lists")
        if rule is not None and not (isinstance(rule, str) and len(rule) <= RULE_MOST and RULE_FORM.match(rule)):
            raise StoreError("rule: a rule's id, of the rule's form")
        if technique is not None and not (isinstance(technique, str) and TECHNIQUE.match(technique)):
            raise StoreError("technique: an ATT&CK technique's id, T and four digits, a sub-technique's three after "
                             "a dot")
        if level is not None and level not in LEVELS:
            raise StoreError("level: one of %s" % ", ".join(LEVELS))
        if broken is not None and not isinstance(broken, bool):
            raise StoreError("broken: yes or no")
        if program is not None and not _printable(program, NAME):
            raise StoreError("program: a program's name, exactly")
        if words is not None and not _printable(words, SEARCH_WORDS):
            raise StoreError("words: a text of 1 to %d bytes" % SEARCH_WORDS)
        if unread is not None and unread not in FIELDS:
            raise StoreError("not read: one of %s" % ", ".join(FIELDS))
        given = {"rule": rule, "level": level, "techniques": technique, "program": program}
        if unread is not None and given.get(unread) is not None:
            raise StoreError("not read: a thing searched for as read and as not read at once")
        lines_only = (rule, technique, level, broken, program, unread)
        if kind in FINDING_KINDS and any(x is not None for x in lines_only):
            raise StoreError("rule, technique, level, broken, program and not read are of the kept lines: a finding "
                             "of the server's own holds none of them")
        if kind in FINDING_KINDS:
            source, rows = "findings", self._findings_searched(tenant, low, high, endpoint, kind, before)
        else:
            source, rows = "lines", self._lines_searched(tenant, since, until, endpoint, kind, rule, technique,
                                                          level, broken, program, unread, before, alarmed)
        asked = SEARCH_ASKED if words is not None else limit + 1
        needle = words.lower() if words is not None else None
        found, read, last = [], 0, None
        with self._read() as c:
            result = c.execute(rows.limit(asked).execution_options(yield_per=FILL_BATCH))
            try:
                for row in result:
                    read, last = read + 1, row
                    said = _summary(row, source) if needle is not None else ""
                    if not places and source == "lines" and (row.rule_id in PLACE_RULES or PLACE_SAID in said):
                        said = ""   # ADR-0020 decision 9 (T-15): a place's label is never looked for
                    if needle is None or needle in said.lower():
                        found.append(self._line_row(row) if source == "lines" else dict(row._mapping))
                        if len(found) > limit:
                            break
            finally:
                result.close()
        more = len(found) > limit
        bounded = not more and needle is not None and read >= asked
        found = found[:limit]
        if more:
            after = found[-1]["seq"]
        else:
            after = last.seq if bounded else None
        when = None
        if bounded:
            when = last.received if source == "lines" else last.at
        return {"source": source, "rows": found, "more": more, "read": read, "bounded": bounded, "reached": when,
                "next": after}

    def _lines_searched(self, tenant, since, until, endpoint, kind, rule, technique, level, broken, program, unread,
                        before, alarmed=False):
        where = [EVENTS.c.tenant == tenant, EVENTS.c.received >= since, EVENTS.c.received < until]
        if alarmed:
            where.append(EVENTS.c.alarm == 1)
        if endpoint is not None:
            where.append(EVENTS.c.endpoint_key == name_key(endpoint))
        if kind is not None:
            where.append(EVENTS.c.kind == kind)
        if broken is not None:
            where.append(EVENTS.c.broken.is_not(None) if broken else EVENTS.c.broken.is_(None))
        if rule is not None:
            where.append(EVENT_FIELDS.c.rule_id == rule)
        if level is not None:
            where.append(EVENT_FIELDS.c.level == level)
        if program is not None:
            where.append(EVENT_FIELDS.c.program == program)
        if technique is not None:   # decision 3: a parent finds its sub-techniques
            exact = EVENT_FIELDS.c.techniques.contains("," + technique + ",", autoescape=True)
            where.append(exact if "." in technique else or_(
                exact, EVENT_FIELDS.c.techniques.contains("," + technique + ".", autoescape=True)))
        if unread is not None:
            column = {"rule": EVENT_FIELDS.c.rule_id, "level": EVENT_FIELDS.c.level,
                      "techniques": EVENT_FIELDS.c.techniques, "time": EVENT_FIELDS.c.engine_time,
                      "program": EVENT_FIELDS.c.program}[unread]
            where += [EVENT_FIELDS.c.seq.is_not(None), column.is_(None)]
        if before is not None:
            where.append(EVENTS.c.seq < before)
        return self._lines_read().where(*where).order_by(EVENTS.c.seq.desc())

    @staticmethod
    def _findings_searched(tenant, low, high, endpoint, kind, before):
        where = [FINDINGS.c.tenant == tenant, FINDINGS.c.moment >= low, FINDINGS.c.moment < high,
                 FINDINGS.c.kind == kind]
        if endpoint is not None:
            where.append(FINDINGS.c.endpoint_key == name_key(endpoint))
        if before is not None:
            where.append(FINDINGS.c.seq < before)
        return select(FINDINGS).where(*where).order_by(FINDINGS.c.seq.desc())

    # the administrators' record

    @_written
    def record_add(self, tenant, who, what, at):
        """Add one entry to the tenant's administrators' record, chained as events are: its line holds prev, the
        word first on the first entry, else the digest of the entry's line before it. Nothing changes an entry.
        Returns {seq, prev, digest, line}."""
        _tenant(tenant), _text(who, NAME, "who"), _time(at, "at")
        if not isinstance(what, str) or not what:
            raise StoreError("what: a text")
        with self._write() as c:
            self._lock(c, tenant)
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

    @_written
    def record_reading(self, tenant, who, what, at, kinds, most, refused, refused_kind, probe=False):
        """ADR-0016 A-7: one line of a reading (a timeline opened, a search) in the tenant's administrators' record,
        unless who already wrote most lines of the reading kinds (the texts such a line begins with) in the clock hour
        of at: then nothing is written of it, and the refusal's line - refused(until), beginning refused_kind - is
        written once in that hour. One write, the tenant locked first. ADR-0018 A-6: probe - the bound judged before a
        making, and the reading's line not written (the refusal's is, where it is met). Returns {written: whether the
        reading's line was written, refused: whether the bound was met, until: when the hour turns}."""
        _tenant(tenant), _text(who, NAME, "who"), _time(at, "at")
        if not isinstance(what, str) or not what:
            raise StoreError("what: a text")
        if not isinstance(kinds, (tuple, list)) or not kinds or not all(isinstance(k, str) and k for k in kinds) or (
                not isinstance(refused_kind, str) or not refused_kind or not callable(refused)):
            raise StoreError("kinds: the texts a reading's line begins with; refused: its refusal's line")
        if isinstance(most, bool) or not isinstance(most, int) or not 1 <= most <= BATCH_MOST:
            raise StoreError("most: a number of lines from 1 to %d" % BATCH_MOST)
        hour = millis(at) // HOUR * HOUR
        since, until = _instant_text(hour), _instant_text(hour + HOUR)
        mine = and_(RECORD.c.tenant == tenant, RECORD.c.who == who, RECORD.c.at >= since, RECORD.c.at < until)
        with self._write() as c:
            self._lock(c, tenant)
            count = c.execute(select(func.count()).select_from(RECORD).where(mine, or_(
                *[RECORD.c.what.startswith(k, autoescape=True) for k in kinds]))).scalar_one()
            if count < most:
                if not probe:
                    self._record_entry(c, tenant, who, what, at)
                return {"written": not probe, "refused": False, "until": until}
            if c.execute(select(RECORD.c.seq).where(mine, RECORD.c.what.startswith(refused_kind, autoescape=True))
                         .limit(1)).first() is None:
                self._record_entry(c, tenant, who, refused(until), at)
            return {"written": False, "refused": True, "until": until}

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
    def record_check(self, tenant, after=0, limit=None):
        """The problems of the tenant's administrators' record, as texts; [] where it is whole: numbered from 1
        without a gap, each prev the digest of the line before it (first on the first), each digest its line's,
        each line its row's. after and limit bound it: the entries after the seq given, at most limit (None: to
        the end), the first of them held to the digest of the entry numbered after. It proves the record agrees
        with itself; it does not prove that nobody who holds the database wrote it again whole."""
        _tenant(tenant), _seq(after, "after")
        if after is None or after < 0:
            raise StoreError("after: a seq")
        if limit is not None:
            _limit(limit)
        problems, seq, head, left = [], after, event.FIRST, limit
        if after:
            with self._read() as c:
                head = c.execute(select(RECORD.c.digest).where(RECORD.c.tenant == tenant,
                                                               RECORD.c.seq == after)).scalar()
            if head is None:
                problems.append("entry %d: not there" % after)
        while left is None or left > 0:
            rows = self.record(tenant, after=seq, limit=BATCH if left is None else min(BATCH, left))
            for row in rows:
                seq += 1
                line = event.line(event.chained({"tenant": tenant, "n": row["seq"], "at": row["at"],
                                                 "who": row["who"], "what": row["what"]}, row["prev"]))
                if row["seq"] != seq:
                    problems.append("entry %d: numbered %d" % (seq, row["seq"]))
                    seq = row["seq"]
                if head is not None and row["prev"] != head:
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

    @_guarded
    def findings_check(self, tenant, after=0, limit=None):
        """ADR-0017 decision 12: the problems of the tenant's server's own findings, as record_check() says the
        record's: numbered from 1 without a gap, each prev the digest of the line before it (first on the first), each
        digest its line's, each line its row's (_finding_said). after and limit bound it: the findings after the seq
        given, at most limit (None: to the end), the first held to the digest of the finding numbered after. It proves
        the chain agrees with itself; it does not prove that nobody who holds the database wrote it again whole."""
        _tenant(tenant), _seq(after, "after")
        if after is None or after < 0:
            raise StoreError("after: a seq")
        if limit is not None:
            _limit(limit)
        problems, seq, head, left = [], after, event.FIRST, limit
        if after:
            with self._read() as c:
                head = c.execute(select(FINDINGS.c.digest).where(FINDINGS.c.tenant == tenant,
                                                                 FINDINGS.c.seq == after)).scalar()
            if head is None:
                problems.append("finding %d: not there" % after)
        while left is None or left > 0:
            rows = self.findings(tenant, after=seq, limit=BATCH if left is None else min(BATCH, left))
            for row in rows:
                seq += 1
                if row["seq"] != seq:
                    problems.append("finding %d: numbered %d" % (seq, row["seq"]))
                    seq = row["seq"]
                if head is not None and row["prev"] != head:
                    problems.append("finding %d: its prev is not the digest of the finding before it" % seq)
                if row["line"] != event.line(event.chained(_finding_said(tenant, row), row["prev"])):
                    problems.append("finding %d: its line is not its row's" % seq)
                if row["digest"] != event.digest(row["line"]):
                    problems.append("finding %d: its digest is not its line's" % seq)
                head = row["digest"]
            if left is not None:
                left -= len(rows)
            if len(rows) < BATCH:
                return problems
        return problems

    # ADR-0018: general reports. Every read takes the tenant first, from the caller's seat alone, and none joins,
    # unions or counts across tenants (decision 5); every read is bounded, and every bound and every column is the
    # store's own - nothing of a request reaches the database's own language (decision 2). Days are cut here only as
    # instants the caller worked out from the organisation's own zone; what is kept stays in the server's one time.

    @_guarded
    def tenant_time(self, tenant):
        """Decision 11: the organisation's own time - {zone, week (0 Monday to 6 Sunday), at, by}; UTC and Monday, at
        and by None, where none was set."""
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(TENANT_TIME.c.zone, TENANT_TIME.c.week, TENANT_TIME.c.at, TENANT_TIME.c.by)
                            .where(TENANT_TIME.c.tenant == tenant)).first()
        return dict(row._mapping) if row is not None else {"zone": ZONE_UTC, "week": WEEK_MONDAY, "at": None,
                                                           "by": None}

    @_written
    def tenant_time_set(self, tenant, zone, week, at, entry):
        """Decision 11 (D-20): the organisation's own time set - a zone this server knows (_zone) and the day its week
        begins - with entry in its record, one write (a recorded act). A zone not known here is refused, unchanged.
        A-11: entry's what may be a function of the time before ({zone, week}), read in the same write."""
        _tenant(tenant), _zone(zone), _week(week), _time(at, "at")
        said = entry[1] if isinstance(entry, tuple) and len(entry) == 2 and callable(entry[1]) else None
        who, what = _entry((entry[0], "-") if said else entry)
        with self._write() as c:
            self._lock(c, tenant)
            if said:
                row = c.execute(select(TENANT_TIME.c.zone, TENANT_TIME.c.week).where(
                    TENANT_TIME.c.tenant == tenant)).first()
                what = said({"zone": row.zone, "week": row.week} if row is not None else {
                    "zone": ZONE_UTC, "week": WEEK_MONDAY})
                if not isinstance(what, str) or not what:
                    raise StoreError("what: a text")
            c.execute(delete(TENANT_TIME).where(TENANT_TIME.c.tenant == tenant))
            c.execute(insert(TENANT_TIME).values(tenant=tenant, zone=zone, week=week, at=at, by=who))
            self._record_entry(c, tenant, who, what, at)

    @_guarded
    def provider_time(self):
        """Decision 6: the provider's own time, the installation's - {zone, week, at, by}; UTC and Monday where none
        was set."""
        with self._read() as c:
            row = c.execute(select(PROVIDER_TIME.c.zone, PROVIDER_TIME.c.week, PROVIDER_TIME.c.at, PROVIDER_TIME.c.by)
                            .where(PROVIDER_TIME.c.one == 1)).first()
        return dict(row._mapping) if row is not None else {"zone": ZONE_UTC, "week": WEEK_MONDAY, "at": None,
                                                           "by": None}

    @_written
    def provider_time_set(self, zone, week, at, who, what):
        """Decision 6: the provider's own time set, with its line in the installation's own record, one write. A-11:
        what may be a function of the time before ({zone, week}), read in the same write."""
        _zone(zone), _week(week), _time(at, "at"), _text(who, NAME, "who")
        if not callable(what) and (not isinstance(what, str) or not what):
            raise StoreError("what: a text")
        with self._write() as c:
            self._lock_installation(c)
            if callable(what):
                row = c.execute(select(PROVIDER_TIME.c.zone, PROVIDER_TIME.c.week).where(PROVIDER_TIME.c.one == 1)).first()
                what = what({"zone": row.zone, "week": row.week} if row is not None else {
                    "zone": ZONE_UTC, "week": WEEK_MONDAY})
                if not isinstance(what, str) or not what:
                    raise StoreError("what: a text")
            c.execute(delete(PROVIDER_TIME).where(PROVIDER_TIME.c.one == 1))
            c.execute(insert(PROVIDER_TIME).values(one=1, zone=zone, week=week, at=at, by=who))
            self._installation_entry(c, who, what, at)

    @staticmethod
    def _part(tenant, part):
        """Decision 2: what one of REPORT_PARTS counts - (its table or join, its time column, whether that column is a
        time's text (else a millisecond), the rest of its fixed where), the tenant first."""
        joined = EVENTS.join(EVENT_FIELDS, and_(EVENT_FIELDS.c.tenant == EVENTS.c.tenant,
                                                EVENT_FIELDS.c.seq == EVENTS.c.seq))
        lines = (EVENTS, EVENTS.c.received, True)
        found = (FINDINGS, FINDINGS.c.moment, False)
        parts = {"alarms": lines + ([EVENTS.c.alarm == 1],), "lines": lines + ([],),
                 "breaks": lines + ([EVENTS.c.broken.is_not(None)],),
                 "digests": lines + ([EVENTS.c.broken.is_not(None), func.length(EVENTS.c.line) == 0],),
                 "holes": lines + ([EVENTS.c.kind == "hole"],),
                 "reaches": (joined, EVENTS.c.received, True, [EVENT_FIELDS.c.rule_id.in_(PLACE_RULES)]),
                 "gaps": found + ([FINDINGS.c.kind == GAP],), "unwritten": found + ([FINDINGS.c.kind == UNWRITTEN],),
                 "record": (RECORD, RECORD.c.at, True, []), "acts": (CASE_ACTS, CASE_ACTS.c.at, True, [])}
        if part not in parts:
            raise StoreError("part: one of %s" % ", ".join(REPORT_PARTS))
        source, column, text, where = parts[part]
        table = EVENTS if source is joined else source
        return source, column, text, [table.c.tenant == tenant] + where

    @staticmethod
    def _cuts(cuts):
        """Decision 3: the instants a span is cut at, in milliseconds, rising - at most 367 (a period of 366 days, by
        day at most 92: the caller's bound)."""
        if not isinstance(cuts, (list, tuple)) or not 2 <= len(cuts) <= 367 or any(
                isinstance(x, bool) or not isinstance(x, int) or not 0 <= x <= BIGGEST for x in cuts) or any(
                a >= b for a, b in zip(cuts, cuts[1:])):
            raise StoreError("cuts: 2 to 367 instants in milliseconds, rising")
        return list(cuts)

    @_guarded
    def report_measure(self, tenant, low, high, most):
        """Decision 3, A-3: the span from low (taken) to high (not taken), in milliseconds, measured on the indexes before
        anything is counted - {lines: the tenant's kept lines received in it, findings: its server's own findings,
        record: its record's lines} - each read stopping at its bound and one more (most: {lines, findings, record}), so
        that a refusal costs bounded work whatever the span holds: a count past its bound is most + 1, at least."""
        _tenant(tenant)
        low, high = self._cuts([low, high])
        if not isinstance(most, dict) or set(most) != {"lines", "findings", "record"} or any(
                isinstance(v, bool) or not isinstance(v, int) or not 0 <= v < REPORT_MEASURE_MOST
                for v in most.values()):
            raise StoreError("most: {lines, findings, record}, each a number below %d" % REPORT_MEASURE_MOST)
        since, until = _instant_text(low), _instant_text(high)
        reads = {"lines": select(EVENTS.c.seq).where(EVENTS.c.tenant == tenant, EVENTS.c.received >= since,
                                                     EVENTS.c.received < until),
                 "findings": select(FINDINGS.c.seq).where(FINDINGS.c.tenant == tenant, FINDINGS.c.moment >= low,
                                                          FINDINGS.c.moment < high),
                 "record": select(RECORD.c.seq).where(RECORD.c.tenant == tenant, RECORD.c.at >= since,
                                                      RECORD.c.at < until)}
        with self._read() as c:
            return {what: c.execute(select(func.count()).select_from(
                read.limit(most[what] + 1).subquery())).scalar_one() for what, read in reads.items()}

    @_guarded
    def report_cut(self, tenant, part, cuts, kind=None):
        """Decision 2: the count of one of REPORT_PARTS in each piece of a span cut at cuts (milliseconds, rising): one
        bounded count a piece, by its index; kind: of "acts", a case's act's kind (CASE_ACT_KINDS). The cutting is the
        caller's, from the organisation's own zone; the database compares instants alone."""
        _tenant(tenant)
        cuts = self._cuts(cuts)
        source, column, text, where = self._part(tenant, part)
        if kind is not None:
            if part != "acts" or kind not in CASE_ACT_KINDS:
                raise StoreError("kind: of the acts, one of %s" % ", ".join(CASE_ACT_KINDS))
            where = where + [CASE_ACTS.c.kind == kind]
        bounds = [_instant_text(x) for x in cuts] if text else cuts
        got = []
        with self._read() as c:
            for low, high in zip(bounds, bounds[1:]):
                got.append(c.execute(select(func.count()).select_from(source).where(
                    *where, column >= low, column < high)).scalar_one())
        return got

    @_guarded
    def report_grouped(self, tenant, part, low, high, most=REPORT_GROUPS_MOST):
        """Decisions 2 and 3: the count of one of REPORT_GROUPED in the span from low to high (milliseconds) by its
        fixed column - [(key, name, count)] in no order (the caller ranks them, the same on every product), a key None
        where the thing was not read from the line; or None where more than most keys hold it (the caller refuses the
        table: it is never cut). rule, level, techniques, program, endpoint: of the kept lines that carry an alarm;
        reach_endpoint, reach_rule: of those whose rule is a reach of a protected place; act_kind: the record's lines
        are not grouped here (report_record)."""
        _tenant(tenant)
        low, high = self._cuts([low, high])
        if isinstance(most, bool) or not isinstance(most, int) or not 1 <= most <= REPORT_GROUPS_MOST:
            raise StoreError("most: a number of groups from 1 to %d" % REPORT_GROUPS_MOST)
        columns = {"rule": (EVENT_FIELDS.c.rule_id,), "level": (EVENT_FIELDS.c.level,),
                   "techniques": (EVENT_FIELDS.c.techniques,), "program": (EVENT_FIELDS.c.program,),
                   "endpoint": (EVENTS.c.endpoint_key, EVENTS.c.endpoint),
                   "reach_endpoint": (EVENTS.c.endpoint_key, EVENTS.c.endpoint),
                   "reach_rule": (EVENT_FIELDS.c.rule_id,), "act_kind": (CASE_ACTS.c.kind,)}
        if part not in columns:
            raise StoreError("part: one of %s" % ", ".join(REPORT_GROUPED))
        keys = columns[part]
        if part == "act_kind":
            source = CASE_ACTS
            where = [CASE_ACTS.c.tenant == tenant, CASE_ACTS.c.at >= _instant_text(low),
                     CASE_ACTS.c.at < _instant_text(high)]
        else:
            source = EVENTS.outerjoin(EVENT_FIELDS, and_(EVENT_FIELDS.c.tenant == EVENTS.c.tenant,
                                                         EVENT_FIELDS.c.seq == EVENTS.c.seq))
            where = [EVENTS.c.tenant == tenant, EVENTS.c.received >= _instant_text(low),
                     EVENTS.c.received < _instant_text(high)]
            where.append(EVENT_FIELDS.c.rule_id.in_(PLACE_RULES) if part.startswith("reach_") else EVENTS.c.alarm == 1)
        with self._read() as c:
            rows = list(c.execute(select(*keys, func.count()).select_from(source).where(*where).group_by(*keys)
                                  .limit(most + 1)))
        if len(rows) > most:
            return None
        return [(row[0], row[1] if len(keys) == 2 else row[0], row[-1]) for row in rows]

    @_guarded
    def report_sight(self, tenant, low, high, limit=REPORT_SIGHT_MOST):
        """Decisions 2 (a) and 4, A-3, A-4: what the server judged of its own sight touching the span from low to high
        (milliseconds), from reads each bounded on both sides - {silences: its silences and hearings again judged in
        the span, in order ({endpoint_key, endpoint, kind, moment, heard}); before: {endpoint_key: the last of them
        judged before the span, of each endpoint}; after: {endpoint_key: the first of them judged at or after the
        span's end} - so that a silence is read by whether its not-heard time touches the span, whenever it was judged;
        absences: its absences whose blind time and hold touch the span ({moment, heard}): those judged in the span
        and its hold before it, and the first judged after it (no later one can begin before it, the timer's pass
        being judged after it); passed: its timer's last whole pass (None: never); made: when the organisation was
        made; bounded: True where a read met its bound}. The endpoints are read at most REPORT_ENDPOINTS_MOST (the
        caller refuses past it), each by the index it has, two seeks of one row."""
        _tenant(tenant)
        low, high = self._cuts([low, high])
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= REPORT_SIGHT_MOST:
            raise StoreError("limit: a number of rows from 1 to %d" % REPORT_SIGHT_MOST)
        cols = (FINDINGS.c.endpoint_key, FINDINGS.c.endpoint, FINDINGS.c.kind, FINDINGS.c.moment, FINDINGS.c.heard)
        silence = FINDINGS.c.kind.in_(SILENCE_KINDS)
        absent = and_(FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key.is_(None), FINDINGS.c.kind == ABSENT)
        with self._read() as c:
            me = c.execute(select(TENANTS.c.passed, TENANTS.c.made).where(TENANTS.c.tenant == tenant)).first()
            if me is None:
                raise Unknown("no such tenant")
            silences = [dict(r._mapping) for r in c.execute(select(*cols).where(
                FINDINGS.c.tenant == tenant, FINDINGS.c.moment >= low, FINDINGS.c.moment < high, silence)
                .order_by(FINDINGS.c.moment, FINDINGS.c.seq).limit(limit + 1))]
            absences = [dict(r._mapping) for r in c.execute(select(FINDINGS.c.moment, FINDINGS.c.heard).where(
                absent, FINDINGS.c.moment >= low - HOLD * 1000, FINDINGS.c.moment < high)
                .order_by(FINDINGS.c.moment, FINDINGS.c.seq).limit(limit + 1))]
            later = c.execute(select(FINDINGS.c.moment, FINDINGS.c.heard).where(absent, FINDINGS.c.moment >= high)
                              .order_by(FINDINGS.c.moment, FINDINGS.c.seq).limit(1)).first()
            if later is not None and later.heard is not None and later.heard < _instant_text(high):
                absences.append(dict(later._mapping))
            keys = list(c.execute(select(ENDPOINTS.c.key).where(ENDPOINTS.c.tenant == tenant)
                                  .order_by(ENDPOINTS.c.key).limit(REPORT_ENDPOINTS_MOST + 1)).scalars())
            before, after = {}, {}
            for key in keys[:REPORT_ENDPOINTS_MOST]:   # by the index each has, from the span's ends (A-10)
                mine = and_(FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key == key, silence)
                row = c.execute(select(*cols).where(mine, FINDINGS.c.moment < low).order_by(
                    FINDINGS.c.moment.desc(), FINDINGS.c.seq.desc()).limit(1)).first()
                if row is not None:
                    before[key] = dict(row._mapping)
                row = c.execute(select(*cols).where(mine, FINDINGS.c.moment >= high).order_by(
                    FINDINGS.c.moment, FINDINGS.c.seq).limit(1)).first()
                if row is not None:
                    after[key] = dict(row._mapping)
        return {"silences": silences[:limit], "absences": absences[:limit], "before": before, "after": after,
                "passed": me.passed, "made": me.made, "bounded": len(silences) > limit or len(absences) > limit or
                len(keys) > REPORT_ENDPOINTS_MOST}

    @_guarded
    def report_fleet(self, tenant):
        """Decisions 2 (a), (c), (d), (f): what the organisation's endpoints are now, from bounded reads - {endpoints:
        [{key, name, blind: what its engine says it cannot see, now (a list)}], enrolled: {key: its first credential's
        making}, groups: {key: the name of the group it is in now}, places: {key: what it last said of its protected
        places (None: no list)}, notices: {key: the counts it last said of its notices, since its service began},
        bounded: True where more than REPORT_ENDPOINTS_MOST endpoints are held (the caller refuses)}. No label of a
        place leaves here: its state alone (T-15)."""
        _tenant(tenant)
        most = REPORT_ENDPOINTS_MOST
        with self._read() as c:
            endpoints = [{"key": r.key, "name": r.name, "blind": json.loads(r.blind) if r.blind else []}
                         for r in c.execute(select(ENDPOINTS.c.key, ENDPOINTS.c.name, ENDPOINTS.c.blind).where(
                             ENDPOINTS.c.tenant == tenant).order_by(ENDPOINTS.c.key).limit(most + 1))]
            enrolled = {}
            for r in c.execute(select(CREDENTIALS.c.endpoint_key, func.min(CREDENTIALS.c.made)).where(
                    CREDENTIALS.c.tenant == tenant).group_by(CREDENTIALS.c.endpoint_key).limit(most + 1)):
                enrolled[r[0]] = r[1]
            names = {r.id: r.name for r in c.execute(select(GROUPS.c.id, GROUPS.c.name).where(
                GROUPS.c.tenant == tenant).limit(GROUPS_MOST + 1))}
            groups = {r.endpoint_key: r.group_id for r in c.execute(select(MEMBERS.c.endpoint_key, MEMBERS.c.group_id)
                                                                   .where(MEMBERS.c.tenant == tenant).limit(most + 1))}
            places = {}
            for r in c.execute(select(PLACES_SAID.c.endpoint_key, PLACES_SAID.c.places).where(
                    PLACES_SAID.c.tenant == tenant).limit(most + 1)):
                listed = json.loads(r.places) if r.places is not None else None
                places[r.endpoint_key] = None if listed is None else [p["state"] for p in listed]
            notices = {r.endpoint_key: {"made": r.made, "policy": r.policy, "nobody": r.nobody, "since": r.since}
                       for r in c.execute(select(NOTICES_SAID.c.endpoint_key, NOTICES_SAID.c.made,
                                                 NOTICES_SAID.c.policy, NOTICES_SAID.c.nobody, NOTICES_SAID.c.since)
                                          .where(NOTICES_SAID.c.tenant == tenant).limit(most + 1))}
        bounded = len(endpoints) > most or len(enrolled) > most
        return {"endpoints": endpoints[:most], "enrolled": enrolled,
                "groups": {k: (ALL_NAME if g == ALL else names.get(g)) for k, g in groups.items()},
                "places": places, "notices": notices, "bounded": bounded}

    @_guarded
    def report_record(self, tenant, low, high, after=0, limit=BATCH):
        """Decision 2 (e): the tenant's record's lines in the span from low to high (milliseconds) after the seq given,
        in order, at most limit - {seq, what} alone: the caller counts them by the record's own words."""
        _tenant(tenant), _limit(limit), _seq(after, "after")
        low, high = self._cuts([low, high])
        with self._read() as c:
            return [dict(r._mapping) for r in c.execute(select(RECORD.c.seq, RECORD.c.what).where(
                RECORD.c.tenant == tenant, RECORD.c.at >= _instant_text(low), RECORD.c.at < _instant_text(high),
                RECORD.c.seq > (after or 0)).order_by(RECORD.c.seq).limit(limit))]

    @_written
    def record_daily(self, tenant, who, what, at, kind):
        """Decision 6 (T-7): one line of who in the tenant's record a day (the server's UTC day of at) of the kind (the
        text such a line begins with): written where who wrote none of it that day. Returns whether it was written."""
        _tenant(tenant), _text(who, NAME, "who"), _time(at, "at")
        if not isinstance(what, str) or not isinstance(kind, str) or not kind or not what.startswith(kind):
            raise StoreError("what: a text that begins with its kind")
        day = millis(at) // DAY * DAY
        with self._write() as c:
            self._lock(c, tenant)
            if c.execute(select(RECORD.c.seq).where(
                    RECORD.c.tenant == tenant, RECORD.c.who == who, RECORD.c.at >= _instant_text(day),
                    RECORD.c.at < _instant_text(day + DAY), RECORD.c.what.startswith(kind, autoescape=True))
                    .limit(1)).first() is not None:
                return False
            self._record_entry(c, tenant, who, what, at)
            if not apart.in_time():   # F-10 (T-1): the deadline read after the line, before its commit: late, undone
                raise Late("the read's deadline fell before its line was kept: nothing was written")
            return True

    # ADR-0020: a program reads the console. Every method takes the tenant first; a token's tenant is the one its own
    # words name, read by the reading API's one binding function (reading.bind) and by the page of its tenant alone

    @staticmethod
    def _read_live(row, at):
        """Decisions 4, 5: a token that may read at at - held with its digest, not ended, before its end."""
        return (row is not None and row.digest is not None and row.ended is None
                and millis(row.ends) > millis(at))

    @_written
    def read_token_add(self, tenant, id, digest, name, maker, at, ends, kinds, quiet, entry):
        """Decisions 1, 3, 4, 15: a reading token made - its id, the digest of its secret, its name (one among the
        tenant's live tokens, whatever its case), its maker, its end (after at, at most READ_DAYS_MOST days after),
        its kinds (of READ_KINDS), its longest quiet in hours (None: the stated choice that no reader is expected at
        set times) - with its line of the record (entry: (who, what)), in one write. Bound where READ_TOKENS_MOST are
        live; Enrolled where a live one holds the name. Returns the record's entry."""
        _tenant(tenant), _hex(digest, "digest"), _text(maker, NAME, "maker"), _time(at, "at"), _time(ends, "ends")
        if not isinstance(id, str) or not READ_ID.match(id):
            raise StoreError("id: 32 hexadecimal digits")
        if not isinstance(name, str) or not READ_NAME.match(name):
            raise StoreError("name: plain characters, 1 to 64")
        if not millis(at) < millis(ends) <= millis(at) + READ_DAYS_MOST * DAY:
            raise StoreError("ends: after its making, at most %d days after it" % READ_DAYS_MOST)
        if (not isinstance(kinds, (list, tuple)) or not kinds or any(k not in READ_KINDS for k in kinds)
                or len(set(kinds)) != len(kinds)):
            raise StoreError("kinds: of %s, each once" % ", ".join(READ_KINDS))
        if quiet is not None and (isinstance(quiet, bool) or not isinstance(quiet, int)
                                  or not 1 <= quiet <= READ_QUIET_MOST):
            raise StoreError("quiet: hours from 1 to %d, or none" % READ_QUIET_MOST)
        who, what = entry
        _text(who, NAME, "who")
        with self._write() as c:
            self._lock(c, tenant)
            live = [r for r in c.execute(select(READ_TOKENS).where(
                READ_TOKENS.c.tenant == tenant, READ_TOKENS.c.ended.is_(None)).limit(BATCH_MOST))
                if self._read_live(r, at)]
            if len(live) >= READ_TOKENS_MOST:
                raise Bound("tokens", READ_TOKENS_MOST)
            if any(r.name.lower() == name.lower() for r in live):
                raise Enrolled("a live reading token of the organisation holds that name")
            c.execute(insert(READ_TOKENS).values(
                tenant=tenant, id=id, digest=digest, name=name, maker=maker, made=at, ends=ends,
                kinds=",".join(k for k in READ_KINDS if k in kinds), quiet=quiet, ended=None, ender=None, end_how=None,
                used=None, failures=0, failed_hour=None, failed_said=None, quiet_said=None))
            return self._record_entry(c, tenant, who, what, at)

    @staticmethod
    def _hours_unsaid(c, tenant, id, before=None):
        """ADR-0020 A-6: a token's hours whose counts are not yet in the record, in order (before: those of hours
        before it alone), at most BATCH; each marked said by the caller's write."""
        where = [READ_HOURS.c.tenant == tenant, READ_HOURS.c.id == id, READ_HOURS.c.said == 0]
        if before is not None:
            where.append(READ_HOURS.c.hour < before)
        return [dict(r._mapping) for r in c.execute(select(READ_HOURS).where(*where).order_by(READ_HOURS.c.hour)
                                                    .limit(BATCH))]

    @staticmethod
    def _hours_said(c, tenant, id, hours):
        for hour in hours:
            c.execute(update(READ_HOURS).where(READ_HOURS.c.tenant == tenant, READ_HOURS.c.id == id,
                                               READ_HOURS.c.hour == hour["hour"]).values(said=1))

    @_written
    def read_token_end(self, tenant, id, at, entry):
        """Decision 5: the tenant's token of that id ended at once by a person, with its line of the record (entry:
        (who, what(name, hours))) - A-6: carrying the counts of its hours not yet written, the hour now among them -
        in one write; kept as a row, ended. Unknown where the tenant holds no such token not ended. Returns the
        record's entry."""
        _tenant(tenant), _time(at, "at")
        who, what = entry
        _text(who, NAME, "who")
        if not isinstance(id, str) or not READ_ID.match(id):
            raise Unknown("no such reading token")
        with self._write() as c:
            self._lock(c, tenant)
            row = c.execute(select(READ_TOKENS).where(READ_TOKENS.c.tenant == tenant, READ_TOKENS.c.id == id)).first()
            if row is None or row.ended is not None:
                raise Unknown("no such reading token not ended")
            c.execute(update(READ_TOKENS).where(READ_TOKENS.c.tenant == tenant, READ_TOKENS.c.id == id).values(
                ended=at, ender=who, end_how=READ_ENDED))
            hours = self._hours_unsaid(c, tenant, id)
            self._hours_said(c, tenant, id, hours)
            return self._record_entry(c, tenant, who, what(row.name, hours), at)

    @_guarded
    def read_token(self, tenant, id):
        """Decision 4: the tenant's reading token of that id as a dict, or None - one read whatever is given, so that
        a tenant or an id not held costs what a held one does."""
        _tenant(tenant)
        if not isinstance(id, str) or not READ_ID.match(id):
            raise StoreError("id: 32 hexadecimal digits")
        with self._read() as c:
            row = c.execute(select(READ_TOKENS).where(READ_TOKENS.c.tenant == tenant, READ_TOKENS.c.id == id)).first()
        return dict(row._mapping) if row is not None else None

    @_guarded
    def read_tokens(self, tenant, at, limit=BATCH):
        """Decisions 5, 18: the tenant's reading tokens not ended and those ended in the last READ_LISTED_DAYS days,
        the newest made first, at most limit; each with its last hour's counts (hour: None where it never read)."""
        _tenant(tenant), _time(at, "at"), _limit(limit)
        cut = _instant_text(max(0, millis(at) - READ_LISTED_DAYS * DAY))
        with self._read() as c:
            rows = [dict(r._mapping) for r in c.execute(select(READ_TOKENS).where(
                READ_TOKENS.c.tenant == tenant, or_(READ_TOKENS.c.ended.is_(None), READ_TOKENS.c.ended >= cut))
                .order_by(READ_TOKENS.c.made.desc(), READ_TOKENS.c.id).limit(limit))]
            for row in rows:
                last = c.execute(select(READ_HOURS).where(READ_HOURS.c.tenant == tenant, READ_HOURS.c.id == row["id"])
                                 .order_by(READ_HOURS.c.hour.desc()).limit(1)).first()
                row["hour"] = dict(last._mapping) if last is not None else None
        return rows

    @_written
    def read_hour(self, tenant, id, at, kind, said):
        """Decision 16: a reading of the tenant's live token in the clock hour of at. Where it is the token's first of
        that hour, its line of the record is written first - said(name, hours): (who, what), hours the counts of its
        hours over and not yet written (A-6; [] where none waits) - and the hour's row begun with the kind first
        read; the hour's requests counted, and the token marked used at at (its quiet's finding then said again when
        due). One write, the tenant locked first. Returns the hour's text, or None where the token may not read now
        (ended, past its end, not held, or carried by a copy): nothing written."""
        _tenant(tenant), _time(at, "at")
        if kind not in READ_KINDS or not isinstance(id, str) or not READ_ID.match(id):
            raise StoreError("kind: one of the reading kinds; id: a token's")
        hour = _instant_text(millis(at) // HOUR * HOUR)
        with self._write() as c:
            self._lock(c, tenant)
            row = c.execute(select(READ_TOKENS).where(READ_TOKENS.c.tenant == tenant, READ_TOKENS.c.id == id)).first()
            if not self._read_live(row, at):
                return None
            mine = and_(READ_HOURS.c.tenant == tenant, READ_HOURS.c.id == id)
            if c.execute(select(READ_HOURS.c.hour).where(mine, READ_HOURS.c.hour == hour)).first() is None:
                hours = self._hours_unsaid(c, tenant, id, before=hour)
                who, what = said(row.name, hours)
                self._record_entry(c, tenant, who, what, at)
                self._hours_said(c, tenant, id, hours)
                c.execute(insert(READ_HOURS).values(tenant=tenant, id=id, hour=hour, kind=kind, requests=1, rows=0,
                                                    refusals=0, said=0))
            else:
                c.execute(update(READ_HOURS).where(mine, READ_HOURS.c.hour == hour).values(
                    requests=READ_HOURS.c.requests + 1))
            c.execute(update(READ_TOKENS).where(READ_TOKENS.c.tenant == tenant, READ_TOKENS.c.id == id).values(
                used=at, quiet_said=None))
        return hour

    @_written
    def read_counted(self, tenant, id, hour, rows=0, refused=False):
        """Decision 16: the hour's counts of the token's answer - the rows it gave, or one refusal. ADR-0021 A-17 (G-4):
        counts that land on an hour already said (an answer in flight across the hour's edge, or the token's end) go to
        a row of their own just after it (its hour and READ_LATE_STEP milliseconds more, its requests none), which the
        timer says in a line of its own: none is lost."""
        _tenant(tenant), _time(hour, "hour")
        if isinstance(rows, bool) or not isinstance(rows, int) or rows < 0:
            raise StoreError("rows: a count")
        with self._write() as c:
            self._lock(c, tenant)
            mine = and_(READ_HOURS.c.tenant == tenant, READ_HOURS.c.id == id)
            key = hour
            for late in range(READ_LATE_MOST):
                held = c.execute(select(READ_HOURS.c.said, READ_HOURS.c.kind).where(
                    mine, READ_HOURS.c.hour == key)).first()
                if held is None and late:
                    c.execute(insert(READ_HOURS).values(tenant=tenant, id=id, hour=key, kind=kind_, requests=0,
                                                        rows=rows, refusals=1 if refused else 0, said=0))
                    return
                if held is None or not held.said:
                    break
                kind_, key = held.kind, _instant_text(millis(hour) + (late + 1) * READ_LATE_STEP)
            c.execute(update(READ_HOURS).where(mine, READ_HOURS.c.hour == key).values(
                rows=READ_HOURS.c.rows + rows, refusals=READ_HOURS.c.refusals + (1 if refused else 0)))

    @_written
    def read_token_failed(self, tenant, id, at, detail, count=None, hour=None):
        """Decision 15, A-2: a try of an id the tenant holds with a secret not right, counted under the id - the caller
        calls it for such a try alone, whatever the source's wait (A-5: nothing is written before a secret is known
        right but this count). Past READ_FAILURES_MOST in the clock hour of at, one finding of the server's with an
        alarm (detail(name, id): its words, never the secret or an address), once that hour. Returns whether the
        finding was written. ADR-0021 A-17 (G-1): count - the tries of the hour as counted by the caller's process
        (hour: that hour, where it is over) - is written as it is; the count takes no lock of the tenant's row, the
        finding alone (once an id an hour) does."""
        _tenant(tenant), _time(at, "at")
        if not isinstance(id, str) or not READ_ID.match(id):
            raise StoreError("id: 32 hexadecimal digits")
        hour = hour if hour is not None else _instant_text(millis(at) // HOUR * HOUR)
        _time(hour, "hour")
        with self._write() as c:
            row = c.execute(select(READ_TOKENS).where(READ_TOKENS.c.tenant == tenant, READ_TOKENS.c.id == id)).first()
            if row is None or row.digest is None or (row.failed_hour is not None and row.failed_hour > hour):
                return False
            same = row.failed_hour == hour
            failures = (max(count, row.failures) if same else count) if count is not None else (
                row.failures + 1 if same else 1)
            said = failures > READ_FAILURES_MOST and row.failed_said != hour
            if said:   # the finding chained: the tenant's one writer, once an id an hour
                self._lock(c, tenant)
                self._finding(c, tenant, READ_FAILED, None, at, detail=detail(row.name, row.id), alarm=1)
            c.execute(update(READ_TOKENS).where(READ_TOKENS.c.tenant == tenant, READ_TOKENS.c.id == id).values(
                failures=failures, failed_hour=hour, failed_said=hour if said else row.failed_said))
            return said

    @_written
    def read_tokens_due(self, tenant, at, ended, quiet, hours):
        """Decisions 5, 15 (rule 4), A-6, the server's timer's: each of the tenant's tokens past its end and not ended
        is ended by its date, a line of the record each carrying its hours not yet written (ended(name, id, ends,
        hours): (who, what)); each live token with a longest quiet that read nothing for longer - since it last read,
        or since its making - is a finding of the server's with an alarm (quiet(name, since, hours): its words), once
        until it reads again; and each token's hours that are over and not yet written are written, one line a token
        (hours(name, id, hours): (who, what)). Read first alone; a write only where something is due. Returns how
        many lines and findings were written."""
        _tenant(tenant), _time(at, "at")
        if self.read_only:   # a writer: refused before anything is read
            raise StoreError("this store was opened to be read (a copy's source): it writes nothing")
        t = millis(at)
        now_hour = _instant_text(t // HOUR * HOUR)

        def due(rows):
            return [r for r in rows if r.digest is not None and (millis(r.ends) <= t or (
                r.quiet is not None and r.quiet_said is None and millis(r.used or r.made) + r.quiet * HOUR < t))]
        mine = and_(READ_TOKENS.c.tenant == tenant, READ_TOKENS.c.ended.is_(None))
        over = and_(READ_HOURS.c.tenant == tenant, READ_HOURS.c.said == 0, READ_HOURS.c.hour < now_hour)
        with self._read() as c:
            if not due(c.execute(select(READ_TOKENS).where(mine).limit(BATCH_MOST))) and c.execute(
                    select(READ_HOURS.c.id).where(over).limit(1)).first() is None:
                return 0
        written = 0
        with self._write() as c:
            self._lock(c, tenant)
            for row in due(c.execute(select(READ_TOKENS).where(mine).limit(BATCH_MOST)).all()):
                key = and_(READ_TOKENS.c.tenant == tenant, READ_TOKENS.c.id == row.id)
                if millis(row.ends) <= t:
                    c.execute(update(READ_TOKENS).where(key).values(ended=row.ends, ender=None, end_how=READ_BY_DATE))
                    unsaid = self._hours_unsaid(c, tenant, row.id)
                    who, what = ended(row.name, row.id, row.ends, unsaid)
                    self._record_entry(c, tenant, who, what, at)
                    self._hours_said(c, tenant, row.id, unsaid)
                else:
                    c.execute(update(READ_TOKENS).where(key).values(quiet_said=at))
                    self._finding(c, tenant, READER_QUIET, None, at, detail=quiet(row.name, row.used or row.made,
                                                                               row.quiet), alarm=1)
                written += 1
            ids = list(c.execute(select(READ_HOURS.c.id).where(over).group_by(READ_HOURS.c.id).order_by(
                READ_HOURS.c.id).limit(BATCH)).scalars())
            for id in ids:
                row = c.execute(select(READ_TOKENS.c.name).where(READ_TOKENS.c.tenant == tenant,
                                                                 READ_TOKENS.c.id == id)).first()
                unsaid = self._hours_unsaid(c, tenant, id, before=now_hour)
                if row is None or not unsaid:
                    continue
                who, what = hours(row.name, id, unsaid)
                self._record_entry(c, tenant, who, what, at)
                self._hours_said(c, tenant, id, unsaid)
                written += 1
        return written

    @_guarded
    def alarm_one(self, tenant, seq):
        """ADR-0020 decision 6 (a): the tenant's kept line of that order number that carries an alarm, with the five
        things read from it; None where the tenant holds none such (another tenant's is not held)."""
        _tenant(tenant), _seq(seq, "seq")
        with self._read() as c:
            row = c.execute(self._lines_read().where(EVENTS.c.tenant == tenant, EVENTS.c.seq == seq,
                                                     EVENTS.c.alarm == 1)).first()
        return self._line_row(row) if row is not None else None

    @_guarded
    def finding_one(self, tenant, seq):
        """ADR-0020 decision 6 (c): the tenant's own finding of that order number, or None."""
        _tenant(tenant), _seq(seq, "seq")
        with self._read() as c:
            row = c.execute(select(FINDINGS).where(FINDINGS.c.tenant == tenant, FINDINGS.c.seq == seq)).first()
        return dict(row._mapping) if row is not None else None

    @_guarded
    def findings_read(self, tenant, since, until, endpoint=None, kind=None, before=None, limit=SEARCH_PAGE):
        """ADR-0020 decisions 6 (c), 10, 11: the tenant's own findings of the span (at most SEARCH_DAYS days, by the
        server's clock), newest first, before the seq given (None: from the newest), of one kind and one endpoint
        where given, each a bound parameter; at most limit, one more asked. {rows, next: the seq a next page reads
        before, or None}."""
        _tenant(tenant), _seq(before, "before")
        low, high, _since, _until = self._span(since, until, SEARCH_DAYS)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= SEARCH_PAGE:
            raise StoreError("limit: a number of rows from 1 to %d" % SEARCH_PAGE)
        if kind is not None and kind not in FINDING_KINDS:
            raise StoreError("kind: one of the server's own")
        where = [FINDINGS.c.tenant == tenant, FINDINGS.c.moment >= low, FINDINGS.c.moment < high]
        if endpoint is not None:
            where.append(FINDINGS.c.endpoint_key == name_key(_text(endpoint, NAME, "endpoint")))
        if kind is not None:
            where.append(FINDINGS.c.kind == kind)
        if before is not None:
            where.append(FINDINGS.c.seq < before)
        with self._read() as c:
            rows = [dict(r._mapping) for r in c.execute(select(FINDINGS).where(*where).order_by(FINDINGS.c.seq.desc())
                                                        .limit(limit + 1))]
        return {"rows": rows[:limit], "next": rows[limit - 1]["seq"] if len(rows) > limit else None}

    @_guarded
    def blind_times(self, tenant, since, until, limit=SEARCH_PAGE):
        """ADR-0020 decision 12 (ADR-0016 A-1): the server's absences whose blind time - from its last pass before
        (heard) to its finding and the HOLD after it - touches the span, whenever written; newest first, at most
        limit, one more asked. {rows, bounded}."""
        _tenant(tenant)
        low, _high, _since, until = self._span(since, until, SEARCH_DAYS)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= SEARCH_PAGE:
            raise StoreError("limit: a number of rows from 1 to %d" % SEARCH_PAGE)
        with self._read() as c:
            rows = [dict(r._mapping) for r in c.execute(select(FINDINGS).where(
                FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key.is_(None), FINDINGS.c.kind == ABSENT,
                FINDINGS.c.moment >= low - HOLD * 1000, FINDINGS.c.heard < until)
                .order_by(FINDINGS.c.seq.desc()).limit(limit + 1))]
        return {"rows": rows[:limit], "bounded": len(rows) > limit}

    # ADR-0017: a case and its export. Every read takes the tenant first, from the caller's seat alone, by keys within
    # it (decision 8); each act is one line of the record, written in the act's own transaction (decision 1)

    @staticmethod
    def _case_row(c, tenant, number):
        """The tenant's case of that number, or Unknown: a case of another tenant is answered as one not held."""
        row = c.execute(select(CASES).where(CASES.c.tenant == tenant, CASES.c.number == number)).first()
        if row is None:
            raise Unknown("no such case")
        return row

    def _case_act(self, c, tenant, number, who, what, at, kind, **more):
        """One act on a case: its line of the record, and its row among the case's acts, which names that line."""
        entry = self._record_entry(c, tenant, who, what, at)
        n = c.execute(select(CASES.c.acts).where(CASES.c.tenant == tenant, CASES.c.number == number)).scalar() + 1
        c.execute(insert(CASE_ACTS).values(tenant=tenant, case_number=number, n=n, at=at, who=who, kind=kind,
                                           record_seq=entry["seq"], export=more.get("export"),
                                           digest=more.get("digest"), size=more.get("size")))
        c.execute(update(CASES).where(CASES.c.tenant == tenant, CASES.c.number == number).values(acts=n))
        return entry

    @staticmethod
    def _case_put(c, tenant, name, at, who, source=None):
        number = (c.execute(select(func.max(CASES.c.number)).where(CASES.c.tenant == tenant)).scalar() or 0) + 1
        c.execute(insert(CASES).values(tenant=tenant, number=number, name=name, state=CASE_OPEN, made=at, maker=who,
                                       closed=None, closer=None, source=source, lines=0, findings=0, runs=0, size=0,
                                       notes=0, acts=0, exports=0))
        return number

    @_written
    def case_make(self, tenant, name, at, who, said):
        """ADR-0017 decision 1: a new open case of the tenant, of that name (a text of at most NAME bytes, no control
        character), numbered after the tenant's last; its line of the record, said(number), in the same write.
        Returns its number."""
        _tenant(tenant), _time(at, "at"), _text(who, NAME, "who")
        if not _case_name_fits(name):
            raise StoreError("name: a text of 1 to %d bytes, no control character, nothing that reorders what is "
                             "read" % NAME)
        with self._write() as c:
            self._lock(c, tenant)
            number = self._case_put(c, tenant, name, at, who)
            self._case_act(c, tenant, number, who, said(number), at, "made")
            return number

    @_written
    def case_add(self, tenant, number, at, who, said, lines=(), findings=(), runs=()):
        """ADR-0017 decision 2: add to the tenant's open case the kept lines and the server's findings of those seqs,
        and the runs of those (endpoint's name, run's id) - at most CASE_ADD_MOST of each kind. A key the tenant does
        not hold is Unknown, as a key of another tenant is: nothing added, nothing said of which. A thing the case holds
        already is one item, and counted as such. Past a bound (CASE_LINES_MOST, CASE_FINDINGS_MOST, CASE_RUNS_MOST,
        CASE_BYTES_MOST of lines) it is Bound and nothing is added; a closed case is Closed. Where anything is added,
        its line of the record, said(counts), in the same write. Returns {lines, findings, runs: those added; again:
        those held already; size: the bytes of the lines added}."""
        _tenant(tenant), _time(at, "at"), _text(who, NAME, "who"), _case_number(number)
        lines, findings = _seqs(lines, "lines"), _seqs(findings, "findings")
        runs = _runs_named(runs)
        with self._write() as c:
            self._lock(c, tenant)
            case_ = self._case_row(c, tenant, number)
            if case_.state != CASE_OPEN:
                raise Closed("the case is closed: it takes nothing more")
            mine = and_(CASE_ITEMS.c.tenant == tenant, CASE_ITEMS.c.case_number == number)
            sizes, held_findings, held_runs = {}, set(), {}
            for chunk in _chunks(lines):
                sizes.update(c.execute(select(EVENTS.c.seq, func.length(EVENTS.c.line)).where(
                    EVENTS.c.tenant == tenant, EVENTS.c.seq.in_(chunk))).all())
            for chunk in _chunks(findings):
                held_findings.update(c.execute(select(FINDINGS.c.seq).where(
                    FINDINGS.c.tenant == tenant, FINDINGS.c.seq.in_(chunk))).scalars())
            for key, ids in _by_endpoint(runs).items():
                for chunk in _chunks(sorted(ids)):
                    held_runs.update({(key, r): None for r in c.execute(select(RUNS.c.run).where(
                        RUNS.c.tenant == tenant, RUNS.c.endpoint_key == key, RUNS.c.run.in_(chunk))).scalars()})
            if len(sizes) != len(lines) or len(held_findings) != len(findings) or len(held_runs) != len(runs):
                raise Unknown("a thing named is not held")
            again = set()
            for kind, refs in (("line", [_seq_ref(q) for q in lines]), ("finding", [_seq_ref(q) for q in findings]),
                               ("run", [_run_ref(name_key(e), r) for e, r in runs])):
                for chunk in _chunks(refs):
                    again.update((kind, ref) for ref in c.execute(select(CASE_ITEMS.c.ref).where(
                        mine, CASE_ITEMS.c.kind == kind, CASE_ITEMS.c.ref.in_(chunk))).scalars())
            new_lines = [q for q in lines if ("line", _seq_ref(q)) not in again]
            new_findings = [q for q in findings if ("finding", _seq_ref(q)) not in again]
            new_runs = [(e, r) for e, r in runs if ("run", _run_ref(name_key(e), r)) not in again]
            size = sum(int(sizes[q] or 0) for q in new_lines)
            collected = self._case_brings(c, tenant, case_) - case_.size   # ADR-0021 A-14: what collections bring
            for what, held, more, most in (("lines", case_.lines, len(new_lines), CASE_LINES_MOST),
                                           ("findings", case_.findings, len(new_findings), CASE_FINDINGS_MOST),
                                           ("runs", case_.runs, len(new_runs), CASE_RUNS_MOST),
                                           ("size", case_.size + collected, size, CASE_BYTES_MOST)):
                if held + more > most:
                    raise Bound(what, most)
            got = {"lines": len(new_lines), "findings": len(new_findings), "runs": len(new_runs), "again": len(again),
                   "size": size}
            rows = ([dict(kind="line", ref=_seq_ref(q), seq=q, endpoint_key=None, endpoint=None, run=None,
                          size=int(sizes[q] or 0)) for q in new_lines] +
                    [dict(kind="finding", ref=_seq_ref(q), seq=q, endpoint_key=None, endpoint=None, run=None, size=0)
                     for q in new_findings] +
                    [dict(kind="run", ref=_run_ref(name_key(e), r), seq=None, endpoint_key=name_key(e), endpoint=e,
                          run=r, size=0) for e, r in new_runs])
            if not rows:
                return got
            c.execute(insert(CASE_ITEMS), [dict(row, tenant=tenant, case_number=number, added=at, adder=who)
                                           for row in rows])
            c.execute(update(CASES).where(CASES.c.tenant == tenant, CASES.c.number == number).values(
                lines=CASES.c.lines + len(new_lines), findings=CASES.c.findings + len(new_findings),
                runs=CASES.c.runs + len(new_runs), size=CASES.c.size + size))
            self._case_act(c, tenant, number, who, said(got), at, "added")
            return got

    @_written
    def case_note(self, tenant, number, text, at, who, said):
        """ADR-0017 decision 1: a note added to the tenant's open case - a text of 1 to NOTE_MOST bytes of UTF-8, no
        control character but a tab and a line's end - with who and when, never changed; its line of the record,
        said(n, digest) (its number and the SHA-256 of its bytes: never its words), in the same write. Returns n."""
        _tenant(tenant), _time(at, "at"), _text(who, NAME, "who"), _case_number(number)
        if not _note_fits(text):
            raise StoreError("note: a text of 1 to %d bytes, no control character but a tab and a line's end"
                             % NOTE_MOST)
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        with self._write() as c:
            self._lock(c, tenant)
            case_ = self._case_row(c, tenant, number)
            if case_.state != CASE_OPEN:
                raise Closed("the case is closed: it takes nothing more")
            if case_.notes >= CASE_NOTES_MOST:
                raise Bound("notes", CASE_NOTES_MOST)
            n = case_.notes + 1
            c.execute(insert(CASE_NOTES).values(tenant=tenant, case_number=number, n=n, at=at, who=who, text=text,
                                                digest=digest))
            c.execute(update(CASES).where(CASES.c.tenant == tenant, CASES.c.number == number).values(notes=n))
            self._case_act(c, tenant, number, who, said(n, digest), at, "noted")
            return n

    @_written
    def case_close(self, tenant, number, at, who, what, said=None):
        """ADR-0017 decision 1: the tenant's open case closed - it takes nothing more and is never opened again; its
        line of the record, what, in the same write. ADR-0021 decision 13: its collections in hand end with it, each
        its own line, said(kind, name, row)."""
        _tenant(tenant), _time(at, "at"), _text(who, NAME, "who"), _case_number(number)
        if not isinstance(what, str) or not what:
            raise StoreError("what: a text")
        with self._write() as c:
            self._lock(c, tenant)
            case_ = self._case_row(c, tenant, number)
            if case_.state != CASE_OPEN:
                raise Closed("the case is closed already")
            open_ = [self._collect_row(r) for r in c.execute(select(COLLECTIONS).where(
                COLLECTIONS.c.tenant == tenant, COLLECTIONS.c.case_number == number,
                COLLECTIONS.c.state.in_(COLLECT_OPEN)).order_by(COLLECTIONS.c.number))]
            if open_ and said is None:
                raise StoreError("said: the words of a collection's end, where the case holds one in hand")
            for row in open_:
                self._collect_end(c, tenant, row, at, [{"word": "closed"}], who, said, case_.name)
            c.execute(update(CASES).where(CASES.c.tenant == tenant, CASES.c.number == number).values(
                state=CASE_CLOSED, closed=at, closer=who))
            self._case_act(c, tenant, number, who, what, at, "closed")

    @_written
    def case_anew(self, tenant, number, name, at, who, said):
        """ADR-0017 decision 1: a new open case made from the tenant's closed case, with its items (not its notes),
        as an act of its own: one line of the record, said(new number), an act of both cases. Returns the new
        number."""
        _tenant(tenant), _time(at, "at"), _text(who, NAME, "who"), _case_number(number)
        if not _case_name_fits(name):
            raise StoreError("name: a text of 1 to %d bytes, no control character, nothing that reorders what is "
                             "read" % NAME)
        with self._write() as c:
            self._lock(c, tenant)
            old = self._case_row(c, tenant, number)
            if old.state != CASE_CLOSED:
                raise StoreError("a case is made anew only from a closed one")
            new = self._case_put(c, tenant, name, at, who, source=number)
            after = None
            while True:   # the items, in bounded batches (a case holds at most the bounds' sum)
                where = [CASE_ITEMS.c.tenant == tenant, CASE_ITEMS.c.case_number == number]
                if after is not None:
                    where.append(_past([CASE_ITEMS.c.kind, CASE_ITEMS.c.ref], after))
                rows = [dict(r._mapping) for r in c.execute(select(CASE_ITEMS).where(*where).order_by(
                    CASE_ITEMS.c.kind, CASE_ITEMS.c.ref).limit(BATCH))]
                if rows:
                    c.execute(insert(CASE_ITEMS), [dict(r, case_number=new, added=at, adder=who) for r in rows])
                    after = (rows[-1]["kind"], rows[-1]["ref"])
                if len(rows) < BATCH:
                    break
            c.execute(update(CASES).where(CASES.c.tenant == tenant, CASES.c.number == new).values(
                lines=old.lines, findings=old.findings, runs=old.runs, size=old.size))
            entry = self._case_act(c, tenant, new, who, said(new), at, "made from")
            n = old.acts + 1
            c.execute(insert(CASE_ACTS).values(tenant=tenant, case_number=number, n=n, at=at, who=who,
                                               kind="made anew", record_seq=entry["seq"]))
            c.execute(update(CASES).where(CASES.c.tenant == tenant, CASES.c.number == number).values(acts=n))
            return new

    @_written
    def case_exported(self, tenant, number, export, at, who, what, detail, digest, size):
        """ADR-0017 decisions 3, 7: an export of the tenant's case made - its number (the case's exports and one: an
        export made at the same moment as another is a Conflict, nothing written), its line of the record (what: who,
        the case, the counts, the bytes and the manifest's digest - never a line's content), a finding of the server's
        own that says it (CASE_EXPORTED, detail: it leaves by the output where it is on), and its act with the
        manifest's SHA-256 and the archive's bytes, in one write. Returns the record's entry."""
        _tenant(tenant), _time(at, "at"), _text(who, NAME, "who"), _case_number(number), _case_number(export)
        if not isinstance(digest, str) or not SHA256.match(digest):
            raise StoreError("digest: the manifest's SHA-256")
        if isinstance(size, bool) or not isinstance(size, int) or not 0 < size <= BIGGEST:
            raise StoreError("size: the archive's bytes")
        for text in (what, detail):
            if not isinstance(text, str) or not text:
                raise StoreError("what, detail: texts")
        if len(detail.encode("utf-8")) > REASON:
            detail = detail.encode("utf-8")[:REASON - len(CUT)].decode("utf-8", "ignore") + CUT
        with self._write() as c:
            self._lock(c, tenant)
            if self._case_row(c, tenant, number).exports + 1 != export:
                raise Conflict("another export of the case was made at the same moment: nothing of this one was "
                               "written - ask again")
            entry = self._case_act(c, tenant, number, who, what, at, "exported", export=export, digest=digest,
                                   size=size)
            self._finding(c, tenant, CASE_EXPORTED, None, at, detail=detail, alarm=0)
            c.execute(update(CASES).where(CASES.c.tenant == tenant, CASES.c.number == number).values(exports=export))
            return entry

    @_written
    def case_refused(self, tenant, number, at, who, what):
        """ADR-0017 decision 5: an export refused at a bound - its line of the record and its act, in one write: an
        archive is never cut in silence."""
        _tenant(tenant), _time(at, "at"), _text(who, NAME, "who"), _case_number(number)
        if not isinstance(what, str) or not what:
            raise StoreError("what: a text")
        with self._write() as c:
            self._lock(c, tenant)
            self._case_row(c, tenant, number)
            return self._case_act(c, tenant, number, who, what, at, "refused")

    @_guarded
    def case(self, tenant, number):
        """ADR-0017: the tenant's case of that number, or None: not held (a case of another tenant is not held)."""
        _tenant(tenant), _case_number(number)
        with self._read() as c:
            row = c.execute(select(CASES).where(CASES.c.tenant == tenant, CASES.c.number == number)).first()
        return dict(row._mapping) if row is not None else None

    @_guarded
    def cases(self, tenant, before=None, limit=BATCH, state=None):
        """ADR-0017: the tenant's cases, newest first, before the number given (None: from the newest), at most limit;
        of one state where it is given."""
        _tenant(tenant), _limit(limit), _seq(before, "before")
        if state is not None and state not in (CASE_OPEN, CASE_CLOSED):
            raise StoreError("state: %s or %s" % (CASE_OPEN, CASE_CLOSED))
        where = [CASES.c.tenant == tenant]
        if before is not None:
            where.append(CASES.c.number < before)
        if state is not None:
            where.append(CASES.c.state == state)
        with self._read() as c:
            return [dict(r._mapping) for r in c.execute(select(CASES).where(*where).order_by(CASES.c.number.desc())
                                                        .limit(limit))]

    @_guarded
    def case_part(self, tenant, number, part, after=None, limit=BATCH):
        """ADR-0017 decisions 3, 8: one part of the tenant's case, in its order, after the key given (None: from the
        first), at most limit - every read by keys within the tenant: lines (each kept line's row with its bytes and
        its item's added and adder, by seq), findings (each finding's row with its item's, by seq), runs (each run's
        count, made, whole and chain - None: not kept - with the endpoint's name, by its item's ref), notes and acts
        (by n), record (the record's lines of the case's acts, by seq). [] where the tenant holds no such case."""
        _tenant(tenant), _case_number(number), _limit(limit)
        if part not in CASE_PARTS:
            raise StoreError("part: one of %s" % ", ".join(CASE_PARTS))
        if after is not None and part != "runs":
            _seq(after, "after")
        elif after is not None and not (isinstance(after, str) and len(after) <= DIGEST + 1 + WORD):
            raise StoreError("after: an item's ref")
        mine = [CASE_ITEMS.c.tenant == tenant, CASE_ITEMS.c.case_number == number]
        items = (CASE_ITEMS.c.added, CASE_ITEMS.c.adder)
        if part == "lines":
            query = (select(EVENTS, *items).select_from(CASE_ITEMS.join(EVENTS, and_(
                EVENTS.c.tenant == CASE_ITEMS.c.tenant, EVENTS.c.seq == CASE_ITEMS.c.seq)))
                .where(*mine, CASE_ITEMS.c.kind == "line", *([CASE_ITEMS.c.seq > after] if after is not None else []))
                .order_by(CASE_ITEMS.c.seq))
        elif part == "findings":
            query = (select(FINDINGS, *items).select_from(CASE_ITEMS.join(FINDINGS, and_(
                FINDINGS.c.tenant == CASE_ITEMS.c.tenant, FINDINGS.c.seq == CASE_ITEMS.c.seq)))
                .where(*mine, CASE_ITEMS.c.kind == "finding", *([CASE_ITEMS.c.seq > after] if after is not None
                                                                else []))
                .order_by(CASE_ITEMS.c.seq))
        elif part == "runs":
            joined = CASE_ITEMS.join(RUNS, and_(RUNS.c.tenant == CASE_ITEMS.c.tenant,
                                                RUNS.c.endpoint_key == CASE_ITEMS.c.endpoint_key,
                                                RUNS.c.run == CASE_ITEMS.c.run)).outerjoin(RUN_VALUES, and_(
                RUN_VALUES.c.tenant == RUNS.c.tenant, RUN_VALUES.c.endpoint_key == RUNS.c.endpoint_key,
                RUN_VALUES.c.run == RUNS.c.run))
            query = (select(CASE_ITEMS.c.ref, CASE_ITEMS.c.endpoint, RUNS.c.run, RUNS.c.count, RUNS.c.made,
                            RUN_VALUES.c.whole, RUN_VALUES.c.chain, *items).select_from(joined)
                     .where(*mine, CASE_ITEMS.c.kind == "run", *([CASE_ITEMS.c.ref > after] if after is not None
                                                                 else []))
                     .order_by(CASE_ITEMS.c.ref))
        elif part in ("notes", "acts"):
            table = CASE_NOTES if part == "notes" else CASE_ACTS
            query = (select(table).where(table.c.tenant == tenant, table.c.case_number == number,
                                         *([table.c.n > after] if after is not None else [])).order_by(table.c.n))
        else:
            query = (select(RECORD).select_from(CASE_ACTS.join(RECORD, and_(RECORD.c.tenant == CASE_ACTS.c.tenant,
                                                                           RECORD.c.seq == CASE_ACTS.c.record_seq)))
                     .where(CASE_ACTS.c.tenant == tenant, CASE_ACTS.c.case_number == number,
                            *([RECORD.c.seq > after] if after is not None else [])).order_by(RECORD.c.seq))
        with self._read() as c:
            rows = [dict(r._mapping) for r in c.execute(query.limit(limit))]
        for row in rows:
            if part == "lines":
                row["line"] = bytes(row["line"])
        return rows

    # ADR-0021 (P8.1): the collection on request. Every read and write takes the tenant first, from the caller's seat
    # alone (an endpoint's credential, or a session); collected lines are read by their case's page and export alone

    @staticmethod
    def _collect_row(row):
        out = dict(row._mapping)
        out["said"] = json.loads(out["said"])
        out["bounds"] = json.loads(out["bounds"])
        return out

    @staticmethod
    def _endpoint_held(c, tenant, ekey):
        if c.execute(select(ENDPOINTS.c.key).where(ENDPOINTS.c.tenant == tenant,
                                                   ENDPOINTS.c.key == ekey)).first() is None:
            raise Unknown("no endpoint of that name in this tenant")

    @staticmethod
    def _collected_size(c, tenant, number):
        """Decision 5: the bytes of the lines a case's collections hold, beside its kept lines' (CASES.size)."""
        return int(c.execute(select(func.coalesce(func.sum(COLLECTIONS.c.size), 0)).where(
            COLLECTIONS.c.tenant == tenant, COLLECTIONS.c.case_number == number)).scalar() or 0)

    @_guarded
    def collects_said(self, tenant, endpoint):
        """Decisions 10, 14: what the tenant's endpoint last said of collections - {collects, at} - or None: never."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint")
        with self._read() as c:
            row = c.execute(select(COLLECTS_SAID.c.collects, COLLECTS_SAID.c.at).where(
                COLLECTS_SAID.c.tenant == tenant, COLLECTS_SAID.c.endpoint_key == name_key(endpoint))).first()
        return dict(row._mapping) if row is not None else None

    @_written
    def collection_ask(self, tenant, number, endpoint, since, until, at, who, reason, id, said):
        """ADR-0021 decisions 3 to 6, 14: an administrator's asking, in one transaction - the request's row, the reason
        kept as a note of the case (never changed), and its line of the record, said("collection asked", case's name,
        row) - its reason's SHA-256 and length, never its text. The span (since, until: the one written form; at most
        COLLECT_SPAN_HOURS, ending no later than at, beginning no earlier than COLLECT_BACK_DAYS before it) is refused
        as StoreError; past a bound (the case's collections or notes, the endpoint's, the tenant's waiting, the tenant's
        day) it is Bound and nothing is written; a case closed is Closed. The span is turned into places of the
        endpoint's present run between two marks (decision 6). An endpoint whose agent never said it collects, or that
        sent no line, is ended at once in words of its own and nothing waits (decision 14). Returns the row."""
        _tenant(tenant), _time(at, "at"), _text(who, NAME, "who"), _case_number(number), _text(endpoint, NAME,
                                                                                               "endpoint")
        low, high, since, until = self._span(since, until, COLLECT_BACK_DAYS + 1)
        moment = millis(at)
        if high - low > COLLECT_SPAN_HOURS * HOUR or high > moment or low < moment - COLLECT_BACK_DAYS * DAY:
            raise StoreError("the span: at most %d hours, ending no later than the asking, beginning no earlier than "
                             "%d days before it" % (COLLECT_SPAN_HOURS, COLLECT_BACK_DAYS))
        if not reason_fits(reason):
            raise StoreError("reason: %d to %d characters, no control but a tab and a line's end, nothing that "
                             "reorders what is read" % (COLLECT_REASON_LEAST, COLLECT_REASON_MOST))
        if not isinstance(id, str) or not READ_ID.match(id):
            raise StoreError("id: 32 hexadecimal digits")
        ekey = name_key(endpoint)
        digest = hashlib.sha256(reason.encode("utf-8")).hexdigest()
        with self._write() as c:
            self._lock(c, tenant)
            case_ = self._case_row(c, tenant, number)
            if case_.state != CASE_OPEN:
                raise Closed("the case is closed: it takes nothing more")
            self._endpoint_held(c, tenant, ekey)
            counted = select(func.count()).select_from(COLLECTIONS)
            for what, query, most in (
                    ("collections", counted.where(COLLECTIONS.c.tenant == tenant,
                                                  COLLECTIONS.c.case_number == number), COLLECTIONS_MOST),
                    ("waiting of the endpoint", counted.where(COLLECTIONS.c.tenant == tenant,
                                                              COLLECTIONS.c.endpoint_key == ekey,
                                                              COLLECTIONS.c.state.in_(COLLECT_OPEN)),
                     COLLECT_ENDPOINT_MOST),
                    ("waiting of the organisation", counted.where(COLLECTIONS.c.tenant == tenant,
                                                                  COLLECTIONS.c.state.in_(COLLECT_OPEN)),
                     COLLECT_TENANT_MOST)):
                if c.execute(query).scalar_one() >= most:
                    raise Bound(what, most)
            day = c.execute(select(func.count()).select_from(CASE_ACTS).where(
                CASE_ACTS.c.tenant == tenant, CASE_ACTS.c.kind == "collection asked",
                CASE_ACTS.c.at > _instant_text(moment - DAY))).scalar_one()
            if day >= COLLECT_A_DAY:
                raise Bound("asked in 24 hours", COLLECT_A_DAY)
            if case_.notes >= CASE_NOTES_MOST:
                raise Bound("notes", CASE_NOTES_MOST)
            run = c.execute(select(RUNS.c.run, RUNS.c.count, RUN_VALUES.c.chain).select_from(RUNS.outerjoin(
                RUN_VALUES, and_(RUN_VALUES.c.tenant == RUNS.c.tenant, RUN_VALUES.c.endpoint_key == RUNS.c.endpoint_key,
                                 RUN_VALUES.c.run == RUNS.c.run))).where(RUNS.c.tenant == tenant,
                                                                         RUNS.c.endpoint_key == ekey)
                .order_by(RUNS.c.made.desc(), RUNS.c.run.desc()).limit(1)).first()
            row = {"tenant": tenant, "case_number": number, "id": id, "endpoint_key": ekey, "endpoint": endpoint,
                   "asker": who, "asked": at, "since": since, "until": until, "reason_digest": digest,
                   "reason_size": len(reason), "run": None, "snapshot": 0, "snapshot_fold": None, "place_from": None,
                   "place_to": 0, "mark_fold": None, "low_at": None, "high_at": None, "backlog": 0,
                   "ends": moment + COLLECT_BEGIN_HOURS * HOUR, "state": COLLECT_WAITING, "said": "[]", "parts": 0,
                   "stage": 0, "given_from": None, "lines": 0, "size": 0, "backlog_lines": 0, "digests": 0,
                   "before": None, "fold": None, "after": "", "proof": None, "begun": None, "ended": None}
            if run is not None:
                row.update(run=run.run, snapshot=run.count, snapshot_fold=run.chain)
                row.update(self._places(c, tenant, ekey, run, low, high))
            lines, digests, most = COLLECT_LINES_MOST, COLLECT_DIGESTS_MOST, COLLECT_BYTES_MOST
            if row["place_from"] is not None and not row["backlog"]:   # the places are known: no more than them
                lines = min(COLLECT_LINES_MOST, row["place_to"] - row["place_from"])
                digests = min(COLLECT_DIGESTS_MOST, row["place_to"] - row["place_from"])
                most = min(most, lines * COLLECT_PART_BYTES)   # a line longer than a part is cut, never given
            room = CASE_BYTES_MOST - self._case_brings(c, tenant, case_) - PROOF_ROW * (lines + digests)
            if room < 0 or (room == 0 and lines):   # A-14: the case could no longer leave whole
                raise Bound("the case's bytes, with what its collections may bring", CASE_BYTES_MOST)
            row["bounds"] = json.dumps({"lines": lines, "bytes": min(most, room), "digests": digests,
                                        "part_lines": COLLECT_PART_LINES, "part_bytes": COLLECT_PART_BYTES,
                                        "part_digests": COLLECT_PART_DIGESTS}, sort_keys=True)
            row["number"] = (c.execute(select(func.max(COLLECTIONS.c.number)).where(
                COLLECTIONS.c.tenant == tenant, COLLECTIONS.c.case_number == number)).scalar() or 0) + 1
            n = case_.notes + 1
            c.execute(insert(CASE_NOTES).values(tenant=tenant, case_number=number, n=n, at=at, who=who, text=reason,
                                                digest=digest))
            c.execute(update(CASES).where(CASES.c.tenant == tenant, CASES.c.number == number).values(notes=n))
            c.execute(insert(COLLECTIONS).values(**row))
            row["note"] = n
            row = dict(row, said=[], bounds=json.loads(row["bounds"]))
            self._case_act(c, tenant, number, who, said("collection asked", case_.name, row), at, "collection asked")
            took = c.execute(select(COLLECTS_SAID.c.once).where(COLLECTS_SAID.c.tenant == tenant,
                                                                COLLECTS_SAID.c.endpoint_key == ekey)).scalar()
            if not took:   # decision 14: an agent that never said it - said at once, and nothing waits
                row = self._collect_end(c, tenant, row, at, [{"word": "not taking"}], who, said, case_.name)
            elif run is None:
                row = self._collect_end(c, tenant, row, at, [{"word": "no run"}], who, said, case_.name)
            return row

    @staticmethod
    def _case_brings(c, tenant, case_):
        """A-14: the bytes a case's archive may hold - its kept lines', each collection ended with what it holds (its
        lines and its proof's rows), and each in hand with the most its bounds let it bring."""
        brings = case_.size
        for r in c.execute(select(COLLECTIONS.c.state, COLLECTIONS.c.size, COLLECTIONS.c.lines,
                                  COLLECTIONS.c.backlog_lines, COLLECTIONS.c.digests, COLLECTIONS.c.bounds).where(
                COLLECTIONS.c.tenant == tenant, COLLECTIONS.c.case_number == case_.number).limit(COLLECTIONS_MOST)):
            if r.state in COLLECT_OPEN:
                bounds = json.loads(r.bounds)
                brings += bounds["bytes"] + PROOF_ROW * (bounds["lines"] + bounds["digests"])
            else:
                brings += r.size + PROOF_ROW * (r.lines + r.backlog_lines + r.digests)
        return brings

    @staticmethod
    def _places(c, tenant, ekey, run, low, high):
        """Decision 6: the span, by the server's time, turned into places of the run between two marks - the latest
        mark before its start (none, and the run's first line marked: its start), the earliest at or after its
        end (none: the snapshot, and lines not counted when asked are asked too). Where no mark reaches its start (lines
        counted before the twelfth form), the first place is the endpoint's to choose by each line's own time."""
        where = [RUN_MARKS.c.tenant == tenant, RUN_MARKS.c.endpoint_key == ekey, RUN_MARKS.c.run == run.run]
        got = {}
        below = c.execute(select(RUN_MARKS.c.count, RUN_MARKS.c.at).where(*where, RUN_MARKS.c.moment < low)
                          .order_by(RUN_MARKS.c.count.desc()).limit(1)).first()
        first = c.execute(select(RUN_MARKS.c.count).where(*where).order_by(RUN_MARKS.c.count).limit(1)).scalar()
        if below is not None:
            got.update(place_from=below.count, low_at=below.at)
        elif first == 1:
            got.update(place_from=0)
        above = c.execute(select(RUN_MARKS.c.count, RUN_MARKS.c.fold, RUN_MARKS.c.at).where(
            *where, RUN_MARKS.c.moment >= high).order_by(RUN_MARKS.c.count).limit(1)).first()
        if above is not None and above.count <= run.count:
            got.update(place_to=above.count, mark_fold=above.fold, high_at=above.at)
        else:
            got.update(place_to=run.count, mark_fold=run.chain, backlog=1)
        if got.get("place_from") is not None and got["place_from"] > got["place_to"]:
            got["place_from"] = got["place_to"]
        return got

    @_written
    def collection_withdraw(self, tenant, number, collection, at, who, said):
        """Decision 4: a collection in hand withdrawn (not guarded: it weakens nothing), its line of the record in the
        same write; Unknown where the tenant's case holds none of that number, Closed where it has ended."""
        _tenant(tenant), _time(at, "at"), _text(who, NAME, "who"), _case_number(number), _case_number(collection)
        with self._write() as c:
            self._lock(c, tenant)
            case_ = self._case_row(c, tenant, number)
            row = c.execute(select(COLLECTIONS).where(COLLECTIONS.c.tenant == tenant,
                                                      COLLECTIONS.c.case_number == number,
                                                      COLLECTIONS.c.number == collection)).first()
            if row is None:
                raise Unknown("no such collection")
            if row.state not in COLLECT_OPEN:
                raise Closed("the collection has ended")
            return self._collect_end(c, tenant, self._collect_row(row), at, [{"word": "withdrawn"}], who, said,
                                     case_.name, kind="collection withdrawn")

    @_written
    def collection_heard(self, tenant, endpoint, collects, at, said):
        """Decisions 10, 14; A-11, A-12: a beat of the tenant's endpoint said whether it collects (its service's alone).
        Read first: where what it says is what it said and no collection of it is in hand, nothing is written and no
        lock taken. Else kept where it changed (since when), and one in hand past its end ended not answered. A beat
        without it ends nothing (A-12: a road's blink, a service's stop): the timer ends what waits after
        COLLECT_STOP_HOURS without one that says it. Returns the oldest in hand for the beat's answer, or None."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint"), _time(at, "at")
        ekey, collects = name_key(endpoint), 1 if collects else 0
        mine = [COLLECTIONS.c.tenant == tenant, COLLECTIONS.c.endpoint_key == ekey,
                COLLECTIONS.c.state.in_(COLLECT_OPEN)]
        with self._read() as c:
            self._endpoint_held(c, tenant, ekey)
            held = c.execute(select(COLLECTS_SAID.c.collects, COLLECTS_SAID.c.once).where(
                COLLECTS_SAID.c.tenant == tenant, COLLECTS_SAID.c.endpoint_key == ekey)).first()
            waiting = c.execute(select(COLLECTIONS.c.id).where(*mine).limit(1)).first()
        if held is not None and held.collects == collects and (held.once or not collects) and waiting is None:
            return None
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(COLLECTS_SAID.c.collects, COLLECTS_SAID.c.once).where(
                COLLECTS_SAID.c.tenant == tenant, COLLECTS_SAID.c.endpoint_key == ekey)).first()
            if held is None:
                c.execute(insert(COLLECTS_SAID).values(tenant=tenant, endpoint_key=ekey, collects=collects,
                                                       once=collects, at=at, unwritten=0))
            elif held.collects != collects or (collects and not held.once):
                c.execute(update(COLLECTS_SAID).where(COLLECTS_SAID.c.tenant == tenant,
                                                      COLLECTS_SAID.c.endpoint_key == ekey)
                          .values(collects=collects, once=1 if collects else held.once, at=at))
            rows = [self._collect_row(r) for r in c.execute(select(COLLECTIONS).where(*mine).order_by(
                COLLECTIONS.c.asked, COLLECTIONS.c.case_number, COLLECTIONS.c.number).limit(COLLECT_TENANT_MOST))]
            given = None
            for row in rows:
                if row["ends"] < millis(at):
                    self._collect_end(c, tenant, row, at, [{"word": "unanswered"}], None, said,
                                      self._case_name(c, tenant, row))
                elif given is None and collects:
                    given = row
            return given

    @staticmethod
    def _case_name(c, tenant, row):
        return c.execute(select(CASES.c.name).where(CASES.c.tenant == tenant,
                                                    CASES.c.number == row["case_number"])).scalar()

    @_written
    def collection_part(self, tenant, endpoint, id, part, given, at, said):
        """Decisions 7, 11 to 13: one part an endpoint gives (given: judged whole by the API - kind 0 lines counted
        when asked, 1 the digests after them, 2 lines not counted when asked, 3 its end with the endpoint's words;
        place or places, lines, digests, before, said, and the part's digest). Taken only where its id is a request of
        the tenant, made for this endpoint, in hand, before its end, its part the next, in its order and at its places,
        holding a line or a digest (an end aside); A-9: a repeat of the last part taken, the same digest, is answered as
        taken and writes nothing. Anything else is one answer, None, and a finding of the server's own for the
        endpoint - with an alarm, but for a part of its own collection that ended (bounded: COLLECT_STRAY_AN_HOUR an
        hour; past it counted and said by the timer). A-2: the value before is checked against the server's mark at the
        first place, where it holds one. At a bound the lines that fit are taken and the collection is cut, naming the
        bound; the end ends it, judged. Returns {ended} or None."""
        _tenant(tenant), _text(endpoint, NAME, "endpoint"), _time(at, "at")
        ekey, moment = name_key(endpoint), millis(at)
        with self._write() as c:
            self._lock(c, tenant)
            self._endpoint_held(c, tenant, ekey)
            row = c.execute(select(COLLECTIONS).where(COLLECTIONS.c.tenant == tenant, COLLECTIONS.c.id == id)).first() \
                if isinstance(id, str) and READ_ID.match(id) else None
            row = self._collect_row(row) if row is not None else None
            if row is not None and row["endpoint_key"] == ekey and given is not None and part == row["parts"] and (
                    row["last_part"] is not None and row["last_part"] == given.get("digest")):
                return {"ended": row["state"] not in COLLECT_OPEN}   # A-9: a repeat - its answer was lost
            if not self._part_fits(row, ekey, part, given, moment):
                own = row is not None and row["endpoint_key"] == ekey and (
                    row["state"] not in COLLECT_OPEN or row["ends"] < moment)
                self._stray(c, tenant, endpoint, at, alarm=0 if own else 1)
                return None
            case_ = self._case_row(c, tenant, row["case_number"])
            kind, lines, ended = given["kind"], list(given.get("lines", ())), []
            change = {"parts": row["parts"] + 1, "stage": kind, "last_part": given.get("digest")}
            if row["given_from"] is None and given.get("before") is not None:
                change.update(given_from=given["place"], before=given["before"], fold=given["before"])
                held = CHAIN_FIRST if given["place"] == 0 else c.execute(select(RUN_MARKS.c.fold).where(
                    RUN_MARKS.c.tenant == tenant, RUN_MARKS.c.endpoint_key == ekey, RUN_MARKS.c.run == row["run"],
                    RUN_MARKS.c.count == given["place"])).scalar()
                if held is not None and held != given["before"]:   # A-2: the value before against a held mark
                    change["said"] = json.dumps(row["said"] + [{"word": "before"}], sort_keys=True)
            fold = change.get("fold", row["fold"])
            if kind in (0, 2):
                room = {"lines": COLLECT_LINES_MOST - row["lines"] - row["backlog_lines"],
                        "bytes": row["bounds"]["bytes"] - row["size"],
                        "case": CASE_BYTES_MOST - case_.size - self._collected_size(c, tenant, row["case_number"])}
                taken, size = [], 0
                for raw in lines:
                    if len(taken) + 1 > room["lines"]:
                        ended.append({"word": "cut", "bound": "lines"})
                        break
                    if size + len(raw) > min(room["bytes"], room["case"]):
                        ended.append({"word": "cut", "bound": "bytes" if room["bytes"] <= room["case"] else "case"})
                        break
                    taken.append(raw)
                    size += len(raw)
                places = ([given["place"] + i for i in range(len(taken))] if kind == 0 else
                          list(given["places"][:len(taken)]))
                rows = []
                for place, raw in zip(places, taken):
                    read = _line_read(raw)
                    rows.append({"tenant": tenant, "case_number": row["case_number"], "collection": row["number"],
                                 "place": place, "line": raw, "digest": event.digest(raw), "engine_time": read[0],
                                 "kind": read[1], "counted": 1 if kind == 0 else 0})
                    if kind == 0:
                        fold = chain_value(fold, folded_digest(raw))
                if rows:
                    c.execute(insert(COLLECTED), rows)
                if kind == 0:
                    change.update(lines=row["lines"] + len(rows), fold=fold)
                else:
                    change.update(backlog_lines=row["backlog_lines"] + len(rows),
                                  backlog_last=places[-1] if places else row["backlog_last"])
                change["size"] = row["size"] + size
            elif kind == 1:
                for d in given["digests"]:
                    fold = chain_value(fold, d)
                change.update(digests=row["digests"] + len(given["digests"]), fold=fold,
                              after=row["after"] + "".join(d + "\n" for d in given["digests"]))
            if row["begun"] is None:
                change.update(begun=at, ends=moment + COLLECT_GIVE_HOURS * HOUR, state=COLLECT_GIVING)
            c.execute(update(COLLECTIONS).where(COLLECTIONS.c.tenant == tenant,
                                                COLLECTIONS.c.case_number == row["case_number"],
                                                COLLECTIONS.c.number == row["number"]).values(**change))
            row.update(change)
            if "said" in change:
                row["said"] = json.loads(change["said"])
            if row["parts"] == 1:
                self._case_act(c, tenant, row["case_number"], row["asker"], said("collection answered", case_.name,
                                                                                 row), at, "collection answered")
            if ended or kind == 3:
                said_ = list(given.get("said", [])) + ended
                if kind == 3 and row["given_from"] is None and not row["backlog_lines"] and not said_:
                    said_.append({"word": "nothing"})   # A-9: an end that gives nothing and says nothing
                judged = not any(w["word"] in COLLECT_STOPPED for w in said_ if w["word"] != "cut")
                if judged:
                    said_ = self._judged(c, tenant, row, said_) + said_
                self._collect_end(c, tenant, row, at, said_, None, said, case_.name, judged=judged)
                return {"ended": True}
            return {"ended": False}

    @staticmethod
    def _part_fits(row, ekey, part, given, moment):
        """Decision 12, A-9: a part of a request of this endpoint, in hand, before its end, the next, in its order and
        at its places, holding a line or a digest (an end may hold none), within its bounds - else not taken."""
        if row is None or row["endpoint_key"] != ekey or row["state"] not in COLLECT_OPEN or row["ends"] < moment:
            return False
        if part != row["parts"] + 1 or given is None or given["kind"] < row["stage"]:
            return False
        kind = given["kind"]
        if any(not isinstance(raw, bytes) or b"\n" in raw for raw in given.get("lines", ())):
            return False   # ADR-0022 A-19: a line holding a line feed would break the archive's file of lines
        if kind == 2:   # A-9: after the last place taken of them, and none before the places asked
            places = given["places"]
            return bool(row["backlog"]) and bool(places) and places[0] >= row["place_to"] and (
                row["backlog_last"] is None or places[0] > row["backlog_last"])
        if kind == 3 and given.get("place") is None:   # its end alone, with the endpoint's words
            return True
        if kind in (0, 1) and not (given.get("lines") if kind == 0 else given.get("digests")):
            return False   # A-9: a part with no line and no digest that is not an end
        if row["given_from"] is None:
            if given.get("before") is None:
                return False
            least = row["place_from"] if row["place_from"] is not None else 0
            if not least <= given["place"] <= row["place_to"]:
                return False
            start = given["place"]
        else:
            start = row["given_from"] + row["lines"] + row["digests"]
            if kind == 3 or given["place"] != start or (kind == 0 and row["digests"]):
                return False
        size = len(given.get("lines", ())) if kind == 0 else len(given.get("digests", ()))
        if start + size > row["place_to"]:
            return False
        return kind != 1 or row["digests"] + size <= COLLECT_DIGESTS_MOST

    def _stray(self, c, tenant, endpoint, at, alarm=1):
        """Decision 12, A-9: an answer to no request of this endpoint held now - a finding of the server's own, with an
        alarm (an id not held, or another endpoint's), without one (a part of this endpoint's own collection that ended
        at the server); at most COLLECT_STRAY_AN_HOUR of them an hour; past it counted, said by the timer (strays_due)
        or by the next written, whichever is first."""
        ekey = name_key(endpoint)
        where = and_(COLLECTS_SAID.c.tenant == tenant, COLLECTS_SAID.c.endpoint_key == ekey)
        if c.execute(select(COLLECTS_SAID.c.endpoint_key).where(where)).first() is None:
            c.execute(insert(COLLECTS_SAID).values(tenant=tenant, endpoint_key=ekey, collects=0, once=0, at=at,
                                                   unwritten=0))
        held = c.execute(select(func.count()).select_from(FINDINGS).where(
            FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key == ekey, FINDINGS.c.kind == COLLECT_STRAY,
            FINDINGS.c.moment > millis(at) - HOUR)).scalar_one()
        if held >= COLLECT_STRAY_AN_HOUR:
            c.execute(update(COLLECTS_SAID).where(where).values(unwritten=COLLECTS_SAID.c.unwritten + 1))
            return
        count = c.execute(select(COLLECTS_SAID.c.unwritten).where(where)).scalar() or 0
        detail = ("a part of a collection of this endpoint's that ended at the server: taken by none" if not alarm else
                  "a part of a collection answered no request of this endpoint held now: taken by none")
        if count:
            detail = "%d answers to no request were not written before this one, past %d in an hour; %s" % (
                count, COLLECT_STRAY_AN_HOUR, detail)
            c.execute(update(COLLECTS_SAID).where(where).values(unwritten=0))
        self._finding(c, tenant, COLLECT_STRAY, endpoint, at, detail=detail, alarm=alarm)

    def _judged(self, c, tenant, row, said_):
        """Decisions 7, 13; A-4, A-6: what is judged of lines given - the proof's own word aside - from the lines read
        in bounded batches: each line's prev against the line before it of its engine's run, the engine's holes, a
        silence of the engine's heartbeat past two of its beats - between two, at either edge of the span, or none in
        it at all - each alarm line the server holds of this run at the places given, by its place, among them (a word
        of its own wherever that check was not made, and why); and the server's own gap findings of the endpoint in
        the span. Words, each of its own."""
        out, after = [], None
        heads, beats, prevs, holes, silences, kept, times = {}, {}, 0, 0, [], {}, []
        mine = [COLLECTED.c.tenant == tenant, COLLECTED.c.case_number == row["case_number"],
                COLLECTED.c.collection == row["number"], COLLECTED.c.counted == 1]
        longest = BEAT
        while True:
            got = list(c.execute(select(COLLECTED.c.place, COLLECTED.c.line, COLLECTED.c.digest).where(
                *mine, *([COLLECTED.c.place > after] if after is not None else [])).order_by(COLLECTED.c.place)
                .limit(BATCH)))
            for r in got:
                kept[r.place] = r.digest
                try:
                    obj = json.loads(bytes(r.line).decode("ascii"))
                except (UnicodeDecodeError, ValueError, RecursionError):
                    obj = None
                if not isinstance(obj, dict) or not isinstance(obj.get("watch"), dict):
                    continue
                key = (str(obj["watch"].get("host")), str(obj["watch"].get("run")))
                prev = obj.get(event.PREV)
                if key in heads and isinstance(prev, str) and prev != heads[key]:
                    prevs += 1
                heads[key] = r.digest
                if obj.get("kind") == "hole":
                    holes += 1
                time_ = obj.get("time")
                if obj.get("kind") == "heartbeat" and isinstance(time_, str) and TIME_FORM.match(time_) and (
                        event.instant(time_)):
                    beat = obj["watch"].get("beat")
                    beat = beat if isinstance(beat, (int, float)) and not isinstance(beat, bool) and beat > 0 else BEAT
                    longest = max(longest, beat)
                    if key in beats and millis(time_) - millis(beats[key]) > 2 * beat * 1000:
                        silences.append((beats[key], time_))
                    beats[key] = time_
                    times.append(time_)
            if len(got) < BATCH:
                break
            after = got[-1].place
        since, until = row["since"], row["until"]
        if not times:   # A-6: none in the span at all
            silences.insert(0, (since, until))
        else:
            first, last = min(times), max(times)
            if millis(first) - millis(since) > 2 * longest * 1000:
                silences.insert(0, (since, first))
            if millis(until) - millis(last) > 2 * longest * 1000:
                silences.append((last, until))
        if prevs:
            out.append({"word": "prev", "count": prevs})
        if holes:
            out.append({"word": "holes", "count": holes})
        if silences:
            out.append({"word": "silence", "count": len(silences), "from": silences[0][0], "to": silences[0][1]})
        gaps = c.execute(select(func.count()).select_from(FINDINGS).where(
            FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key == row["endpoint_key"], FINDINGS.c.kind == GAP,
            FINDINGS.c.moment >= millis(since), FINDINGS.c.moment <= millis(until))).scalar_one()
        if gaps:
            out.append({"word": "gaps", "count": gaps})
        why = []   # A-4: wherever the check of the held alarm lines was not made, why
        if row["place_from"] is not None and (row["given_from"] != row["place_from"] or row["lines"] != (
                row["place_to"] - row["place_from"])):
            why.append("places")
        if row["place_from"] is None:   # ADR-0022 A-20 (G-5): the clock chose the places - the span outside them unread
            why.append("clock")
        if any(w["word"] == "cut" for w in said_):
            why.append("cut")
        first_mark = c.execute(select(RUN_MARKS.c.count).where(
            RUN_MARKS.c.tenant == tenant, RUN_MARKS.c.endpoint_key == row["endpoint_key"],
            RUN_MARKS.c.run == row["run"]).order_by(RUN_MARKS.c.count).limit(1)).scalar() if row["run"] else None
        if first_mark != 1:
            why.append("before places")
        if row["given_from"] is not None and row["lines"]:
            low, high = row["given_from"], row["given_from"] + row["lines"]
            alarms = list(c.execute(select(EVENT_PLACES.c.place, EVENTS.c.digest).select_from(EVENT_PLACES.join(
                EVENTS, and_(EVENTS.c.tenant == EVENT_PLACES.c.tenant, EVENTS.c.seq == EVENT_PLACES.c.seq))).where(
                EVENT_PLACES.c.tenant == tenant, EVENT_PLACES.c.endpoint_key == row["endpoint_key"],
                EVENT_PLACES.c.run == row["run"], EVENT_PLACES.c.place >= low, EVENT_PLACES.c.place < high,
                EVENTS.c.alarm == 1).limit(COLLECT_LINES_MOST + 1)))
            missing = sum(1 for place, digest in alarms if kept.get(place) != digest)
            if missing:
                out.append({"word": "alarm missing", "count": missing})
        elif "places" not in why:
            why.append("no lines")
        if why:
            out.append({"word": "alarms unchecked", "why": why})
        return out

    def _collect_end(self, c, tenant, row, at, said_, who, said, name, kind="collection ended", judged=False):
        """Decision 13, A-2, A-10: a collection ended with one state - given whole, given in part, not given - its
        words each of its own, never empty, and its proof by the one rule (verify.proof_word); its line of the record
        (counts and digests, never a line's content) in the same write. Where the server holds the places, given whole
        is the first place asked given first and every place of the span given as a line; anything less is given in
        part, with a word naming the places given as digests alone or not given; `empty` only where the server's own
        places say so, or the endpoint's clock where it chose them. Returns the row as ended."""
        words_ = [dict(w) for w in row["said"]] + [dict(w) for w in said_]
        places = row["place_from"] is not None
        if places and row["place_from"] != row["place_to"]:   # A-2: the endpoint says no empty where places are held
            words_ = [w for w in words_ if w["word"] != "empty"]
        if judged and not places and not any(w["word"] == "clock" for w in words_):
            words_.append({"word": "clock"})
        if row["backlog_lines"]:
            words_.append({"word": "backlog", "count": row["backlog_lines"]})
        span = row["place_to"] - row["place_from"] if places else None
        if places and judged and (row["given_from"] != row["place_from"] or row["lines"] != span):
            words_.append({"word": "places", "digests": row["digests"],
                           "not_given": max(0, span - row["lines"] - row["digests"])})
        if places and judged and span == 0 and not any(w["word"] == "empty" for w in words_):
            words_.append({"word": "empty", "before": None, "after": None})
        proof = verify.proof_word([w["word"] for w in words_] + ([] if judged else ["unanswered"]),
                                  row["given_from"], row["lines"] + row["digests"], row["place_to"], row["fold"],
                                  row["mark_fold"])
        if judged and proof == NOT_PROVED and row["given_from"] is not None and not any(
                w["word"] in ("digests",) + verify.PROOF_STOPS for w in words_):
            words_.append({"word": "digests"})
        if proof == NOT_AGREE and not any(w["word"] in verify.PROOF_DISAGREES for w in words_):
            words_.append({"word": "fold"})
        stopped = any(w["word"] in COLLECT_STOPPED for w in words_) or any(w["word"] == "places" for w in words_)
        given = row["lines"] + row["backlog_lines"]
        state = (COLLECT_NONE if not given and (stopped or not judged) and not (places and span == 0 and judged)
                 else COLLECT_PART if stopped else COLLECT_WHOLE)
        if not words_ and state != COLLECT_WHOLE:
            words_.append({"word": "nothing"})
        if not judged and not any(w["word"] == "alarms unchecked" for w in words_):   # ADR-0022 A-17, A-20 (G-5):
            words_.append({"word": "alarms unchecked", "why": ["stopped"]})   # a stopped one's alarm lines unchecked
        change = {"state": state, "said": json.dumps(words_, sort_keys=True), "proof": proof, "ended": at}
        c.execute(update(COLLECTIONS).where(COLLECTIONS.c.tenant == tenant,
                                            COLLECTIONS.c.case_number == row["case_number"],
                                            COLLECTIONS.c.number == row["number"]).values(**change))
        row = dict(row, **change)
        row["said"] = words_
        self._case_act(c, tenant, row["case_number"], who or row["asker"], said(kind, name, row), at, kind)
        return row

    @_written
    def collections_due(self, tenant, at, said):
        """Decision 5, the server's timer's: each of the tenant's collections in hand past its end (not begun within
        COLLECT_BEGIN_HOURS, or begun and not ended within COLLECT_GIVE_HOURS) ended as not answered; A-12: each of an
        endpoint that said collects and has not said it for COLLECT_STOP_HOURS ended with that word; A-9: an endpoint's
        answers to no request counted past the hour's bound said, once its hour has room. At most BATCH of each at a
        call. Returns how many collections were ended."""
        _tenant(tenant), _time(at, "at")
        moment = millis(at)
        with self._write() as c:
            self._lock(c, tenant)
            rows = [self._collect_row(r) for r in c.execute(select(COLLECTIONS).where(
                COLLECTIONS.c.tenant == tenant, COLLECTIONS.c.state.in_(COLLECT_OPEN),
                COLLECTIONS.c.ends < moment).order_by(COLLECTIONS.c.ends).limit(BATCH))]
            for row in rows:
                self._collect_end(c, tenant, row, at, [{"word": "unanswered"}], None, said,
                                  self._case_name(c, tenant, row))
            stopped = list(c.execute(select(COLLECTS_SAID.c.endpoint_key).where(
                COLLECTS_SAID.c.tenant == tenant, COLLECTS_SAID.c.collects == 0, COLLECTS_SAID.c.once == 1,
                COLLECTS_SAID.c.at < _instant_text(moment - COLLECT_STOP_HOURS * HOUR)).limit(BATCH)).scalars())
            ended = len(rows)
            for ekey in stopped:
                for row in [self._collect_row(r) for r in c.execute(select(COLLECTIONS).where(
                        COLLECTIONS.c.tenant == tenant, COLLECTIONS.c.endpoint_key == ekey,
                        COLLECTIONS.c.state.in_(COLLECT_OPEN)).limit(COLLECT_TENANT_MOST))]:
                    self._collect_end(c, tenant, row, at, [{"word": "stopped taking"}], None, said,
                                      self._case_name(c, tenant, row))
                    ended += 1
            for r in list(c.execute(select(COLLECTS_SAID.c.endpoint_key).where(
                    COLLECTS_SAID.c.tenant == tenant, COLLECTS_SAID.c.unwritten > 0).limit(BATCH))):
                name = c.execute(select(ENDPOINTS.c.name).where(ENDPOINTS.c.tenant == tenant,
                                                                ENDPOINTS.c.key == r.endpoint_key)).scalar()
                held = c.execute(select(func.count()).select_from(FINDINGS).where(
                    FINDINGS.c.tenant == tenant, FINDINGS.c.endpoint_key == r.endpoint_key,
                    FINDINGS.c.kind == COLLECT_STRAY, FINDINGS.c.moment > moment - HOUR)).scalar_one()
                where = and_(COLLECTS_SAID.c.tenant == tenant, COLLECTS_SAID.c.endpoint_key == r.endpoint_key)
                count = c.execute(select(COLLECTS_SAID.c.unwritten).where(where)).scalar() or 0
                if name is not None and held < COLLECT_STRAY_AN_HOUR and count:
                    self._finding(c, tenant, UNWRITTEN, name, at, detail=(
                        "%d answers to no request of this endpoint were not written, past %d in an hour" % (
                            count, COLLECT_STRAY_AN_HOUR)), alarm=1)
                    c.execute(update(COLLECTS_SAID).where(where).values(unwritten=0))
            return ended

    @_guarded
    def collections(self, tenant, number):
        """Decision 1: the tenant's case's collections, each its request, state, words, counts and proof (never a
        line) - at most COLLECTIONS_MOST; [] where the tenant holds no such case."""
        _tenant(tenant), _case_number(number)
        with self._read() as c:
            return [self._collect_row(r) for r in c.execute(select(COLLECTIONS).where(
                COLLECTIONS.c.tenant == tenant, COLLECTIONS.c.case_number == number).order_by(COLLECTIONS.c.number)
                .limit(COLLECTIONS_MOST))]

    @_guarded
    def collections_counted(self, tenant, numbers):
        """ADR-0020 decision 6 (cases), ADR-0021 decision 2: of each of the tenant's cases named, its collections'
        numbers, states and counts - never a line, nor a word of what was not given. {case: [...]}."""
        _tenant(tenant)
        numbers = [_case_number(n) for n in numbers][:BATCH_MOST]
        out = {n: [] for n in numbers}
        with self._read() as c:
            for chunk in _chunks(numbers):
                for r in c.execute(select(COLLECTIONS.c.case_number, COLLECTIONS.c.number, COLLECTIONS.c.state,
                                          COLLECTIONS.c.lines, COLLECTIONS.c.backlog_lines, COLLECTIONS.c.size,
                                          COLLECTIONS.c.proof, COLLECTIONS.c.said).where(
                        COLLECTIONS.c.tenant == tenant, COLLECTIONS.c.case_number.in_(chunk))
                                   .order_by(COLLECTIONS.c.case_number, COLLECTIONS.c.number)):
                    out[r.case_number].append({"number": r.number, "state": r.state, "lines": r.lines,
                                               "not_counted": r.backlog_lines, "bytes": r.size, "proof": r.proof,
                                               # ADR-0022 A-17: beside the proof, why the alarm lines were not checked
                                               # ([] checked; None in hand, not yet judged)
                                               "alarms_unchecked": (unchecked_of(json.loads(r.said)) or []) if (
                                                   r.state not in COLLECT_OPEN) else None})
        return out

    @_guarded
    def collected(self, tenant, number, collection, after=None, limit=BATCH):
        """Decisions 2, 18: a collection's lines, by place, after the place given, at most limit - each {place, line
        (its bytes as given), digest, engine_time, kind, counted}; [] where the tenant's case holds none."""
        _tenant(tenant), _case_number(number), _case_number(collection), _limit(limit), _seq(after, "after")
        with self._read() as c:
            rows = [dict(r._mapping) for r in c.execute(select(
                COLLECTED.c.place, COLLECTED.c.line, COLLECTED.c.digest, COLLECTED.c.engine_time, COLLECTED.c.kind,
                COLLECTED.c.counted).where(COLLECTED.c.tenant == tenant, COLLECTED.c.case_number == number,
                                           COLLECTED.c.collection == collection,
                                           *([COLLECTED.c.place > after] if after is not None else []))
                .order_by(COLLECTED.c.place).limit(limit))]
        for row in rows:
            row["line"] = bytes(row["line"])
        return rows

    # accounts (ADR-0003 decision 4)

    @_written
    def account_add(self, tenant, name, role, kdf, salt, digest, at, entry, alone=False):
        """A new account of the tenant: its name (unique on its digest), its one role (ROLES), its password's kdf,
        salt and digest (never the password); entry (who, what) is added to the tenant's administrators' record
        with it, all or nothing. A name the tenant holds already is refused, unchanged. alone (C-10): made only where
        the tenant holds no account, judged in this transaction."""
        _tenant(tenant), _text(name, NAME, "name"), _secret(kdf, salt, digest), _time(at, "at")
        if role not in ROLES:
            raise StoreError("role: one of %s" % ", ".join(ROLES))
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            if alone and c.execute(select(ACCOUNTS.c.key).where(ACCOUNTS.c.tenant == tenant).limit(1)).first():
                raise Stands("it holds an account already: a first administrator is made only where none is held; "
                             "nothing was changed")   # ADR-0023 C-10: judged in its making's transaction
            if c.execute(select(ACCOUNTS.c.key).where(ACCOUNTS.c.tenant == tenant,
                                                      ACCOUNTS.c.key == name_key(name))).first() is not None:
                raise StoreError("an account of that name is held in this tenant already; nothing was changed")
            c.execute(insert(ACCOUNTS).values(tenant=tenant, key=name_key(name), name=name, role=role, kdf=kdf,
                                              salt=salt, digest=digest, made=at, maker=who))
            self._record_entry(c, tenant, who, what, at)

    @_guarded
    def account(self, tenant, name):
        """The tenant's account of exactly that name, with its kdf, salt and digest (what a sign-in checks), or
        None."""
        _tenant(tenant), _text(name, NAME, "name")
        with self._read() as c:
            row = c.execute(select(ACCOUNTS.c.tenant, ACCOUNTS.c.name, ACCOUNTS.c.role, ACCOUNTS.c.kdf,
                                   ACCOUNTS.c.salt, ACCOUNTS.c.digest, ACCOUNTS.c.made, ACCOUNTS.c.maker,
                                   ACCOUNTS.c.factor_key, ACCOUNTS.c.factor_pending, ACCOUNTS.c.factor_pending_at)
                            .where(ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.key == name_key(name))).first()
        return dict(row._mapping) if row is not None else None

    def _account_where(self, tenant, name):
        _tenant(tenant), _text(name, NAME, "name")
        return and_(ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.key == name_key(name))

    @_written
    def factor_begin(self, tenant, name, key, at):
        """ADR-0008 decision 6: a key shown to the tenant's account, sealed (A-5), waiting for a code before it
        counts."""
        where = self._account_where(tenant, name)
        with self._write() as c:
            self._lock(c, tenant)
            _factor_begin(c, ACCOUNTS, where, key, at)

    @_written
    def factor_off(self, tenant, name, at, entry):
        """A-2: the tenant's account's second factor taken away (by itself, guarded; by an administrator; by the
        server's own command), with entry in its record. Returns whether one was on."""
        where = self._account_where(tenant, name)
        _time(at, "at")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            was = _factor_off(c, ACCOUNTS, where)
            self._glass_taken(c, tenant, name_key(name))   # ADR-0022 A-2: the mark goes with the factor
            self._break_glass_held(c, tenant)   # ADR-0022 decision 11: never the last way in, in the same write
            self._record_entry(c, tenant, who, what, at)
        return was

    @_written
    def factor_pending_clear(self, tenant, before):
        """A-5, the server's timer's: the tenant's keys made before before and not confirmed, cleared. Returns how
        many."""
        _tenant(tenant), _time(before, "before")
        with self._write() as c:
            self._lock(c, tenant)
            return c.execute(update(ACCOUNTS).where(ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.factor_pending.is_not(None),
                                                    ACCOUNTS.c.factor_pending_at < before)
                             .values(factor_pending=None, factor_pending_at=None)).rowcount

    @_written
    def factor_confirm(self, tenant, name, step, spare, at, entry):
        """Decision 6: the tenant's account's waiting key confirmed by a code of step - it counts from now, with
        the spare codes' digests - and entry in the record."""
        where = self._account_where(tenant, name)
        _time(at, "at")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            _factor_confirm(c, ACCOUNTS, where, step, spare, at)
            self._record_entry(c, tenant, who, what, at)

    @_written
    def factor_use(self, tenant, name, step=None, spare=None):
        """Decision 6: a code of the tenant's account taken - of the time step given, only after the last taken;
        or a spare code's digest, once. Returns whether it was taken."""
        where = self._account_where(tenant, name)
        with self._write() as c:
            self._lock(c, tenant)
            return _factor_use(c, ACCOUNTS, where, step, spare)

    @_guarded
    def accounts(self, tenant, after=None, limit=BATCH):
        """The tenant's accounts by name, {name, role, made, maker, factor}, after the name given, at most limit: no
        salt, no digest and no key - factor, whether a second factor is on (ADR-0029 AI-2), as operators gives it."""
        _tenant(tenant), _limit(limit)
        where = _by_name(ACCOUNTS, [ACCOUNTS.c.tenant == tenant], after)
        with self._read() as c:
            rows = c.execute(select(ACCOUNTS.c.name, ACCOUNTS.c.role, ACCOUNTS.c.made, ACCOUNTS.c.maker,
                                    ACCOUNTS.c.factor_key)
                             .where(*where).order_by(ACCOUNTS.c.name, ACCOUNTS.c.key).limit(limit))
            return [{"name": r.name, "role": r.role, "made": r.made, "maker": r.maker,
                     "factor": r.factor_key is not None} for r in rows]

    # sessions (ADR-0003 decision 4 and B-10): rows, named by the digest of a cookie's random value

    @_written
    def session_add(self, tenant, digest, account, form, at, used_since, made_since, pending=False, checked=None,
                    subject=None, bind=None, role=None, line=None, glass=None):
        """A session of the tenant's account, named by the digest of its cookie's value (never the value), with
        the value every request of it that changes anything carries (form); made and used at the time given. In
        the same step the account's ended sessions - used before used_since or made before made_since - are swept,
        and of the rest the oldest are ended until it holds SESSIONS_MOST. ADR-0024 A-6: a sign-in rests on what it
        checked - checked, the digest its password was checked against; subject, the (iss, sub) its provider vouched
        for - read again here under the organisation's lock: where the account is not held, or what was checked no
        longer stands (the password changed; the account removed and its name made again; its tie to that provider
        not the one), Unknown, and nothing is written. Amendment B: with either, whether that way of signing in is still
        allowed to the account is read again too (B-3: _way_still); and what the provider's sign-in writes on the
        account is written here, after what it rests on is read, or not at all (B-1) - bind, a first sign-in's, which
        has no tie yet: (the entry of its binding, the provider's name the account waits under, the words of an
        alarm); Amendment C-1: that it still waits, kept under that name, is read again first (_waits), Unknown where
        it does not; then the tie made now, NotBound where it is bound already or the subject is another's. role, (the
        role of its claims, (who, what(the role before))): its role set with that entry where it changes, BreakGlass
        as ADR-0022 decision 11 rules. Amendment C-2: the alarm of a first binding of an account that was an
        administrator's - D-7: or is one now, by the role of that same write - and line, the entry of the sign-in
        itself, are of this same write, so that a sign-in stands whole or is not there; D-6: by a password too, and
        glass, the words of a break-glass sign-in, are its entry and its alarm (SSO_LOCAL), written here where this
        write reads single sign-on as on. Returns, with checked or subject, {sso: whether single sign-on is on, role:
        the account's role before}."""
        _tenant(tenant), _hex(digest, "digest"), _text(account, NAME, "account"), _text(form, WORD, "form")
        _time(at, "at"), _time(used_since, "used_since"), _time(made_since, "made_since")
        if checked is not None:
            _hex(checked, "checked")
        if subject is not None:
            iss, sub = subject
            _text(iss, REASON, "iss"), _text(sub, SUB_MOST, "sub")
        elif bind is not None or role is not None:
            raise StoreError("bind, role: a sign-in's through the provider, of its subject alone")
        if line is not None and checked is None and subject is None:
            raise StoreError("line: a sign-in's, of what it checked")
        if glass is not None:
            if checked is None:
                raise StoreError("glass: a sign-in's by a password alone")
            _text(glass, REASON, "glass")
        if bind is not None:
            bound, named, alarm = bind
            _text(named, NAME, "named"), _text(alarm, REASON, "alarm")
        if role is not None and role[0] not in ROLES:
            raise StoreError("role: one of %s" % ", ".join(ROLES))
        akey, got = name_key(account), None
        mine = and_(SESSIONS.c.tenant == tenant, SESSIONS.c.account_key == akey)
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(ACCOUNTS.c.key, ACCOUNTS.c.digest, ACCOUNTS.c.role).where(
                ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.key == akey)).first()
            if held is None:
                raise Unknown("no account of that name in this tenant")
            if checked is not None and not hmac.compare_digest(str(held.digest), checked):
                raise Unknown("what the sign-in rested on no longer stands: its password changed since it was checked")
            if bind is not None:
                self._waits(c, tenant, akey, named)
            elif subject is not None:
                self._tied(c, tenant, akey, subject)
            if checked is not None or subject is not None:
                got = {"sso": self._way_still(c, tenant, account, pending, iss=iss if subject is not None else None),
                       "role": held.role}
            if bind is not None:
                self._bound_now(c, tenant, akey, iss, sub, at)
                self._record_entry(c, tenant, *_entry(bound), at)
            if role is not None and role[0] != held.role:
                self._role_put(c, tenant, akey, role[0])
                self._break_glass_held(c, tenant)
                self._record_entry(c, tenant, *_entry((role[1][0], role[1][1](held.role))), at)
            if bind is not None and "administrator" in (held.role, role[0] if role is not None else None):
                self._finding(c, tenant, SSO_BOUND, None, at, detail=alarm, alarm=1)   # ADR-0022 A-8, ADR-0024 D-7
            if glass is not None and got["sso"]:   # ADR-0022 decision 11, ADR-0024 D-6
                self._record_entry(c, tenant, *_entry((account, glass)), at)
                self._finding(c, tenant, SSO_LOCAL, None, at, detail=glass, alarm=1)
            if line is not None:
                self._record_entry(c, tenant, *_entry(line), at)
            c.execute(delete(SESSIONS).where(mine, or_(SESSIONS.c.used < used_since, SESSIONS.c.made < made_since)))
            c.execute(insert(SESSIONS).values(tenant=tenant, digest=digest, account_key=akey, account=account,
                                              form=form, made=at, used=at, pending=1 if pending else 0))
            kept = list(c.execute(select(SESSIONS.c.digest).where(mine).order_by(SESSIONS.c.made.desc(),
                                                                                  SESSIONS.c.digest)).scalars())
            for old in kept[SESSIONS_MOST:]:
                c.execute(delete(SESSIONS).where(SESSIONS.c.tenant == tenant, SESSIONS.c.digest == old))
        return got

    @staticmethod
    def _tied(c, tenant, akey, subject):
        """ADR-0024 A-6, B-1: the account's tie to that subject of the provider read again in an act's own write -
        Unknown where it does not stand."""
        tie = c.execute(select(ACCOUNT_WAYS.c.way, ACCOUNT_WAYS.c.subject_key).where(
            ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.account_key == akey)).first()
        if tie is None or tie.way != "provider" or tie.subject_key != subject_of(*subject):
            raise Unknown("what the sign-in rested on no longer stands: its tie to that provider")

    @staticmethod
    def _waits(c, tenant, akey, named):
        """ADR-0024 C-1: what a first sign-in rests on, which has no tie yet, read again in its act's own write - the
        account still comes by the provider and is kept under that provider's name; Unknown where it is not: removed and
        its name made again, for another person of the provider or as a local one. Returns whether it is bound to no
        one still (bound to one by another first sign-in at once is told apart: NotBound, in _bound_now)."""
        held = c.execute(select(ACCOUNT_WAYS.c.way, ACCOUNT_WAYS.c.provider_key, ACCOUNT_WAYS.c.subject_key).where(
            ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.account_key == akey)).first()
        if held is None or held.way != "provider" or held.provider_key != digest_of(named):
            raise Unknown("what the sign-in rested on no longer stands: no account waits under that provider's name")
        return held.subject_key is None

    def _way_still(self, c, tenant, account, pending, iss=None):
        """ADR-0024 B-3 (Q-32), in the write that makes a session, or makes it whole (its code given), under the
        organisation's lock: whether that way of signing in is still allowed to the account. By the provider (iss): its
        single sign-on is on, with that issuer. By its password: the account does not come by the provider, and while
        single sign-on is on it passes the one test of break-glass (ADR-0022 A-2). By either, a session made whole -
        not pending its code - only where no second factor is asked of it: none is on, and it is no break-glass sign-in
        while single sign-on is on. Else Unknown, and the write is undone. Returns whether single sign-on is on."""
        row = c.execute(select(SSO.c.enabled, SSO.c.issuer).where(SSO.c.tenant == tenant)).first()
        on = bool(row is not None and row.enabled)
        if iss is not None:
            allowed = on and row.issuer == iss
        else:
            allowed = self._way_of(c, tenant, name_key(account)) != "provider" and (
                not on or self._break_glass_count(c, tenant, account) == 1)
        factor = c.execute(select(ACCOUNTS.c.factor_key).where(
            ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.key == name_key(account))).scalar() is not None
        if not allowed or (not pending and (factor or (on and iss is None))):
            raise Unknown("what the sign-in rested on no longer stands: that way of signing in is no longer allowed")
        return on

    @_guarded
    def session(self, tenant, digest):
        """The tenant's session of that digest, {account, role, form, made, used, pending, factor}, with its
        account's role now and whether its second factor is on; None where there is none, or its account is not
        there."""
        _tenant(tenant), _hex(digest, "digest")
        query = (select(SESSIONS.c.account, ACCOUNTS.c.role, SESSIONS.c.form, SESSIONS.c.made, SESSIONS.c.used,
                        SESSIONS.c.pending, ACCOUNTS.c.factor_key, ACCOUNT_WAYS.c.way)
                 .select_from(SESSIONS.join(ACCOUNTS, and_(ACCOUNTS.c.tenant == SESSIONS.c.tenant,
                                                           ACCOUNTS.c.key == SESSIONS.c.account_key))
                              .outerjoin(ACCOUNT_WAYS, and_(ACCOUNT_WAYS.c.tenant == SESSIONS.c.tenant,
                                                            ACCOUNT_WAYS.c.account_key == SESSIONS.c.account_key)))
                 .where(SESSIONS.c.tenant == tenant, SESSIONS.c.digest == digest))
        with self._read() as c:
            row = c.execute(query).first()
        if row is None:
            return None
        out = dict(row._mapping)
        out["factor"] = out.pop("factor_key") is not None
        out["way"] = out["way"] or "local"   # ADR-0022: a session of an account that comes by the provider is its
        return out

    @_written
    def session_used(self, tenant, digest, at, confirm=False, anew=None, line=None):
        """Mark the tenant's session of that digest used at the time given. confirm: its code was given - it is
        pending no more, and named anew by the digest anew (A-3), only where it was pending, and only where its way of
        signing in is still allowed to its account, read again in this write (ADR-0024 B-3); line (D-6), the entry of
        the sign-in its code ends, is of this same write. Unknown where there is none, or that no longer stands."""
        _tenant(tenant), _hex(digest, "digest"), _time(at, "at")
        if line is not None and not confirm:
            raise StoreError("line: a sign-in's, of the write that makes its session whole")
        where = [SESSIONS.c.tenant == tenant, SESSIONS.c.digest == digest]
        values = {"used": at}
        if confirm:
            values.update(pending=0, digest=_hex(anew, "anew"))
            where.append(SESSIONS.c.pending == 1)
        with self._write() as c:
            self._lock(c, tenant)
            if confirm:
                whose = c.execute(select(SESSIONS.c.account, SESSIONS.c.account_key).where(*where)).first()
                if whose is None:
                    raise Unknown("no such session in this tenant")
                tie = c.execute(select(ACCOUNT_WAYS.c.way, ACCOUNT_WAYS.c.iss).where(
                    ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.account_key == whose.account_key)).first()
                self._way_still(c, tenant, whose.account, True,
                                iss=(tie.iss or "") if tie is not None and tie.way == "provider" else None)
            done = c.execute(update(SESSIONS).where(*where).values(**values))
            if done.rowcount != 1:
                raise Unknown("no such session in this tenant")
            if line is not None:
                self._record_entry(c, tenant, *_entry(line), at)

    @_written
    def session_end(self, tenant, digest):
        """End the tenant's session of that digest; returns how many ended (0 or 1)."""
        _tenant(tenant), _hex(digest, "digest")
        with self._write() as c:
            self._lock(c, tenant)
            return c.execute(delete(SESSIONS).where(SESSIONS.c.tenant == tenant,
                                                    SESSIONS.c.digest == digest)).rowcount

    # ADR-0022: single sign-on - its setting, the role table, the allowance, the accounts' ways, starts and marks

    @staticmethod
    def _break_glass_count(c, tenant, name=None):
        """Decision 11, Amendment A-2: the one test of break-glass - marked, of the role administrator, with a
        confirmed second factor - the organisation's accounts that pass it counted (name: that account alone)."""
        where = _break_glass_where(tenant)
        if name is not None:
            where.append(ACCOUNTS.c.key == name_key(name))
        return c.execute(select(func.count()).select_from(ACCOUNT_WAYS.join(ACCOUNTS, and_(
            ACCOUNTS.c.tenant == ACCOUNT_WAYS.c.tenant, ACCOUNTS.c.key == ACCOUNT_WAYS.c.account_key))).where(
            *where)).scalar_one()

    @_guarded
    def account_break_glass(self, tenant, name):
        """Amendment A-2: whether the tenant's account passes the one test the store counts break-glass by - one read,
        whatever is found (an account not there does not)."""
        _tenant(tenant)
        if not isinstance(name, str) or not 0 < len(name.encode("utf-8", "surrogatepass")) <= NAME:
            return False
        with self._read() as c:
            return self._break_glass_count(c, tenant, name) == 1

    @staticmethod
    def _glass_taken(c, tenant, akey):
        """Amendment A-2: a break-glass mark taken in the write that takes its account's second factor or its role."""
        c.execute(delete(ACCOUNT_WAYS).where(ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.account_key == akey,
                                             ACCOUNT_WAYS.c.way == "break-glass"))

    @staticmethod
    def _sso_on(c, tenant):
        row = c.execute(select(SSO.c.enabled).where(SSO.c.tenant == tenant)).first()
        return bool(row and row.enabled)

    def _break_glass_held(self, c, tenant):
        """Decision 11, read in the act's own write after its change: while single sign-on is on, at least one
        break-glass administrator; else BreakGlass, and the write is undone whole."""
        if self._sso_on(c, tenant) and self._break_glass_count(c, tenant) < 1:
            raise BreakGlass("single sign-on is on and this would leave no break-glass administrator; nothing was "
                             "changed")

    @_guarded
    def sso(self, tenant):
        """Decisions 2, 3, 4: the organisation's single sign-on - its row, the secret as it is held (sealed) - with its
        role table (roles: [(value, role)], by value) and the break-glass administrators counted; None where none was
        ever set."""
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(SSO).where(SSO.c.tenant == tenant)).first()
            if row is None:
                return None
            out = dict(row._mapping)
            out["roles"] = [(r.value, r.role) for r in c.execute(
                select(SSO_ROLES.c.value, SSO_ROLES.c.role).where(SSO_ROLES.c.tenant == tenant)
                .order_by(SSO_ROLES.c.value, SSO_ROLES.c.key).limit(BATCH))]
            out["break_glass"] = self._break_glass_count(c, tenant)
        return out

    @_guarded
    def sso_lead(self, tenant):
        """Decision 5, the sign-in's Continue: the authorization address confirmed where the tenant's single sign-on is
        on, else None - one read, whatever is found (NO_TENANT answers None by the same read)."""
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(SSO.c.enabled, SSO.c.authorization).where(SSO.c.tenant == tenant)).first()
        return row.authorization if row is not None and row.enabled else None

    @_written
    def sso_set(self, tenant, settings, at, entry, alarm=None, keep=None):
        """Decisions 2, 3, 4, 11: the organisation's single sign-on set by its administrator, with entry in its record
        (which never holds the secret), in one write. settings: issuer, client_id, secret (sealed; None keeps the one
        held), trust, name_claim, group_claim, scopes, enabled, found (the addresses a person confirmed: authorization,
        token, keys, iss_sent, auth; None keeps those held), roles ([(value, role)]; None keeps the table). Refused,
        nothing written: a first setting with no secret or no addresses confirmed; a change of the issuer, the trust
        or an address the server calls with no secret (SecretNeeded); turning on with no addresses confirmed since a
        copy's arrival, or with no break-glass administrator (BreakGlass). Amendment A-13: every change that can change
        who gets in - turning it on, the issuer, the client's id, the trust, the confirmed addresses, the name claim,
        the roles claim, each row of the role table added, changed or taken out - is a finding with an alarm
        (SSO_CHANGED), its words alarm(changes) of {"on", "issuer", "changed": [...], "roles": (added, changed,
        taken out)}. A-10: turning it on ends every session of the organisation but keep (the one that did it);
        turning it off or changing its issuer ends every session a provider made."""
        _tenant(tenant), _time(at, "at")
        who, what = _entry(entry)
        given = _sso_settings(settings)
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(SSO).where(SSO.c.tenant == tenant)).first()
            found = given["found"]
            if held is None and (given["secret"] is None or found is None):
                raise StoreError("single sign-on is first set with its secret and the addresses confirmed")
            addresses = (found["authorization"], found["token"], found["keys"]) if found is not None else (
                held.authorization, held.token, held.keys)
            if held is not None and given["secret"] is None and (given["issuer"], given["trust"], addresses) != (
                    held.issuer, held.trust, (held.authorization, held.token, held.keys)):
                raise SecretNeeded("a change of the issuer, the trust or an address the server calls, with no secret")
            confirmed = at if found is not None else held.confirmed
            if given["enabled"] and confirmed is None:
                raise StoreError("the addresses are confirmed anew before single sign-on is turned on again")
            values = {"issuer": given["issuer"], "client_id": given["client_id"], "trust": given["trust"],
                      "name_claim": given["name_claim"], "group_claim": given["group_claim"],
                      "scopes": given["scopes"], "enabled": 1 if given["enabled"] else 0, "set_at": at, "set_by": who,
                      "confirmed": confirmed}
            if found is not None:
                values.update(authorization=found["authorization"], token=found["token"], keys=found["keys"],
                              iss_sent=1 if found["iss_sent"] else 0, auth=found["auth"], differs=None)
            if given["secret"] is not None:
                values.update(secret=given["secret"], secret_at=at)
            was_on = held is not None and bool(held.enabled)
            turned_on = given["enabled"] and not was_on
            values["on_since"] = at if turned_on else (held.on_since if given["enabled"] else None)
            if held is None:
                c.execute(insert(SSO).values(**dict({"tenant": tenant, "checked": None, "differs": None,
                                                      "check_word": None, "check_failures": 0}, **values)))
            else:
                c.execute(update(SSO).where(SSO.c.tenant == tenant).values(**values))
            roles_before = {r.value: r.role for r in c.execute(select(SSO_ROLES.c.value, SSO_ROLES.c.role).where(
                SSO_ROLES.c.tenant == tenant).limit(BATCH))}
            roles = (set(), set(), set())
            if given["roles"] is not None:
                after = dict(given["roles"])
                roles = ({v for v in after if v not in roles_before},
                         {v for v in after if v in roles_before and roles_before[v] != after[v]},
                         {v for v in roles_before if v not in after})
                c.execute(delete(SSO_ROLES).where(SSO_ROLES.c.tenant == tenant))
                for value, role in given["roles"]:
                    c.execute(insert(SSO_ROLES).values(tenant=tenant, key=digest_of(value), value=value, role=role))
            self._break_glass_held(c, tenant)
            self._record_entry(c, tenant, who, what, at)
            issuer_before = held.issuer if held is not None and held.issuer != given["issuer"] else None
            changed = [] if held is None else [k for k, v in (
                ("client id", given["client_id"] != held.client_id), ("trust", given["trust"] != held.trust),
                ("addresses", found is not None and (found["authorization"], found["token"], found["keys"]) != (
                    held.authorization, held.token, held.keys)),
                ("name claim", given["name_claim"] != held.name_claim),
                ("roles claim", given["group_claim"] != held.group_claim)) if v]
            if turned_on:   # A-10: every session of the organisation but the one that did it
                c.execute(delete(SESSIONS).where(SESSIONS.c.tenant == tenant, *(
                    [SESSIONS.c.digest != keep] if keep is not None else [])))
            elif was_on and (not given["enabled"] or issuer_before is not None):   # every session a provider made
                self._provider_sessions_end(c, tenant)
            turned_off = was_on and not given["enabled"]   # ADR-0023 A-21 (G-2): a change of who gets in too
            if alarm is not None and (turned_on or turned_off or issuer_before is not None or changed or any(roles)):
                self._finding(c, tenant, SSO_CHANGED, None, at, detail=_cut(alarm(
                    {"on": turned_on, "off": turned_off, "issuer": issuer_before, "changed": changed,
                     "roles": tuple(sorted(r) for r in roles)})), alarm=1)
        return self.sso(tenant)

    @staticmethod
    def _provider_sessions_end(c, tenant):
        """A-10: every session of the tenant's accounts that come by the provider, ended (and their fresh marks)."""
        provider_keys = select(ACCOUNT_WAYS.c.account_key).where(ACCOUNT_WAYS.c.tenant == tenant,
                                                                  ACCOUNT_WAYS.c.way == "provider")
        c.execute(delete(SESSIONS).where(SESSIONS.c.tenant == tenant, SESSIONS.c.account_key.in_(provider_keys)))
        c.execute(delete(SSO_FRESH).where(SSO_FRESH.c.tenant == tenant, SSO_FRESH.c.session.not_in(
            select(SESSIONS.c.digest).where(SESSIONS.c.tenant == tenant))))

    @_written
    def sso_off(self, tenant, at, entry, detail):
        """Amendment A-10, the server's own command (`raqib2 server sso-off`): the organisation's single sign-on
        turned off, every session a provider made ended, a line of its record (entry) and a finding with an alarm
        (detail) - in one write. Returns whether it was on."""
        _tenant(tenant), _time(at, "at"), _text(detail, REASON, "detail")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(SSO.c.enabled).where(SSO.c.tenant == tenant)).first()
            was = held is not None and bool(held.enabled)
            if held is not None:
                c.execute(update(SSO).where(SSO.c.tenant == tenant).values(enabled=0, on_since=None))
            self._provider_sessions_end(c, tenant)
            self._record_entry(c, tenant, who, what, at)
            self._finding(c, tenant, SSO_CHANGED, None, at, detail=detail, alarm=1)
            return was

    @_written
    def account_unbind(self, tenant, name, at, entry):
        """Amendment A-10: an account that comes by the provider unbound from its subject - after an issuer's change it
        stays bound to the old one and is refused until this - with entry in the record, its sessions ended. Returns
        whether it was bound."""
        _tenant(tenant), _text(name, NAME, "name"), _time(at, "at")
        who, what = _entry(entry)
        akey = name_key(name)
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(ACCOUNT_WAYS.c.way, ACCOUNT_WAYS.c.subject_key).where(
                ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.account_key == akey)).first()
            if held is None or held.way != "provider":
                raise Unknown("no account that comes by the provider of that name in this tenant")
            c.execute(update(ACCOUNT_WAYS).where(ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.account_key == akey)
                      .values(iss=None, sub=None, subject_key=None, bound=None))
            c.execute(delete(SESSIONS).where(SESSIONS.c.tenant == tenant, SESSIONS.c.account_key == akey))
            self._record_entry(c, tenant, who, what, at)
            return held.subject_key is not None

    @_written
    def sso_checked(self, tenant, at, differs):
        """Decision 4, the timer's daily fetch: when it was fetched, and what it found changed (None: nothing) - an
        address changed is not taken; where it newly differs, a finding with an alarm (SSO_CHANGED) says so. Returns
        whether a finding was written."""
        _tenant(tenant), _time(at, "at")
        if differs is not None:
            _text(differs, REASON, "differs")
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(SSO.c.differs, SSO.c.check_failures).where(SSO.c.tenant == tenant)).first()
            if held is None:
                return False
            c.execute(update(SSO).where(SSO.c.tenant == tenant).values(
                checked=at, differs=differs, check_word=CHECK_TAKEN if differs is None else differs, check_failures=0))
            if held.check_failures:   # A-11: a fetch that succeeds after failures is recorded
                self._record_entry(c, tenant, SSO_CHECK_WHO, CHECK_AGAIN % held.check_failures, at)
            if differs is not None and differs != held.differs:
                self._finding(c, tenant, SSO_CHANGED, None, at, detail=differs, alarm=1)
                return True
        return False

    @_written
    def sso_check_failed(self, tenant, at, said, alarm):
        """Amendment A-11 (rule 4): the daily fetch failed - a line of the organisation's own record (said: the fixed
        words of its kind, never a body); SSO_CHECK_ALARM failures in a row are a finding with an alarm (alarm: its
        words) of its own kind (SSO_SILENT, Amendment B-2), once, until a fetch succeeds. Returns the failures in a
        row."""
        _tenant(tenant), _time(at, "at"), _text(said, REASON, "said"), _text(alarm, REASON, "alarm")
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(SSO.c.check_failures).where(SSO.c.tenant == tenant)).first()
            if held is None:
                return 0
            failures = (held.check_failures or 0) + 1
            c.execute(update(SSO).where(SSO.c.tenant == tenant).values(checked=at, check_word=said,
                                                                        check_failures=failures))
            self._record_entry(c, tenant, SSO_CHECK_WHO, said, at)
            if failures == SSO_CHECK_ALARM:   # Amendment B-2 (Q-9): a silence is a finding of a kind of its own
                self._finding(c, tenant, SSO_SILENT, None, at, detail=alarm, alarm=1)
            return failures

    @_guarded
    def sso_private(self, tenant):
        """Decision 7: whether the provider's operator allowed a private network's address for this customer's
        provider."""
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(SSO_PRIVATE.c.allowed).where(SSO_PRIVATE.c.tenant == tenant)).first()
        return bool(row and row.allowed)

    @_written
    def sso_private_set(self, tenant, allowed, at, entry):
        """Decision 7: the provider's operator's word for this customer's provider, with entry in its record."""
        _tenant(tenant), _time(at, "at")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            values = {"allowed": 1 if allowed else 0, "at": at, "by": who}
            if c.execute(select(SSO_PRIVATE.c.tenant).where(SSO_PRIVATE.c.tenant == tenant)).first() is None:
                c.execute(insert(SSO_PRIVATE).values(tenant=tenant, **values))
            else:
                c.execute(update(SSO_PRIVATE).where(SSO_PRIVATE.c.tenant == tenant).values(**values))
            self._record_entry(c, tenant, who, what, at)

    @_guarded
    def account_way(self, tenant, name):
        """Decisions 11, 12: the tenant's account's way - {way, provider_name, iss, sub, bound} - local where it has
        no row (and where the account is not there)."""
        _tenant(tenant), _text(name, NAME, "name")
        with self._read() as c:
            row = c.execute(select(ACCOUNT_WAYS.c.way, ACCOUNT_WAYS.c.provider_name, ACCOUNT_WAYS.c.iss,
                                   ACCOUNT_WAYS.c.sub, ACCOUNT_WAYS.c.bound).where(
                ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.account_key == name_key(name))).first()
        if row is None:
            return {"way": "local", "provider_name": None, "iss": None, "sub": None, "bound": None}
        return dict(row._mapping)

    @_guarded
    def account_ways(self, tenant, names):
        """The ways of the tenant's accounts named (at most IN_MOST): {name: {way, provider_name, bound}}; an account
        with no row is not in it (local)."""
        _tenant(tenant)
        names = list(names)[:IN_MOST]
        keys = {name_key(n): n for n in names if isinstance(n, str)}
        if not keys:
            return {}
        with self._read() as c:
            rows = c.execute(select(ACCOUNT_WAYS.c.account_key, ACCOUNT_WAYS.c.way, ACCOUNT_WAYS.c.provider_name,
                                    ACCOUNT_WAYS.c.bound).where(ACCOUNT_WAYS.c.tenant == tenant,
                                                                ACCOUNT_WAYS.c.account_key.in_(list(keys))))
            return {keys[r.account_key]: {"way": r.way, "provider_name": r.provider_name, "bound": r.bound}
                    for r in rows}

    @_written
    def account_add_provider(self, tenant, name, role, provider_name, kdf, salt, digest, at, entry):
        """Decision 12: an account that comes by the provider, made first by an administrator - its name, its role,
        and the provider's name for the person (which may hold @, one account of it in the tenant) - its password a
        digest no one knows; entry in the record; all or nothing."""
        _tenant(tenant), _text(name, NAME, "name"), _text(provider_name, NAME, "provider_name")
        _secret(kdf, salt, digest), _time(at, "at")
        if role not in ROLES:
            raise StoreError("role: one of %s" % ", ".join(ROLES))
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            if c.execute(select(ACCOUNTS.c.key).where(ACCOUNTS.c.tenant == tenant,
                                                      ACCOUNTS.c.key == name_key(name))).first() is not None:
                raise StoreError("an account of that name is held in this tenant already; nothing was changed")
            if c.execute(select(ACCOUNT_WAYS.c.account_key).where(
                    ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.provider_key == digest_of(provider_name))
                    ).first() is not None:
                raise StoreError("an account of that provider's name is held in this tenant already; nothing was "
                                 "changed")
            c.execute(insert(ACCOUNTS).values(tenant=tenant, key=name_key(name), name=name, role=role, kdf=kdf,
                                              salt=salt, digest=digest, made=at, maker=who))
            c.execute(insert(ACCOUNT_WAYS).values(tenant=tenant, account_key=name_key(name), way="provider",
                                                  provider_name=provider_name, provider_key=digest_of(provider_name),
                                                  iss=None, sub=None, subject_key=None, bound=None))
            self._record_entry(c, tenant, who, what, at)

    @_written
    def account_way_set(self, tenant, name, way, at, entry):
        """Decision 11: a local account marked break-glass, or the mark taken away - in one write with the count: a
        break-glass account is an administrator with a confirmed second factor, at most BREAK_GLASS_MOST, and while
        single sign-on is on the last is never taken away (BreakGlass). An account that comes by the provider is
        neither. Returns whether it changed."""
        _tenant(tenant), _text(name, NAME, "name"), _time(at, "at")
        if way not in ("local", "break-glass"):
            raise StoreError("way: local or break-glass")
        who, what = _entry(entry)
        akey = name_key(name)
        with self._write() as c:
            self._lock(c, tenant)
            account = c.execute(select(ACCOUNTS.c.role, ACCOUNTS.c.factor_key).where(
                ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.key == akey)).first()
            if account is None:
                raise Unknown("no account of that name in this tenant")
            held = c.execute(select(ACCOUNT_WAYS.c.way).where(ACCOUNT_WAYS.c.tenant == tenant,
                                                               ACCOUNT_WAYS.c.account_key == akey)).first()
            if held is not None and held.way == "provider":
                raise StoreError("an account that comes by the provider has no password: it is never break-glass")
            before = held.way if held is not None else "local"
            if before == way:
                return False
            if way == "break-glass":
                if account.role != "administrator" or account.factor_key is None:
                    raise StoreError("a break-glass account is an administrator with a confirmed second factor")
                if c.execute(select(func.count()).select_from(ACCOUNT_WAYS).where(
                        ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.way == "break-glass")).scalar_one() >= (
                        BREAK_GLASS_MOST):
                    raise BreakGlass("at most %d break-glass accounts; nothing was changed" % BREAK_GLASS_MOST)
                c.execute(insert(ACCOUNT_WAYS).values(tenant=tenant, account_key=akey, way="break-glass",
                                                      provider_name=None, provider_key=None, iss=None, sub=None,
                                                      subject_key=None, bound=None))
            else:
                c.execute(delete(ACCOUNT_WAYS).where(ACCOUNT_WAYS.c.tenant == tenant,
                                                     ACCOUNT_WAYS.c.account_key == akey))
            self._break_glass_held(c, tenant)
            self._record_entry(c, tenant, who, what, at)
            return True

    @_written
    def account_role_set(self, tenant, name, role, at, entry, by_hand=False, subject=None):
        """Decision 13: the store's first change of an account's role - one write, with entry in the record; a role
        lowered that would leave no break-glass administrator while single sign-on is on is refused (BreakGlass).
        Returns the role before (None: the same, nothing written). ADR-0024 decisions 3, 8 - by_hand, an
        administrator's act of the accounts page: the account read under the lock; one that comes by the provider is
        refused (ByProvider), and a role lowered that would leave the organisation no administrator that holds a
        password (LastAdministrator, A-4), nothing written; else in the one write every session of the account ended,
        and entry's
        line, entry being (who, what(the role before, the sessions ended)). Amendment B-1 - subject, the (iss, sub) a
        fresh sign-in's claims are of: the account's tie to it read again here before anything is written; Unknown where
        it does not stand; C-3: entry then (who, what(the role before)), the role this write found."""
        _tenant(tenant), _text(name, NAME, "name"), _time(at, "at")
        if role not in ROLES:
            raise StoreError("role: one of %s" % ", ".join(ROLES))
        who, what = _entry_said(entry) if by_hand or subject is not None else _entry(entry)
        akey = name_key(name)
        with self._write() as c:
            self._lock(c, tenant)
            held = c.execute(select(ACCOUNTS.c.role).where(ACCOUNTS.c.tenant == tenant,
                                                           ACCOUNTS.c.key == akey)).first()
            if held is None:
                raise Unknown("no account of that name in this tenant")
            if by_hand and self._way_of(c, tenant, akey) == "provider":
                raise ByProvider("an account that comes by the provider takes its role at its sign-in; nothing was "
                                 "changed")
            if subject is not None:
                self._tied(c, tenant, akey, subject)
            if held.role == role:
                return None
            self._role_put(c, tenant, akey, role)
            if by_hand:
                self._administrator_held(c, tenant)
            self._break_glass_held(c, tenant)
            if by_hand:
                what = what(held.role, self._sessions_gone(c, tenant, akey))
            elif subject is not None:
                what = what(held.role)
            self._record_entry(c, tenant, who, what, at)
            return held.role

    def _role_put(self, c, tenant, akey, role):
        """ADR-0022 decision 13: an account's role written in its act's own write - A-2: a break-glass mark goes with
        the administrator's role. What must still be left is judged by the act after it."""
        c.execute(update(ACCOUNTS).where(ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.key == akey).values(role=role))
        if role != "administrator":
            self._glass_taken(c, tenant, akey)

    @staticmethod
    def _way_of(c, tenant, akey):
        """ADR-0024: an account's way, read in its act's own write - local where it has no row."""
        row = c.execute(select(ACCOUNT_WAYS.c.way).where(ACCOUNT_WAYS.c.tenant == tenant,
                                                         ACCOUNT_WAYS.c.account_key == akey)).first()
        return row.way if row is not None else "local"

    @staticmethod
    def _administrator_held(c, tenant):
        """ADR-0024 decisions 3, 4, read in the act's own write after its change: at least one account of the
        administrator's role - Amendment A-4: one that holds a password, its way local or break-glass (no row of
        ACCOUNT_WAYS, or a row not of the provider), since administrators of the provider alone, single sign-on off,
        would let no one sign in; else LastAdministrator, and the write is undone whole."""
        ways = ACCOUNTS.outerjoin(ACCOUNT_WAYS, and_(ACCOUNT_WAYS.c.tenant == ACCOUNTS.c.tenant,
                                                     ACCOUNT_WAYS.c.account_key == ACCOUNTS.c.key))
        if c.execute(select(func.count()).select_from(ways).where(
                ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.role == "administrator",
                or_(ACCOUNT_WAYS.c.way.is_(None), ACCOUNT_WAYS.c.way != "provider"))).scalar_one() < 1:
            raise LastAdministrator("this would leave the organisation no administrator that holds a password; nothing "
                                    "was changed")

    @staticmethod
    def _sessions_gone(c, tenant, akey, kept=None):
        """ADR-0024 decisions 2, 3, 5: every session of the account ended (but kept, the one that asked), in the act's
        own write - and with them their fresh marks and the fresh starts that wait for them (ADR-0022 decision 15),
        each by its session, as sessions_end does. Returns how many sessions ended."""
        mine = [SESSIONS.c.tenant == tenant, SESSIONS.c.account_key == akey]
        if kept is not None:
            mine.append(SESSIONS.c.digest != kept)
        c.execute(delete(SSO_FRESH).where(SSO_FRESH.c.tenant == tenant, SSO_FRESH.c.session.in_(
            select(SESSIONS.c.digest).where(*mine))))
        c.execute(delete(SSO_PENDING).where(SSO_PENDING.c.tenant == tenant, SSO_PENDING.c.session.in_(
            select(SESSIONS.c.digest).where(*mine))))
        return c.execute(delete(SESSIONS).where(*mine)).rowcount

    @_written
    def account_password_set(self, tenant, name, kdf, salt, digest, kept, at, entry):
        """ADR-0024 decision 2: the tenant's account's own password changed - in one write its new salt, its digest
        and how it was made (never the password), every other session of the account ended (kept, the session that
        asked, stays), and entry's line, entry being (who, what(the sessions ended)), which names the account and
        never a password. The account read under the lock: Unknown where it is not held; ByProvider where it comes by
        the provider (it holds no password anyone knows). Returns how many sessions ended."""
        _tenant(tenant), _text(name, NAME, "name"), _secret(kdf, salt, digest), _hex(kept, "kept"), _time(at, "at")
        who, what = _entry_said(entry)
        akey = name_key(name)
        with self._write() as c:
            self._lock(c, tenant)
            if c.execute(select(ACCOUNTS.c.key).where(ACCOUNTS.c.tenant == tenant,
                                                      ACCOUNTS.c.key == akey)).first() is None:
                raise Unknown("no account of that name in this tenant")
            if self._way_of(c, tenant, akey) == "provider":
                raise ByProvider("an account that comes by the provider holds no password anyone knows; nothing was "
                                 "changed")
            c.execute(update(ACCOUNTS).where(ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.key == akey)
                      .values(kdf=kdf, salt=salt, digest=digest))
            ended = self._sessions_gone(c, tenant, akey, kept=kept)
            self._record_entry(c, tenant, who, what(ended), at)
            return ended

    @_written
    def account_remove(self, tenant, name, at, entry, reading=True):
        """ADR-0024 decisions 4 to 8: the tenant's account removed, in one write under the organisation's lock, all or
        none - its sessions ended (with their fresh marks and starts); its row, which holds its salt, its digest, its
        second factor and its spare codes; its way, its break-glass mark and its tie to the provider (ACCOUNT_WAYS);
        the enrolment tokens it made and that are not used up, withdrawn; the reading tokens it made and that are live,
        ended (by the administrator, READ_ENDED) where reading, else left live and counted; and entry's line, entry
        being (who, what(said)). Never removed nor rewritten: the record's lines, and the name where it stands as text
        (who made a case, a note, an export, a token, an account). The account read under the lock: Unknown where it
        is not held; LastAdministrator where none of the administrator's role that holds a password would be left
        (A-4); BreakGlass where single
        sign-on is on and no break-glass administrator would be left - nothing written. Returns said: {role, way,
        sessions, enrolment, reading, reading_live}; what is given said with ended beside it, Amendment A-7: [(name,
        id)] of each reading token it ended."""
        _tenant(tenant), _text(name, NAME, "name"), _time(at, "at")
        who, what = _entry_said(entry)
        akey = name_key(name)
        with self._write() as c:
            self._lock(c, tenant)
            row = c.execute(select(ACCOUNTS.c.name, ACCOUNTS.c.role).where(ACCOUNTS.c.tenant == tenant,
                                                                           ACCOUNTS.c.key == akey)).first()
            if row is None:
                raise Unknown("no account of that name in this tenant")
            said = {"role": row.role, "way": self._way_of(c, tenant, akey)}
            said["sessions"] = self._sessions_gone(c, tenant, akey)
            c.execute(delete(ACCOUNT_WAYS).where(ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.account_key == akey))
            c.execute(delete(ACCOUNTS).where(ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.key == akey))
            self._administrator_held(c, tenant)
            self._break_glass_held(c, tenant)
            said["enrolment"] = c.execute(update(TOKENS).where(
                TOKENS.c.tenant == tenant, TOKENS.c.maker == row.name, self._good(at)).values(withdrawn=at)).rowcount
            live = and_(READ_TOKENS.c.tenant == tenant, READ_TOKENS.c.maker == row.name, READ_TOKENS.c.ended.is_(None),
                        READ_TOKENS.c.ends > at)
            ended = []
            if reading:   # Amendment A-7: each named in the line, by the name and id its page shows, never its value
                ended = [(r.name, r.id) for r in c.execute(select(READ_TOKENS.c.name, READ_TOKENS.c.id).where(
                    live).order_by(READ_TOKENS.c.name, READ_TOKENS.c.id))]
                said["reading"] = c.execute(update(READ_TOKENS).where(live).values(
                    ended=at, ender=who, end_how=READ_ENDED)).rowcount
                said["reading_live"] = 0
            else:
                said["reading"] = 0
                said["reading_live"] = c.execute(select(func.count()).select_from(READ_TOKENS).where(
                    live)).scalar_one()
            self._record_entry(c, tenant, who, what(dict(said, ended=ended)), at)
            return said

    @_guarded
    def account_by_subject(self, tenant, iss, sub):
        """Decision 12: the name of the tenant's account bound to iss and sub, or None."""
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(ACCOUNTS.c.name).select_from(ACCOUNT_WAYS.join(ACCOUNTS, and_(
                ACCOUNTS.c.tenant == ACCOUNT_WAYS.c.tenant, ACCOUNTS.c.key == ACCOUNT_WAYS.c.account_key))).where(
                ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.subject_key == subject_of(iss, sub),
                ACCOUNT_WAYS.c.way == "provider").limit(1)).first()
        return row.name if row is not None else None

    @_guarded
    def account_by_provider_name(self, tenant, provider_name):
        """Decision 12: the tenant's account that comes by the provider under that provider's name - {name, iss,
        sub} - or None."""
        _tenant(tenant)
        if not isinstance(provider_name, str):
            return None
        with self._read() as c:
            row = c.execute(select(ACCOUNTS.c.name, ACCOUNT_WAYS.c.iss, ACCOUNT_WAYS.c.sub).select_from(
                ACCOUNT_WAYS.join(ACCOUNTS, and_(ACCOUNTS.c.tenant == ACCOUNT_WAYS.c.tenant,
                                                 ACCOUNTS.c.key == ACCOUNT_WAYS.c.account_key))).where(
                ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.provider_key == digest_of(provider_name),
                ACCOUNT_WAYS.c.way == "provider").limit(1)).first()
        return dict(row._mapping) if row is not None else None

    @_written
    def account_bind(self, tenant, name, iss, sub, at, entry):
        """Decision 12: at its first sign-in through the provider, the account bound to iss and sub for good, with
        entry in the record - refused where it is bound already, or another account holds that subject. ADR-0024 B-1:
        the console's own first binding is written in its session's making (session_add's bind), by the same rule."""
        _tenant(tenant), _text(name, NAME, "name"), _text(iss, REASON, "iss"), _text(sub, SUB_MOST, "sub")
        _time(at, "at")
        who, what = _entry(entry)
        akey = name_key(name)
        with self._write() as c:
            self._lock(c, tenant)
            self._bound_now(c, tenant, akey, iss, sub, at)
            self._record_entry(c, tenant, who, what, at)

    @staticmethod
    def _bound_now(c, tenant, akey, iss, sub, at):
        """Decision 12: the account bound to iss and sub in its act's own write; Unknown where it is no account that
        comes by the provider, NotBound where it is bound already, or another account holds that subject."""
        held = c.execute(select(ACCOUNT_WAYS.c.way, ACCOUNT_WAYS.c.subject_key).where(
            ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.account_key == akey)).first()
        if held is None or held.way != "provider":
            raise Unknown("not an account that comes by the provider")
        if held.subject_key is not None:
            raise NotBound("the account is bound already")
        if c.execute(select(ACCOUNT_WAYS.c.account_key).where(
                ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.subject_key == subject_of(iss, sub))).first():
            raise NotBound("another account is bound to that subject")
        c.execute(update(ACCOUNT_WAYS).where(ACCOUNT_WAYS.c.tenant == tenant, ACCOUNT_WAYS.c.account_key == akey)
                  .values(iss=iss, sub=sub, subject_key=subject_of(iss, sub), bound=at))

    @_written
    def sessions_end(self, tenant, name, at=None, entry=None, subject=None, first=None):
        """Decisions 13, 14: every session of the tenant's account ended at once - with entry in the record where one
        is given. Returns how many ended. ADR-0024 B-1 - subject, the (iss, sub) whose claims give no role: the
        account's tie to it read again here first; C-1 - first, a first sign-in's, which has no tie yet: the provider's
        name the account waits under, read again so (_waits), bound to no one still; Unknown where it does not stand
        and nothing written."""
        _tenant(tenant), _text(name, NAME, "name")
        if entry is not None:
            _time(at, "at")
            who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            if first is not None:
                if not self._waits(c, tenant, name_key(name), first):
                    raise Unknown("what the sign-in rested on no longer stands: its account is bound now")
            elif subject is not None:
                self._tied(c, tenant, name_key(name), subject)
            ended = c.execute(delete(SESSIONS).where(SESSIONS.c.tenant == tenant,
                                                     SESSIONS.c.account_key == name_key(name))).rowcount
            c.execute(delete(SSO_FRESH).where(SSO_FRESH.c.tenant == tenant, SSO_FRESH.c.session.not_in(
                select(SESSIONS.c.digest).where(SESSIONS.c.tenant == tenant))))
            if entry is not None:
                self._record_entry(c, tenant, who, what, at)
            return ended

    @_written
    def sso_pending_add(self, tenant, digest, purpose, state, nonce, at, act=None, session=None, counted=None):
        """Decisions 6, 19: a start waiting for its return - digests alone - its organisation's starts older than
        SSO_PENDING_SECONDS swept in the same write, and at most SSO_PENDING_MOST live (Bound: nothing written)."""
        _tenant(tenant), _hex(digest, "digest"), _hex(state, "state"), _hex(nonce, "nonce"), _time(at, "at")
        if purpose not in SSO_PURPOSES or (purpose == "fresh") != (act is not None and session is not None):
            raise StoreError("purpose: a sign-in, or a fresh sign-in for an act of a session")
        if act is not None:
            _text(act, WORD, "act"), _hex(session, "session")
        counted_org, counted_name = counted if counted is not None else (NO_TENANT, "")   # A-6: what its start counted
        _tenant(counted_org)
        if not isinstance(counted_name, str) or len(counted_name.encode("utf-8", "surrogatepass")) > NAME + WORD:
            raise StoreError("counted: (an organisation's id, the name typed)")
        moment = millis(at)
        with self._write() as c:
            self._lock(c, tenant)
            c.execute(delete(SSO_PENDING).where(SSO_PENDING.c.tenant == tenant,
                                                SSO_PENDING.c.moment < moment - SSO_PENDING_SECONDS * 1000))
            if c.execute(select(func.count()).select_from(SSO_PENDING).where(
                    SSO_PENDING.c.tenant == tenant)).scalar_one() >= SSO_PENDING_MOST:
                raise Bound("starts", SSO_PENDING_MOST)
            c.execute(insert(SSO_PENDING).values(tenant=tenant, digest=digest, purpose=purpose, state=state,
                                                 nonce=nonce, made=at, moment=moment, act=act, session=session,
                                                 counted_org=counted_org, counted_name=counted_name))

    @_written
    def sso_pending_take(self, tenant, digest, at):
        """Decision 6: the start of that digest taken - once: it is removed whatever is found - {purpose, state,
        nonce, made, act, session}; None where there is none, or it is older than SSO_PENDING_SECONDS."""
        _tenant(tenant), _time(at, "at")
        if not isinstance(digest, str) or not HEX.match(digest):
            return None
        with self._write() as c:
            self._lock(c, tenant)
            row = c.execute(select(SSO_PENDING).where(SSO_PENDING.c.tenant == tenant,
                                                      SSO_PENDING.c.digest == digest)).first()
            if row is None:
                return None
            c.execute(delete(SSO_PENDING).where(SSO_PENDING.c.tenant == tenant, SSO_PENDING.c.digest == digest))
        if row.moment < millis(at) - SSO_PENDING_SECONDS * 1000:
            return None
        return {k: row._mapping[k] for k in ("purpose", "state", "nonce", "made", "act", "session", "counted_org",
                                             "counted_name")}

    @_written
    def sso_swept(self, tenant, at):
        """Decision 19, the timer's: the organisation's starts older than SSO_PENDING_SECONDS and its fresh marks past
        their end, swept. Returns how many."""
        _tenant(tenant), _time(at, "at")
        moment = millis(at)
        with self._write() as c:
            self._lock(c, tenant)
            return (c.execute(delete(SSO_PENDING).where(
                SSO_PENDING.c.tenant == tenant, SSO_PENDING.c.moment < moment - SSO_PENDING_SECONDS * 1000)).rowcount
                + c.execute(delete(SSO_FRESH).where(SSO_FRESH.c.tenant == tenant, SSO_FRESH.c.until < moment))
                .rowcount)

    @_written
    def sso_fresh_add(self, tenant, session, act, at, entry):
        """Decision 15: the session's one mark for one act, SSO_FRESH_SECONDS from at, with entry in the record (a
        mark made anew replaces the one before)."""
        _tenant(tenant), _hex(session, "session"), _text(act, WORD, "act"), _time(at, "at")
        who, what = _entry(entry)
        with self._write() as c:
            self._lock(c, tenant)
            if c.execute(select(SESSIONS.c.digest).where(SESSIONS.c.tenant == tenant,
                                                         SESSIONS.c.digest == session)).first() is None:
                raise Unknown("no such session in this tenant")
            c.execute(delete(SSO_FRESH).where(SSO_FRESH.c.tenant == tenant, SSO_FRESH.c.session == session,
                                              SSO_FRESH.c.act == act))
            c.execute(insert(SSO_FRESH).values(tenant=tenant, session=session, act=act,
                                               until=millis(at) + SSO_FRESH_SECONDS * 1000))
            self._record_entry(c, tenant, who, what, at)

    @_written
    def sso_fresh_spend(self, tenant, session, act, at):
        """Decision 15: the session's mark for that act spent - once, and only for its act, within its life. Returns
        whether one was spent."""
        _tenant(tenant), _hex(session, "session"), _time(at, "at")
        if not isinstance(act, str):
            return False
        with self._write() as c:
            self._lock(c, tenant)
            done = c.execute(delete(SSO_FRESH).where(SSO_FRESH.c.tenant == tenant, SSO_FRESH.c.session == session,
                                                     SSO_FRESH.c.act == act, SSO_FRESH.c.until >= millis(at)))
            return done.rowcount == 1

    # the copy's own (COPY, decision 4 and A-4, A-5)

    @staticmethod
    def _table(table):
        if table not in TABLES and table not in CARRIED:
            raise StoreError("table: one of %s" % ", ".join(ORDER + tuple(CARRIED)))
        return TABLES[table] if table in TABLES else CARRIED[table]

    @_guarded
    def copy_count(self, tenant, table):
        """The copy's: the rows the tenant has in one of the store's tables (ORDER)."""
        _tenant(tenant)
        t = self._table(table)
        with self._read() as c:
            return c.execute(select(func.count()).select_from(t).where(t.c.tenant == tenant)).scalar_one()

    @_guarded
    def copy_rows(self, tenant, table, after=None, limit=BATCH):
        """The copy's: the tenant's rows of one table as they are held, by the table's key (KEYS), after the key
        given, at most limit. ADR-0010 B-10: a key of two columns is paged by plain comparisons (_past())."""
        _tenant(tenant), _limit(limit)
        t = self._table(table)
        names = KEYS[table] if isinstance(KEYS[table], tuple) else (KEYS[table],)
        keys = [t.c[name] for name in names]
        where = [t.c.tenant == tenant]
        if after is not None:   # ADR-0009 C-1: a key of more than one column is paged by its columns together
            after = tuple(after) if isinstance(KEYS[table], tuple) else (after,)
            if len(after) != len(keys):
                raise StoreError("after: the key of %s, of %d columns" % (table, len(keys)))
            where.append(_past(keys, after))
        with self._read() as c:
            rows = [dict(row._mapping) for row in c.execute(select(t).where(*where).order_by(*keys).limit(limit))]
        if table in ("events", "collected"):
            for row in rows:
                row["line"] = bytes(row["line"])
        return rows

    @_guarded
    def copy_heads(self, tenant):
        """The copy's: each of the tenant's runs, {(endpoint_key, run_key): {"held": the digest stored with its last
        line, "worked": the digest worked out again from that line's bytes}}."""
        _tenant(tenant)
        last = (select(EVENTS.c.endpoint_key, EVENTS.c.run_key, func.max(EVENTS.c.seq).label("seq"))
                .where(EVENTS.c.tenant == tenant, EVENTS.c.run_key.is_not(None))
                .group_by(EVENTS.c.endpoint_key, EVENTS.c.run_key).subquery())
        query = (select(last.c.endpoint_key, last.c.run_key, EVENTS.c.digest, EVENTS.c.line)
                 .select_from(last.join(EVENTS, and_(EVENTS.c.tenant == tenant, EVENTS.c.seq == last.c.seq))))
        with self._read() as c:
            return {(row.endpoint_key, row.run_key): {"held": row.digest, "worked": event.digest(bytes(row.line))}
                    for row in c.execute(query)}

    @_guarded
    def chain_heads(self, tenant):
        """ADR-0023 B-5 (f), the export's manifest: the head of the administrators' record and of the server's findings
        - {"record": {seq, digest} or None, "findings": ...} - each run's head being copy_heads()'s; and (F-8) the
        sessions it holds, counted, which no export carries."""
        _tenant(tenant)
        out = {}
        with self._read() as c:
            for name, t in (("record", RECORD), ("findings", FINDINGS)):
                row = c.execute(select(t.c.seq, t.c.digest).where(t.c.tenant == tenant).order_by(t.c.seq.desc())
                                .limit(1)).first()
                out[name] = {"seq": row.seq, "digest": row.digest} if row is not None else None
            out["sessions"] = c.execute(select(func.count()).select_from(SESSIONS).where(
                SESSIONS.c.tenant == tenant)).scalar_one()
        return out

    @_guarded
    def sealed_fields(self, tenant):
        """ADR-0023 E-5: every sealed field the tenant holds, as it is held - [{kind (f, o, s), table, key, field,
        value}] - an account's second factor's key and its key waiting (key: the account's), its output's token, its
        single sign-on's client secret. Never opened here."""
        _tenant(tenant)
        out, after = [], None
        with self._read() as c:
            while True:   # F-7 (S-7): every account, page by page - never a field left unread
                rows = c.execute(select(ACCOUNTS.c.key, ACCOUNTS.c.factor_key, ACCOUNTS.c.factor_pending).where(
                    ACCOUNTS.c.tenant == tenant, *([ACCOUNTS.c.key > after] if after is not None else []))
                    .order_by(ACCOUNTS.c.key).limit(BATCH)).all()
                for row in rows:
                    for field in ("factor_key", "factor_pending"):
                        if getattr(row, field):
                            out.append({"kind": "f", "table": "accounts", "key": row.key, "field": field,
                                        "value": getattr(row, field)})
                if len(rows) < BATCH:
                    break
                after = rows[-1].key
            for kind, name, t, field in (("o", "outputs", OUTPUTS, "token"), ("s", "sso", SSO, "secret")):
                value = c.execute(select(t.c[field]).where(t.c.tenant == tenant)).scalar()
                if value:
                    out.append({"kind": kind, "table": name, "key": None, "field": field, "value": value})
        return out

    @_written
    def sealed_put(self, tenant, changes, at, entry, judge=False):
        """ADR-0023 E-5, at the machine alone (`raqib2 server customer-key`): sealed fields changed in one write with the
        act's line - each change {table, key, field, old, new}, taken only where the field holds old still (else
        Conflict: nothing written). new None clears it: an account's second factor taken away whole (enrolled again)
        and every session of that account ended, so that none is left signed in by it; a key waiting cleared; the
        output's token and the client secret set empty (given again). Never leaves single sign-on with no break-glass
        administrator (BreakGlass: nothing written). F-4: judge - the whole write made and undone, so that a refusal is
        known before anything else is changed. Returns how many fields changed (or would)."""
        _tenant(tenant), _time(at, "at")
        who, what = _entry(entry)
        tables = {"accounts": ACCOUNTS, "outputs": OUTPUTS, "sso": SSO}
        changes = list(changes)
        for change in changes:
            if (not isinstance(change, dict) or change.get("table") not in tables or change.get("field") not in (
                    "factor_key", "factor_pending", "token", "secret") or not change.get("old")):
                raise StoreError("a change of a sealed field: {table, key, field, old, new}; nothing was written")
        conflict = Conflict("a sealed field changed since it was read; nothing was written - run the command again")
        try:
            return self._sealed_write(tenant, changes, at, who, what, tables, conflict, judge)
        except _Judged as judged:
            return judged.args[0]

    def _sealed_write(self, tenant, changes, at, who, what, tables, conflict, judge):
        with self._write() as c:
            self._lock(c, tenant)
            cleared, done = set(), 0
            for change in sorted(changes, key=lambda ch: (ch["table"], str(ch["key"]), ch["field"] != "factor_key")):
                t, field, old, new = tables[change["table"]], change["field"], change["old"], change["new"]
                where = [t.c.tenant == tenant, t.c[field] == old]
                if t is ACCOUNTS:
                    where.append(ACCOUNTS.c.key == change["key"])
                    if change["key"] in cleared:   # its whole factor taken away already, its key waiting with it
                        done += 1
                        continue
                if new is None and t is ACCOUNTS and field == "factor_key":
                    if c.execute(select(ACCOUNTS.c.key).where(*where)).first() is None:
                        raise conflict
                    _factor_off(c, ACCOUNTS, and_(ACCOUNTS.c.tenant == tenant, ACCOUNTS.c.key == change["key"]))
                    self._glass_taken(c, tenant, change["key"])   # ADR-0022 A-2: the mark goes with the factor
                    c.execute(delete(SESSIONS).where(SESSIONS.c.tenant == tenant,
                                                     SESSIONS.c.account_key == change["key"]))
                    cleared.add(change["key"])
                    done += 1
                    continue
                values = {field: new if new is not None else (None if t is ACCOUNTS else "")}
                if new is None and field == "factor_pending":
                    values["factor_pending_at"] = None
                if c.execute(update(t).where(*where).values(**values)).rowcount != 1:
                    raise conflict
                done += 1
            if cleared:
                c.execute(delete(SSO_FRESH).where(SSO_FRESH.c.tenant == tenant, SSO_FRESH.c.session.not_in(
                    select(SESSIONS.c.digest).where(SESSIONS.c.tenant == tenant))))
                self._break_glass_held(c, tenant)   # ADR-0022 decision 11, in the same write
            self._record_entry(c, tenant, who, what, at)
            if judge:
                raise _Judged(done)   # undone whole: the transaction is rolled back
        return done

    @_written
    def copy_put(self, tenant, table, rows, whole=False):
        """The copy's: put the tenant's rows of one table as they were held elsewhere (a copy's target only):
        each row whole, of this tenant, after what the tenant holds there; the administrators' record only where
        each entry continues its chain. Any row refused: nothing of the batch is put. Returns the rows put. whole
        (ADR-0023 decision 4, ruled C - the split's, in the same installation under the same keys): every row as it
        was held - an output, single sign-on, reading tokens, enrolment tokens and collections in hand carried live,
        none turned off or ended."""
        _tenant(tenant)
        t = self._table(table)
        if table in CARRIED and not whole:
            raise StoreError("%s are carried by the split alone (ADR-0023, ruled C); a copy does not carry them" % table)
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
                self._lock(c, tenant)
            if table in ("events", "event_fields", "record", "findings"):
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
            if whole:   # ADR-0023, ruled C: the split carries every row as it was held
                pass
            elif table == "outputs":   # ADR-0011 A-7: it arrives off, its marks at now - two consoles never send alike
                tops = [c.execute(select(func.max(x.c.seq)).where(x.c.tenant == tenant)).scalar() or 0
                        for x in (EVENTS, FINDINGS)]
                rows = [dict(row, **dict(OUTPUT_ARRIVES, events_mark=tops[0], findings_mark=tops[1])) for row in rows]
            if not whole and table == "read_tokens" and any(row["digest"] is not None or row["ended"] is None
                                                            for row in rows):
                raise StoreError("a reading token is carried ended and without its digest (ADR-0020 decision 19); "
                                 "nothing was put")
            if not whole and table == "collections" and any(row["state"] in COLLECT_OPEN for row in rows):
                raise StoreError("a collection in hand is carried ended by the copy, never waiting (ADR-0021 decision "
                                 "16); nothing was put")
            if not whole and table == "sso":   # ADR-0022 decision 21: it arrives off, its addresses confirmed anew
                rows = [dict(row, enabled=0, confirmed=None) for row in rows]
            if not whole and table == "output_form":   # ADR-0019: the record's mark at now, nothing waits told
                top = c.execute(select(func.max(RECORD.c.seq)).where(RECORD.c.tenant == tenant)).scalar() or 0
                rows = [dict(row, record_mark=top, told=None, told_seq=None) for row in rows]
            if rows:
                c.execute(insert(t), rows)
        return len(rows)

    @_guarded
    def copy_own_rows(self, table, after=None, limit=BATCH):
        """The copy's (ADR-0008): the rows of one of the installation's own tables (OWN) as they are held, by its
        key, after the key given, at most limit."""
        _limit(limit)
        if table not in OWN_TABLES:
            raise StoreError("table: one of %s" % ", ".join(OWN))
        t, key = OWN_TABLES[table][0], OWN_TABLES[table][0].c[OWN_TABLES[table][1]]
        with self._read() as c:
            return [dict(row._mapping) for row in c.execute(
                select(t).where(*([key > after] if after is not None else [])).order_by(key).limit(limit))]

    @_written
    def copy_own_put(self, table, rows):
        """The copy's (ADR-0008): put rows of one of the installation's own tables as they were held (a copy's
        target only), each whole. Returns the rows put."""
        if table not in OWN_TABLES:
            raise StoreError("table: one of %s" % ", ".join(OWN))
        if not self.copying:
            raise StoreError("rows are put as they were only into a store opened empty for a copy")
        t = OWN_TABLES[table][0]
        rows = list(rows)
        if any(not isinstance(row, dict) or set(row) != set(t.c.keys()) for row in rows):
            raise StoreError("a row of %s holds the table's columns and no other; nothing was put" % table)
        with self._write() as c:
            if rows:
                c.execute(insert(t), rows)
        return len(rows)


class Source(Store):
    """A store opened to be read (open_source): every method that writes refuses before it reaches the database."""

    @property
    def read_only(self):
        return True

    def _write(self):
        raise StoreError("this store was opened to be read (a copy's source): it writes nothing")


class Held(Source):
    """Amendment A-11: the store held before the split, read through one connection in one read held open from the
    split's start to its end (open_single); closed with the store."""

    def __init__(self, engine, version, connection, pid=None):
        super().__init__(engine, version)
        self._held, self.held_pid = connection, pid
        self._held_lock = threading.Lock()

    @contextlib.contextmanager
    def _read(self):
        with self._held_lock:
            if self._held is None:
                raise StoreError("the store held before was closed")
            yield self._held

    def close(self):
        held, self._held = self._held, None
        if held is not None:
            try:
                held.close()
            except SQLAlchemyError:
                pass
        super().close()


class Target(Store):
    """A copy's target (open_empty): marked as being copied into until copied(); it alone takes copy_put."""

    @property
    def copying(self):
        return True


# --- ADR-0023 (D-10): each customer's store its own, found by the installation's directory ---------------------------

DIRECTORY_SIDE = ("customer_code", "customer_code_make", "customer_code_withdraw")   # decision 2: a customer's first
#                                                       administrator's code is the directory's, though named by tenant
COPY_OWN = ("copy_own_rows", "copy_own_put", "copy_entered")   # the copy's methods of the installation's own tables
TENANT_FIRST = tuple(sorted(name for name, value in vars(Store).items()
                            if callable(value) and not name.startswith("_") and name != "close"
                            and name not in INSTALLATION and name not in COPY_OWN and name not in DIRECTORY_SIDE))
ELSEWHERE_TENANT = ("a call of another organisation was made of this organisation's own store: refused, nothing read or "
                    "written (a wrong route, T-6)")
ELSEWHERE_INSTALLATION = ("a call of the installation's was made of a customer's own store: refused, nothing read or "
                          "written (a wrong route)")
ELSEWHERE_DIRECTORY = ("a call of a customer's was made of the installation's directory: refused, nothing read or "
                       "written (a wrong route)")
WHY = {"missing": "its store is missing", "older": "its store is of an older form",
       "marked": "its store is marked as not ended (being made, copied or split)",
       "another": "its database holds no store of this customer's own",
       "unreadable": "its store cannot be read", "being made": "its making did not end",
       "unreachable": "its database could not be reached at two of the timer's passes in a row",   # A-2
       "not served": "its store is not served",   # decision 4: why not served
       "key missing": "its key is missing from the installation's key folder: never made anew",   # A-9
       "key unreadable": "its key cannot be read (its mode, its owner or its bytes)",
       "key another": "its key is not the key it was made with (another identifier)",
       "sealed unopened": "fields sealed by a key the split's factor key did not open: read as not set (C-8)",
       "late": "the timer's pass of it did not end within its deadline",   # decision 6
       "fault": "the timer's pass of it failed",
       "not begun": "the timer's pass of it could not begin: its pass before still runs, or too many of the timer's "
                    "reads run late"}   # F-10 (T-2)


def _one_tenant(name):
    """Decision 5 (T-6): a method of a customer's store refusing every tenant but its own one (the store's own method
    found at each call)."""
    @functools.wraps(getattr(Store, name))
    def guarded(self, *args, **kwargs):
        tenant = args[0] if args else kwargs.get("tenant")
        if not self.nobody and (not isinstance(tenant, str) or tenant != self.tenant_only):
            raise Elsewhere(ELSEWHERE_TENANT)
        return getattr(Store, name)(self, *args, **kwargs)
    return guarded


def _refused_here(name, said):
    def refused(self, *args, **kwargs):
        raise Elsewhere(said)
    refused.__name__ = refused.__qualname__ = name
    return refused


class CustomerStore(Store):
    """Decision 1: one customer's own store - one database (on SQLite one file in a folder of its own) holding one
    tenant's row and that tenant's rows alone. Every call of another tenant is refused (decision 5, T-6), and every call
    of the installation's. bound: the installation's count of connections (decision 5), or None."""

    def __init__(self, engine, version, tenant, read_only=False, copying=False, bound=None, nobody=False):
        super().__init__(engine, version)
        self.tenant_only, self.nobody = tenant, nobody
        self._read_only, self._copying, self._bound = read_only, copying, bound
        self._nobody_lock = threading.Lock() if nobody else None
        self._own = threading.BoundedSemaphore(POOL_MOST)   # A-4: ten of this customer's at once
        self.unreachable = None   # C-4: the router's, told of a connection that failed (tenant)

    @property
    def read_only(self):
        return self._read_only

    @property
    def copying(self):
        return self._copying

    def _write(self):
        if self.nobody:   # a tenant the directory does not name: every write is refused as before (Unknown)
            raise Unknown("no such tenant")
        if self._read_only:
            raise StoreError("this store was opened to be read (a copy's source): it writes nothing")
        return self._bounded(lambda: _transaction(self._engine))

    def _read(self):
        return self._bounded(self._engine.connect)

    @contextlib.contextmanager
    def _bounded(self, opener):
        """Decision 5, Amendment A-2, A-4: a connection of this customer's ten and of the installation's count (on a
        database server, from its opening to its closing: no idle one is kept), each waited for POOL_WAIT seconds at
        most, then Busy. The store of no tenant never answers busy: its one connection is waited for."""
        if self._nobody_lock is not None:
            with self._nobody_lock:
                with opener() as c:
                    yield c
            return
        held = []
        try:
            for lock in (self._own, self._bound):
                if lock is None:
                    continue
                if not lock.acquire(timeout=POOL_WAIT):
                    raise Busy(BUSY_SAID)
                held.append(lock)
            try:   # ADR-0023 C-4: a connection that fails at any call - not the engine's first alone - is busy, and
                entered = opener()   # counted toward "not served: unreachable" by the timer's passes
                c = entered.__enter__()
            except (OperationalError, DBAPIError, PoolTimeout) as exc:
                if not isinstance(exc, PoolTimeout) and self.unreachable is not None:
                    self.unreachable(self.tenant_only)
                raise Busy(BUSY_SAID) from None
            ms = apart.remaining_ms() if self._engine.dialect.name in DEADLINE else None
            try:
                if ms is not None:   # C-6: the server ends a late read, and its connection returns to the bound
                    _by_hand(c, "DEADLINE", self._engine.dialect.name, ms)
                yield c
            except DBAPIError as exc:
                entered.__exit__(type(exc), exc, exc.__traceback__)
                if exc.connection_invalidated and self.unreachable is not None:   # its connection lost at a call
                    self.unreachable(self.tenant_only)
                    raise Busy(BUSY_SAID) from None
                raise
            except BaseException as exc:
                if not entered.__exit__(type(exc), exc, exc.__traceback__):
                    raise
            else:
                entered.__exit__(None, None, None)
        finally:
            for lock in reversed(held):
                lock.release()


for _name in TENANT_FIRST:
    setattr(CustomerStore, _name, _one_tenant(_name))
for _name in INSTALLATION + COPY_OWN + DIRECTORY_SIDE:
    setattr(CustomerStore, _name, _refused_here(_name, ELSEWHERE_INSTALLATION))


class Directory(Store):
    """Decision 2: the installation's directory - its customers (where each one's store is, its form and state), the
    provider's operators, their sessions and codes, the installation's own record and time, the customers' first
    administrators' codes by their digests, the sign-in counts (digests of names made with the installation's key) and
    the lines owed to a customer's record. No customer's data."""

    def __init__(self, engine, version, read_only=False, copying=False):
        super().__init__(engine, version)
        self._read_only, self._copying = read_only, copying
        self.count_key = secrets.token_bytes(COUNT_KEY_BYTES)   # ruled, D: replaced by the installation's (counting)

    @property
    def read_only(self):
        return self._read_only

    @property
    def copying(self):
        return self._copying

    def _write(self):
        if self._read_only:
            raise StoreError("this store was opened to be read (a copy's source): it writes nothing")
        return _transaction(self._engine)

    @staticmethod
    def _lock_installation(c):
        """Decision 5: the directory's lock is its form's one row, written unchanged."""
        c.execute(update(DIRECTORY).where(DIRECTORY.c.one == 1).values(version=DIRECTORY.c.version))

    def _attempt_keys(self, source, organisation, name, api=False):
        """Ruled, D: the digest of the organisation and the name typed made with the installation's key (HMAC-SHA-256),
        so that the directory's bytes alone tell no name; the source's as before."""
        keys = Store._attempt_keys(source, organisation, name, api)
        side = "api " if api else ""
        said = (side + "account\0" + json.dumps([organisation, name], ensure_ascii=True)).encode("utf-8")
        keys["account"] = hmac.new(self.count_key, said, hashlib.sha256).hexdigest()
        return keys

    # the customers

    @staticmethod
    def _customer(row):
        return {"tenant": row.tenant, "name": row.name, "suffix": row.suffix, "store": row.store, "form": row.form,
                "state": row.state, "why": row.why, "made": row.made}

    @_guarded
    def customer_rows(self, after=None, limit=BATCH):
        """The customers in the order of their ids, after the id given, at most limit."""
        _limit(limit)
        where = [CUSTOMERS.c.tenant > _tenant(after)] if after is not None else []
        with self._read() as c:
            return [self._customer(r) for r in c.execute(select(CUSTOMERS).where(*where).order_by(CUSTOMERS.c.tenant)
                                                         .limit(limit))]

    @_guarded
    def customer_row(self, tenant):
        _tenant(tenant)
        with self._read() as c:
            row = c.execute(select(CUSTOMERS).where(CUSTOMERS.c.tenant == tenant)).first()
        return self._customer(row) if row is not None else None

    @staticmethod
    def _suffix_free(c, tenant, name, suffix):
        """The suffix a new customer takes (suffix_of where none is said, a number added where held), or StoreError
        where its id, its name or the suffix said is held."""
        if c.execute(select(CUSTOMERS.c.tenant).where(CUSTOMERS.c.tenant == tenant)).first() is not None:
            raise StoreError("a tenant of that id is held already; nothing was changed")
        if c.execute(select(CUSTOMERS.c.tenant).where(CUSTOMERS.c.key == name_key(name))).first() is not None:
            raise StoreError("a tenant of that name is held already; nothing was changed")
        held = lambda s: c.execute(select(CUSTOMERS.c.tenant).where(CUSTOMERS.c.suffix == s)).first() is not None
        if suffix is not None:
            if held(suffix):
                raise StoreError("a tenant of that suffix is held already; nothing was changed")
            return suffix
        base = suffix_of(name)
        suffix, n = base, 1
        while held(suffix):
            n += 1
            suffix = "%s-%d" % (base[:28].strip("-"), n)
        return suffix

    @_guarded
    def customer_free(self, tenant, name, suffix):
        """Decision 5, before a customer's store is made: the suffix it would take, or StoreError where held."""
        _tenant(tenant), _text(name, NAME, "name"), _suffix(suffix)
        with self._read() as c:
            return self._suffix_free(c, tenant, name, suffix)

    @_written
    def customer_put(self, tenant, name, suffix, where, at, code=None, ends=None, first=None, state=SERVING):
        """Decision 5, adding a customer: its row (serving, of this form), and where code is given the digest of its
        first administrator's code (first: the installation's own, ADR-0003; else a customer's, good until ends)."""
        _tenant(tenant), _text(name, NAME, "name"), _time(at, "at"), _suffix(suffix)
        if not isinstance(where, str) or not where:
            raise StoreError("where: its store's place")
        with self._write() as c:
            self._lock_installation(c)
            if code is not None and first and c.execute(select(FIRST_RUN.c.tenant).where(FIRST_RUN.c.first == 1)
                                                        .limit(1)).first() is not None:
                raise StoreError("the installation's first-run code is kept already; nothing was changed")
            if self._suffix_free(c, tenant, name, suffix) != suffix:
                raise StoreError("a tenant of that suffix is held already; nothing was changed")
            c.execute(insert(CUSTOMERS).values(tenant=tenant, key=name_key(name), name=name, suffix=suffix, store=where,
                                               form=VERSION, state=state, why=None, made=at))
            if code is not None:
                c.execute(insert(FIRST_RUN).values(tenant=tenant, digest=code, made=at, used=None,
                                                   first=1 if first else 0, ends=ends))
        return suffix

    @_written
    def customer_gone(self, tenant):
        """Amendment A-7: the row of a customer whose making did not end, taken away (by `customer-add` run
        again). ADR-0028 D-5: only while it is still being made, judged in this same write, and its code with it
        alone. How many rows were: 0 where it ended, or was taken away, meanwhile - then nothing was changed."""
        _tenant(tenant)
        with self._write() as c:
            self._lock_installation(c)
            gone = c.execute(delete(CUSTOMERS).where(CUSTOMERS.c.tenant == tenant,
                                                     CUSTOMERS.c.state == BEING_MADE)).rowcount
            if gone:
                c.execute(delete(FIRST_RUN).where(FIRST_RUN.c.tenant == tenant))
            return gone

    @_guarded
    def customer_named(self, name):
        """A-7: the directory's row of the customer of exactly that name, or None."""
        _text(name, NAME, "name")
        with self._read() as c:
            row = c.execute(select(CUSTOMERS).where(CUSTOMERS.c.key == name_key(name))).first()
        return self._customer(row) if row is not None else None

    @_written
    def customer_form(self, tenant, form):
        """Decision 2: its store's form as last read."""
        _tenant(tenant)
        with self._write() as c:
            self._lock_installation(c)
            c.execute(update(CUSTOMERS).where(CUSTOMERS.c.tenant == tenant).values(form=form))

    @_guarded
    def tenant_signing(self, suffix=None):
        if suffix is not None and (not isinstance(suffix, str) or not SUFFIX.match(suffix)):
            suffix = PROVIDER_SUFFIX   # held by no tenant: the same one read, answered None
        with self._read() as c:
            if suffix is None:   # F-6: a destroyed row is no customer: an installation of one is plain again
                rows = list(c.execute(select(CUSTOMERS.c.tenant).where(CUSTOMERS.c.state != DESTROYED)
                                      .order_by(CUSTOMERS.c.tenant).limit(2)).scalars())
                return rows[0] if len(rows) == 1 else None
            return c.execute(select(CUSTOMERS.c.tenant).where(CUSTOMERS.c.suffix == suffix)).scalar()

    @_guarded
    def tenant_named(self, name):
        try:
            _text(name, NAME, "name")
        except StoreError:
            return None
        with self._read() as c:
            return c.execute(select(CUSTOMERS.c.tenant).where(CUSTOMERS.c.key == name_key(name))).scalar()

    @_guarded
    def directory(self, after=None, limit=BATCH, search=None):
        _limit(limit)
        where = _by_name(CUSTOMERS, [CUSTOMERS.c.state != DESTROYED], after)   # F-6: a destroyed row is no customer
        if search is not None:
            text = _text(search, NAME, "search").lower()
            where.append(or_(func.lower(CUSTOMERS.c.name).contains(text, autoescape=True),
                             CUSTOMERS.c.suffix.contains(text, autoescape=True)))
        with self._read() as c:   # decision 7: its state too, so that a page says detached or destroyed, never 0
            rows = c.execute(select(CUSTOMERS.c.tenant, CUSTOMERS.c.name, CUSTOMERS.c.suffix, CUSTOMERS.c.state,
                                    CUSTOMERS.c.why).where(*where)
                             .order_by(CUSTOMERS.c.name, CUSTOMERS.c.key).limit(limit))
            return [dict(row._mapping) for row in rows]

    # the first administrators' codes (decision 2: TENANT.CODE, found from the tenant first)

    @_guarded
    def first_run_open(self, code=None, at=None, tenant=None):
        if code is None:
            return self._first_open(at)   # ADR-0024 F-1: read as codes_open reads it
        _hex(code, "code")
        if at is not None:
            _time(at, "at")
        if not isinstance(tenant, str) or not TENANT_ID.match(tenant):
            return False
        with self._read() as c:
            row = c.execute(select(FIRST_RUN.c.digest).where(FIRST_RUN.c.tenant == tenant, FIRST_RUN.c.digest == code,
                                                             *_open_code(at))).first()
        return row is not None and hmac.compare_digest(row.digest.encode("ascii"), code.encode("ascii"))

    @_written
    def code_take(self, tenant, code, at, gave=None):
        """Decision 5, a first administrator by code: the code voided, in the directory alone. Returns {name, suffix} of
        its customer; any other case is one refusal, which says nothing of why. ADR-0024 F-7: gave, (who, what(its
        suffix)), the line of a giving whose very code the console closed between its making and this: written in the
        installation's record, and the row left as it was closed."""
        refused = NotOpen("no first run is open with that code; nothing was changed")
        _hex(code, "code"), _time(at, "at")
        if not isinstance(tenant, str) or not TENANT_ID.match(tenant):
            raise refused
        with self._write() as c:
            self._lock_installation(c)
            mine = [FIRST_RUN.c.tenant == tenant, FIRST_RUN.c.digest == code]
            held = c.execute(select(CUSTOMERS.c.name, CUSTOMERS.c.suffix).where(CUSTOMERS.c.tenant == tenant)).first()
            row = c.execute(select(FIRST_RUN.c.digest).where(*mine, *_open_code(at))).first()
            if row is None and gave is not None and held is not None and c.execute(select(FIRST_RUN.c.tenant).where(
                    *mine, FIRST_RUN.c.used == FIRST_RUN.c.withdrawn)).first() is not None:   # as code_stood writes it
                who, what = gave
                self._installation_entry(c, *_entry((who, what(held.suffix))), at)
                return {"name": held.name, "suffix": held.suffix}
            if row is None or not hmac.compare_digest(row.digest.encode("ascii"), code.encode("ascii")):
                raise refused
            done = c.execute(update(FIRST_RUN).where(FIRST_RUN.c.tenant == tenant, FIRST_RUN.c.used.is_(None))
                             .values(used=at))
            if done.rowcount != 1 or held is None:
                raise refused
        return {"name": held.name, "suffix": held.suffix}

    @_guarded
    def codes_open(self, at, first=False, limit=BATCH):
        """ADR-0024 E-1: the customers a first administrator's code is open for at at, by their ids, at most limit
        (first: the installation's own first run's alone)."""
        _time(at, "at"), _limit(limit)
        where = [FIRST_RUN.c.first == 1] if first else []
        with self._read() as c:
            return list(c.execute(select(FIRST_RUN.c.tenant).where(*_open_code(at), *where)
                                  .order_by(FIRST_RUN.c.tenant).limit(limit)).scalars())

    @_guarded
    def codes_open_count(self, at):
        """ADR-0024 F-8: how many first administrators' codes are open at at."""
        _time(at, "at")
        with self._read() as c:
            return c.execute(select(func.count()).select_from(FIRST_RUN).where(*_open_code(at))).scalar()

    @_written
    def code_stood(self, tenant, at, entry):
        """ADR-0024 E-1: the customer's open code closed because an account of it stands, with its line - entry: (who,
        what(its suffix), what of the customer's own record) - in the installation's record and (F-6) the line owed to
        the customer's, as a withdrawal's is: one write. It is kept apart from a code taken and from one withdrawn,
        which hold the one time each: this holds both, the same. Returns the owed line's number, None where none was
        open."""
        _tenant(tenant), _time(at, "at")
        who, what, own = entry
        with self._write() as c:
            self._lock_installation(c)
            done = c.execute(update(FIRST_RUN).where(FIRST_RUN.c.tenant == tenant, *_open_code(at))
                             .values(used=at, withdrawn=at))
            if done.rowcount != 1:
                return None
            suffix = c.execute(select(CUSTOMERS.c.suffix).where(CUSTOMERS.c.tenant == tenant)).scalar()
            self._installation_entry(c, *_entry((who, what(suffix))), at)
            return self._owe(c, tenant, *_entry((who, own)), at)

    @_written
    def code_put(self, tenant, code, at, ends):
        """Decision 5, a code made: after its line in the customer's record, the code - refused where its first
        administrator was made."""
        _tenant(tenant), _hex(code, "code"), _time(at, "at"), _time(ends, "ends")
        with self._write() as c:
            self._lock_installation(c)
            state = c.execute(select(CUSTOMERS.c.state).where(CUSTOMERS.c.tenant == tenant)).first()
            if state is None:
                raise Unknown("no such tenant")
            if state.state in REMOVED:   # H-3 (S-3): by the row's state, in the write's own transaction
                raise Removed(REMOVED_SAID)
            # Amendment A-1: a new code wherever the customer holds no account - judged by its store, not by this mark
            c.execute(delete(FIRST_RUN).where(FIRST_RUN.c.tenant == tenant))
            c.execute(insert(FIRST_RUN).values(tenant=tenant, digest=code, made=at, used=None, first=0, ends=ends))

    @_written
    def code_withdraw(self, tenant, at, who, what):
        """Decision 5, a code withdrawn: voided first, with the line owed to its customer's record in the same write.
        Returns the owed line's number; Unknown where the tenant holds no open code."""
        _tenant(tenant), _time(at, "at"), _text(who, NAME, "who")
        with self._write() as c:
            self._lock_installation(c)
            if c.execute(select(CUSTOMERS.c.state).where(CUSTOMERS.c.tenant == tenant)).scalar() in REMOVED:
                raise Removed(REMOVED_SAID)   # H-3 (S-3): by the row's state, in the write's own transaction
            done = c.execute(update(FIRST_RUN).where(FIRST_RUN.c.tenant == tenant, FIRST_RUN.c.used.is_(None),
                                                     FIRST_RUN.c.withdrawn.is_(None)).values(withdrawn=at))
            if done.rowcount != 1:
                raise Unknown("no open code of this tenant")
            return self._owe(c, tenant, who, what, at)

    # the lines owed (decision 5)

    @staticmethod
    def _owe(c, tenant, who, what, at):
        top = c.execute(select(func.max(OWED.c.n))).scalar() or 0
        c.execute(insert(OWED).values(n=top + 1, tenant=tenant, at=at, who=who, what=what))
        return top + 1

    @_guarded
    def owed(self, limit=BATCH, tenant=None):
        """Decision 5: the lines owed to customers' records, oldest first - [{n, tenant, at, who, what}]."""
        _limit(limit)
        where = [OWED.c.tenant == _tenant(tenant)] if tenant is not None else []
        with self._read() as c:
            return [dict(r._mapping) for r in c.execute(select(OWED).where(*where).order_by(OWED.c.n).limit(limit))]

    @_written
    def owe_line(self, tenant, who, what, at):
        """A-17: one line owed to the customer's record. Returns its number."""
        with self._write() as c:
            self._lock_installation(c)
            return self._owe(c, tenant, who, what, at)

    @_guarded
    def owed_row(self, n):
        """Decision 5: the owed line of that number, or None."""
        _seq(n, "n")
        with self._read() as c:
            row = c.execute(select(OWED).where(OWED.c.n == n)).first()
        return dict(row._mapping) if row is not None else None

    @_written
    def owed_paid(self, n):
        """Decision 5: an owed line, written in its customer's record, taken away. Returns whether it was there."""
        _seq(n, "n")
        with self._write() as c:
            self._lock_installation(c)
            return c.execute(delete(OWED).where(OWED.c.n == n)).rowcount == 1

    # an operator's entries and leavings (ADR-0008 C-2, decision 5: never one transaction across two stores)

    @_written
    def unbind(self, digest, at, who, whats, end=False, lapsed=None):
        """Decision 5, leaving: the binding taken away first (end: the session ended), with the leaving's line owed to
        the customer's record in the same write. Returns {tenant, role, owed}, None (in no customer), or False (lapsed
        is given and the session is not lapsed: nothing written)."""
        _hex(digest, "digest"), _time(at, "at"), _text(who, NAME, "who")
        if lapsed is not None:
            used_before, made_before = lapsed
            _time(used_before, "used_before"), _time(made_before, "made_before")
        s = OPERATOR_SESSIONS
        with self._write() as c:
            self._lock_installation(c)
            row = c.execute(select(s.c.tenant, s.c.role, s.c.used, s.c.made).where(s.c.digest == digest)).first()
            if lapsed is not None and (row is None or not (row.used < used_before or row.made < made_before)):
                return False
            left = None
            if row is not None and row.tenant is not None:
                left = {"tenant": row.tenant, "role": row.role,
                        "owed": self._owe(c, row.tenant, who, whats[row.role], at)}
            if end:
                c.execute(delete(s).where(s.c.digest == digest))
            elif left is not None:
                c.execute(update(s).where(s.c.digest == digest).values(tenant=None, role=None, reason=None))
        return left

    @_guarded
    def confirmed(self, digest, operator):
        """Whether the session of that digest is the operator's, confirmed."""
        _hex(digest, "digest"), _text(operator, NAME, "operator")
        s = OPERATOR_SESSIONS
        with self._read() as c:
            return c.execute(select(s.c.digest).where(s.c.digest == digest, s.c.operator_key == name_key(operator),
                                                      s.c.pending == 0)).first() is not None

    @_written
    def bind(self, digest, operator, tenant, role, reason):
        """Decision 5, entering: after the entry's line in the customer's record, the binding. False where the
        session is not the operator's confirmed one now (the line is written: said too much, never too little)."""
        _hex(digest, "digest"), _text(operator, NAME, "operator"), _tenant(tenant)
        s = OPERATOR_SESSIONS
        with self._write() as c:
            self._lock_installation(c)
            if c.execute(select(CUSTOMERS.c.state).where(CUSTOMERS.c.tenant == tenant)).scalar() in REMOVED:
                raise Removed(REMOVED_SAID)   # F-5: by the row's state, whatever a console holds
            done = c.execute(update(s).where(s.c.digest == digest, s.c.operator_key == name_key(operator),
                                             s.c.pending == 0, s.c.tenant.is_(None))   # A-8: bound to none, alone
                             .values(tenant=tenant, role=role, reason=reason))
            return done.rowcount == 1

    @_guarded
    def bound_to(self, digest):
        """A-8: the customer the session of that digest is bound to now (None: none, or no such session)."""
        _hex(digest, "digest")
        with self._read() as c:
            return c.execute(select(OPERATOR_SESSIONS.c.tenant).where(OPERATOR_SESSIONS.c.digest == digest)).scalar()

    # Amendment A-3: the state of a customer not served, and the installation's own findings

    @_written
    def customer_state(self, tenant, state, why=None, code=None, giving=None, where=None):
        """A-3, A-7: a customer's state in the directory, with its reason. Whether it was written. ADR-0028 D-5:
        the end of an adding (its row serving) is judged in this same write, so that no run shows a code that
        opens nothing. code: the adding's own, put with its row - written only while that code is still the open
        one. giving: (code, at, ends) of a run that finishes the adding of another - only while the row is still
        being made, and this code then takes the place of the other's, which was never shown. D-1: where, the
        address it was finished at, kept in the row."""
        _tenant(tenant)
        if state not in CUSTOMER_STATES:
            raise StoreError("state: one of %s" % ", ".join(CUSTOMER_STATES))
        rows = [CUSTOMERS.c.tenant == tenant, CUSTOMERS.c.state.not_in(REMOVED)]
        if giving is not None:
            _hex(giving[0], "code"), _time(giving[1], "at"), _time(giving[2], "ends")
            rows.append(CUSTOMERS.c.state == BEING_MADE)
        values = dict(state=state, why=why, **({} if where is None else {"store": where}))
        with self._write() as c:
            self._lock_installation(c)   # decision 7: never into nor out of detached or destroyed but by the acts
            if code is not None and c.execute(select(FIRST_RUN.c.tenant).where(
                    FIRST_RUN.c.tenant == tenant, FIRST_RUN.c.digest == code, FIRST_RUN.c.used.is_(None),
                    FIRST_RUN.c.withdrawn.is_(None))).first() is None:
                return False
            if c.execute(update(CUSTOMERS).where(*rows).values(**values)).rowcount != 1:
                return False
            if giving is not None:
                c.execute(delete(FIRST_RUN).where(FIRST_RUN.c.tenant == tenant))
                c.execute(insert(FIRST_RUN).values(tenant=tenant, digest=giving[0], made=giving[1], used=None,
                                                   first=0, ends=giving[2]))
            return True

    @_written
    def finding_open(self, kind, tenant, why, at):
        """A-3: a finding of the installation - one open row for a customer and a kind: opened, or seen again (its
        last time and its reason). Returns whether it was opened now."""
        _text(kind, WORD, "kind"), _tenant(tenant), _text(why, WORD, "why"), _time(at, "at")
        f = INSTALLATION_FINDINGS
        with self._write() as c:
            self._lock_installation(c)
            held = c.execute(select(f.c.n).where(f.c.tenant == tenant, f.c.kind == kind, f.c.ended.is_(None))).first()
            if held is not None:
                c.execute(update(f).where(f.c.n == held.n).values(last=at, why=why))
                return False
            top = c.execute(select(func.max(f.c.n))).scalar() or 0
            c.execute(insert(f).values(n=top + 1, kind=kind, tenant=tenant, why=why, first=at, last=at, ended=None))
            return True

    @_written
    def findings_ended(self, tenant, kind, at):
        """A-3: the open finding of a customer and a kind ended. Returns {first} of the one ended, or None."""
        _tenant(tenant), _time(at, "at")
        f = INSTALLATION_FINDINGS
        with self._write() as c:
            self._lock_installation(c)
            held = c.execute(select(f.c.n, f.c.first).where(f.c.tenant == tenant, f.c.kind == kind,
                                                            f.c.ended.is_(None))).first()
            if held is None:
                return None
            c.execute(update(f).where(f.c.n == held.n).values(ended=at, last=at))
            return {"first": held.first}

    @_guarded
    def installation_findings(self, limit=BATCH, open_only=True):
        """A-3: the installation's findings, the newest first - [{n, kind, tenant, why, first, last, ended}]."""
        _limit(limit)
        f = INSTALLATION_FINDINGS
        with self._read() as c:
            return [dict(r._mapping) for r in c.execute(select(f).where(*([f.c.ended.is_(None)] if open_only else []))
                                                         .order_by(f.c.n.desc()).limit(limit))]

    @_written
    def customer_key_set(self, tenant, key_id):
        """A-9: the identifier of a customer's key kept, where none is kept yet; returns the one kept now (the one given,
        or the one kept before - never replaced), or None where the directory names no such customer."""
        _tenant(tenant)
        if not isinstance(key_id, str) or not re.fullmatch(r"[0-9a-f]{%d}" % KEY_ID, key_id):
            raise StoreError("key_id: %d hexadecimal digits" % KEY_ID)
        k = CUSTOMER_KEYS
        with self._write() as c:
            self._lock_installation(c)
            if c.execute(select(CUSTOMERS.c.tenant).where(CUSTOMERS.c.tenant == tenant)).first() is None:
                return None
            held = c.execute(select(k.c.key_id).where(k.c.tenant == tenant)).scalar()
            if held is None:
                c.execute(insert(k).values(tenant=tenant, key_id=key_id))
                held = key_id
            return held

    @_guarded
    def customer_key(self, tenant):
        """A-9: the identifier of the customer's key kept (None: none made yet)."""
        _tenant(tenant)
        with self._read() as c:
            return c.execute(select(CUSTOMER_KEYS.c.key_id).where(CUSTOMER_KEYS.c.tenant == tenant)).scalar()

    # decision 7: removing a customer - each act a command at the machine (raqib2/server/removal.py)

    @_written
    def customer_detach(self, tenant, at):
        """Decision 7: a customer served (or not served) detached - its row kept, its store left where it is; the
        row's why holds the time of the detach. Returns whether it was."""
        _tenant(tenant), _time(at, "at")
        with self._write() as c:
            self._lock_installation(c)
            return c.execute(update(CUSTOMERS).where(CUSTOMERS.c.tenant == tenant, CUSTOMERS.c.state.in_(
                (SERVING, NOT_SERVED))).values(state=DETACHED, why=at)).rowcount == 1

    @_written
    def customer_attach(self, tenant):
        """Decision 7: a detached customer served again (its store and key judged first, by the act). Returns whether
        it was."""
        _tenant(tenant)
        with self._write() as c:
            self._lock_installation(c)
            return c.execute(update(CUSTOMERS).where(CUSTOMERS.c.tenant == tenant, CUSTOMERS.c.state == DETACHED)
                             .values(state=SERVING, why=None, form=VERSION)).rowcount == 1

    @_written
    def customer_destroyed(self, tenant, at):
        """Decision 7: a detached customer's row kept as destroyed, with the day and no other data - its name, suffix
        and store taken away (its name and suffix free again), its codes, its key's identifier and the lines owed to
        it removed, and its open findings of the installation ended. Returns whether it was."""
        _tenant(tenant), _time(at, "at")
        day = at[:10]
        with self._write() as c:
            self._lock_installation(c)
            done = c.execute(update(CUSTOMERS).where(CUSTOMERS.c.tenant == tenant, CUSTOMERS.c.state == DETACHED)
                             .values(state=DESTROYED, why=day, name="", key="-" + tenant, suffix="-" + tenant,
                                     store="", form=None, made=day + "T00:00:00.000Z")).rowcount
            if done != 1:
                return False
            for table in (FIRST_RUN, CUSTOMER_KEYS, OWED):
                c.execute(delete(table).where(table.c.tenant == tenant))
            c.execute(update(OPERATOR_SESSIONS).where(OPERATOR_SESSIONS.c.tenant == tenant).values(   # F-5
                tenant=None, role=None, reason=None))
            f = INSTALLATION_FINDINGS
            c.execute(update(f).where(f.c.tenant == tenant, f.c.ended.is_(None)).values(ended=at, last=at))
            return True

    @_written
    def customer_let_go(self, tenant, detached_at, at):
        """F-5: the console's word, for that detach, that it holds nothing of the customer's store now (its engine
        closed). Returns whether it was written now."""
        _tenant(tenant), _time(detached_at, "detached_at"), _time(at, "at")
        with self._write() as c:
            self._lock_installation(c)
            return c.execute(update(CUSTOMERS).where(CUSTOMERS.c.tenant == tenant, CUSTOMERS.c.state == DETACHED,
                                                     CUSTOMERS.c.why == detached_at)
                             .values(why=detached_at + LET_GO_SAID + at)).rowcount == 1

    @_guarded
    def destroyed_count(self):
        """H-3 (S-7): how many rows are kept as destroyed."""
        with self._read() as c:
            return c.execute(select(func.count()).select_from(CUSTOMERS).where(CUSTOMERS.c.state == DESTROYED)).scalar()

    @_guarded
    def destroyed_rows(self, limit=BATCH):
        """F-6: the rows kept as destroyed, listed apart from the customers - [{tenant, day}], at most limit."""
        _limit(limit)
        with self._read() as c:
            return [{"tenant": r.tenant, "day": r.why} for r in c.execute(
                select(CUSTOMERS.c.tenant, CUSTOMERS.c.why).where(CUSTOMERS.c.state == DESTROYED)
                .order_by(CUSTOMERS.c.made.desc(), CUSTOMERS.c.tenant).limit(limit))]

    @_written
    def attempts_removed(self, keys):
        """F-9 (Q-5): sign-in counts removed by their keys (digests) - those a destroyed customer's suffix kept, so that
        a new customer under the freed suffix inherits none. Returns how many."""
        keys = [k for k in keys if isinstance(k, str) and HEX.match(k)]
        done = 0
        with self._write() as c:
            for i in range(0, len(keys), IN_MOST):
                done += c.execute(delete(ATTEMPTS).where(ATTEMPTS.c.key.in_(keys[i:i + IN_MOST]))).rowcount
        return done

    def attempt_keys_of(self, organisation, name):
        """F-9 (Q-5): the keys of the counts a sign-in under organisation and name keeps, the page's and the API's."""
        return [self._attempt_keys("-", organisation, name, api)["account"] for api in (False, True)]

    @_guarded
    def key_ids(self, limit=BATCH_MOST):
        """F-2: the customers' keys' identifiers the directory keeps - [(tenant, key_id)] by id - so that an act ties a
        key folder to the installation."""
        _limit(limit)
        with self._read() as c:
            return [(r.tenant, r.key_id) for r in c.execute(select(CUSTOMER_KEYS).order_by(CUSTOMER_KEYS.c.tenant)
                                                            .limit(limit))]

    @_guarded
    def sessions_bound(self, tenant, limit=BATCH):
        """Decision 7: the operators' sessions bound to the customer now - [{digest, operator, role}] - each left before
        its store is detached."""
        _tenant(tenant), _limit(limit)
        s = OPERATOR_SESSIONS
        with self._read() as c:
            return [dict(r._mapping) for r in c.execute(select(s.c.digest, s.c.operator, s.c.role).where(
                s.c.tenant == tenant).order_by(s.c.digest).limit(limit))]

    @_written
    def customer_key_replace(self, tenant, key_id):
        """E-5 (`raqib2 server customer-key`, alone): the identifier of a customer's key made anew at the machine, kept
        in place of the one before. Returns whether the directory names the customer."""
        _tenant(tenant)
        if not isinstance(key_id, str) or not re.fullmatch(r"[0-9a-f]{%d}" % KEY_ID, key_id):
            raise StoreError("key_id: %d hexadecimal digits" % KEY_ID)
        k = CUSTOMER_KEYS
        with self._write() as c:
            self._lock_installation(c)
            if c.execute(select(CUSTOMERS.c.tenant).where(CUSTOMERS.c.tenant == tenant)).first() is None:
                return False
            c.execute(delete(k).where(k.c.tenant == tenant))
            c.execute(insert(k).values(tenant=tenant, key_id=key_id))
            return True

    @_guarded
    def owed_tenants(self, limit=BATCH):
        """A-15: the customers owed a line, each once, at most limit."""
        _limit(limit)
        with self._read() as c:
            return list(c.execute(select(OWED.c.tenant).group_by(OWED.c.tenant).order_by(OWED.c.tenant)
                                  .limit(limit)).scalars())


for _name in TENANT_FIRST:
    setattr(Directory, _name, _refused_here(_name, ELSEWHERE_DIRECTORY))
for _name in ("provider_tenants", "timer_tenants", "tenant_add", "customer_add", "first_run_take", "operator_leave",
              "operator_enter_one", "customer_code_make", "customer_code_withdraw"):
    setattr(Directory, _name, _refused_here(_name, "asked of the installation (store.Stores), not of its directory alone"))


def stores_folder(path):
    """Decision 1: the folder of the customers' stores beside a SQLite directory at path - stores/ beside the
    installer's raqib2.db, <its file's name>.stores/ beside any other (so that two directories in one folder, a copy's
    and its source's, never share one)."""
    name = os.path.basename(path)
    if name.endswith(SPLIT_SUFFIX):   # a split's directory being made takes the folder of the name it will take
        name = name[:-len(SPLIT_SUFFIX)]
    folder = STORES_FOLDER if name == STORE_FILE else name + "." + STORES_FOLDER
    return os.path.join(os.path.dirname(os.path.abspath(path)), folder)


SPLIT_SUFFIX = ".split-new"   # decision 4: on SQLite the split's directory beside the old store, until it agrees


def _held(engine):
    """Decision 9: what a database holds - "directory", "single" (every organisation in one store, held before the
    split), "customer" (one customer's store), "empty", or StoreError (another's tables, or ours without a form)."""
    names = set(inspect(engine).get_table_names())
    if DIRECTORY.name in names:
        return "directory"
    if SCHEMA.name in names:
        return "single" if FIRST_RUN.name in names else "customer"
    if names & ({t.name for t in metadata.sorted_tables} | set(DIRECTORY_TABLES)):
        raise StoreError("the database holds tables of the store but no schema version")
    if names:
        raise StoreError("the database holds another's tables, and no store")
    seen = inspect(engine)   # N-6 (Q-11): no table, but a view or a sequence of another's - never a database of none
    if seen.get_view_names() or (engine.dialect.name == "postgresql" and seen.get_sequence_names()):
        raise StoreError("the database holds no table but another's schema (a view or a sequence), and no store")
    return "empty"


# what is run again where a directory's mark was left on it (ADR-0028 B-4: a making's too)
AGAIN = {SPLIT_MARK: "run raqib2 server split-store again",
         MADE_MARK: "run raqib2 server init again, %d seconds after it was begun or later: it begins again, "
                    "and removes what was begun before - on a database server, at the address given it then "
                    "alone" % MAKING_SECONDS}


def _directory_form(engine, marks=()):
    """The directory's form, read alone: refused where marked (but by a mark in marks), or newer than this code."""
    with engine.connect() as c:
        rows = list(c.execute(select(DIRECTORY.c.version, DIRECTORY.c.mark)))
    if len(rows) != 1:
        raise StoreError("the directory's form table holds %d rows, not one" % len(rows))
    version, mark = rows[0]
    if mark is not None and mark not in marks:
        raise StoreError("the directory is marked as %s, and what marked it did not end: refused (%s)" % (
            _mark_kind(mark), AGAIN.get(_mark_kind(mark), "copy again into an empty database")))
    if version > DIRECTORY_VERSION:
        raise StoreError("the directory is of the form %d, newer than this code knows (%d): refused" % (
            version, DIRECTORY_VERSION))
    if version < DIRECTORY_VERSION:
        raise Older("the directory is of the form %d, older than this number's (%d): nothing was changed. It is moved "
                    "forward by `%s` alone" % (version, DIRECTORY_VERSION, MOVE_COMMAND))
    missing = set(DIRECTORY_TABLES) - set(inspect(engine).get_table_names())
    if missing:
        raise StoreError("the directory is of the form %d but %d of its tables are not there" % (version, len(missing)))
    return version


# ADR-0028 A-4, B-4: the marks written first - a split's; a customer's adding's, and an installation's making's
MARKED_FIRST = (SPLIT_MARK, MADE_MARK)


def _mark_kind(mark):
    """C-6: a mark without its time: MADE_MARK of a making's, which holds when it was begun; else as it is."""
    return MADE_MARK if isinstance(mark, str) and mark.startswith(MADE_MARK + " ") else mark


def _database_now(c):
    """C-6: the time now by the database's own clock, on the connection c, in the one written form (this
    module reads no clock). SQLite's is the machine's; PostgreSQL's the server's. Of the others NOT tested:
    their session's."""
    if c.dialect.name == "sqlite":
        return c.execute(select(func.strftime("%Y-%m-%dT%H:%M:%fZ", "now"))).scalar()
    now = c.execute(select(func.clock_timestamp() if c.dialect.name == "postgresql" else
                           func.current_timestamp())).scalar()
    now = now - now.utcoffset() if now.utcoffset() else now
    return "%s.%03dZ" % (now.strftime("%Y-%m-%dT%H:%M:%S"), now.microsecond // 1000)


def _mark_age(c, mark):
    """C-6: how many seconds ago a making's mark was written, by the same clock that wrote it; None where it
    holds no time (an older number's)."""
    begun = mark[len(MADE_MARK) + 1:] if isinstance(mark, str) else ""
    return (millis(_database_now(c)) - millis(begun)) // 1000 if TIME_FORM.match(begun) else None


def _young_refused(age):
    """C-6: BeingMade where a making was begun less than MAKING_SECONDS ago, or a clock set back by less. D-4:
    a time ahead of the clock is said as that, and the wait is the true one: until the clock has passed it by
    MAKING_SECONDS."""
    if age is not None and abs(age) < MAKING_SECONDS:
        refused = BeingMade("a making %s and may still be running: nothing was removed or made; run this again "
                            "in %d seconds, when it is taken as left" % (
                                "was begun there %d seconds ago" % age if age >= 0 else
                                "there holds a time %d seconds ahead of the clock it is read by" % -age,
                                MAKING_SECONDS - age))
        refused.seconds = MAKING_SECONDS - age
        raise refused


def _marked_first(engine, table, row, marked=None):
    """ADR-0028 A-4, B-4: a split's or a making's mark written first, in the first thing it makes - the one
    table that carries it and its row, both or neither (on SQLite a transaction begun by name, HELD's own
    statement: its driver begins none before a table is made). What the database fails after it, the next run
    finds by the mark, and removes it. C-6: a making's mark holds when it was begun, by the database's clock.
    marked: a list that takes the mark as it is written."""
    column = "mark" if "mark" in row else "copying"
    with engine.begin() as c:
        if engine.dialect.name == "sqlite":
            _by_hand(c, "HELD", "sqlite")
        if row[column] == MADE_MARK:
            row = dict(row, **{column: "%s %s" % (MADE_MARK, _database_now(c))})
        table.create(c)
        c.execute(insert(table).values(**row))
    if marked is not None:
        marked.append(row[column])


def _no_byte(path):
    """ADR-0028 B-4: whether a file of no byte is at path - what a run stopped before its first write was kept
    leaves: not yet made. Never a link, and never a file that holds a byte."""
    try:
        return not os.path.islink(path) and os.path.isfile(path) and os.path.getsize(path) == 0
    except OSError:
        return False


def _unmade(url):
    """ADR-0028 A-4, B-4: where that first write failed, the SQLite file this run had just made for it holds
    no byte, and so no mark: taken away by the run that made it (each caller had seen that none was there, or
    one of no byte). A file that holds anything is not touched here."""
    parsed = _url(url)
    if parsed.get_backend_name() != "sqlite" or parsed.database in (None, "", ":memory:"):
        return
    try:
        if _no_byte(parsed.database):
            os.unlink(parsed.database)
    except OSError:
        pass


def _naming(place, work):
    """ADR-0028 B-4: work(), its refusal naming the file or the database it speaks of (place; None: not named),
    of the same kind and with what else it carries."""
    try:
        return work()
    except StoreError as exc:
        if place is not None:
            exc.args = ("%s: %s" % (place, exc),)
        raise


def _directory_made(engine, mark=None, marked=None):
    row = {"one": 1, "version": DIRECTORY_VERSION, "mark": mark}
    if mark in MARKED_FIRST:
        _marked_first(engine, DIRECTORY, row, marked)
    with engine.begin() as c:
        directory_metadata.create_all(c)   # a table that is there is passed over
        if mark not in MARKED_FIRST:
            c.execute(insert(DIRECTORY).values(**row))
    return DIRECTORY_VERSION


DIRECTORY_TAKEN = ("the directory no longer holds the mark of this making: another took its place; this one's "
                   "code is no code of it, and none is shown")


def _directory_unmarked(engine, mark):
    """ADR-0028 B-4: the mark of a making taken off the directory, last - its own mark (C-6), and no other's."""
    with engine.begin() as c:
        done = c.execute(update(DIRECTORY).where(DIRECTORY.c.one == 1, DIRECTORY.c.mark == mark).values(
            mark=None))
        if done.rowcount != 1:
            raise Taken(DIRECTORY_TAKEN)


def _customer_form(engine, tenant, marks=()):
    """Decision 1: one customer's store at this form, holding that tenant's row and no other's."""
    held = _held(engine)
    if held == "empty":
        raise Empty("the database holds no store")
    if held != "customer":
        raise StoreError("the database holds no customer's store")
    names = set(inspect(engine).get_table_names())
    with engine.connect() as c:
        rows = list(c.execute(select(SCHEMA.c.version, SCHEMA.c.copying)))
        tenants = list(c.execute(select(TENANTS.c.tenant).limit(2)).scalars()) if TENANTS.name in names else []
    if len(rows) != 1:
        raise StoreError("the schema's version table holds %d rows, not one" % len(rows))
    version, mark = rows[0]
    if mark is not None and _mark_kind(mark) not in marks:
        raise Marked("the store is marked as %s: refused" % _mark_kind(mark))
    if version > VERSION:
        raise StoreError("the schema is version %d, newer than this store knows (%d): refused" % (version, VERSION))
    if version < VERSION:
        raise Older("the store is of the form %d, older than this number's (%d): nothing was changed. It is moved "
                    "forward by `%s` alone" % (version, VERSION, MOVE_COMMAND))
    missing = {t.name for t in metadata.sorted_tables} - names
    if missing:
        raise StoreError("the schema is version %d but %d of the store's tables are not there" % (version, len(missing)))
    if tenants != [tenant]:
        raise Another("the store holds no row of this customer's own, or another's")
    return version


class Marked(StoreError):
    """A customer's store marked as being made, copied or split, and not ended."""


class Another(StoreError):
    """A customer's store that holds another tenant's row, or none."""


class _Raw:
    """ADR-0023 P-3: an engine of the database library not yet a customer's store, closed as one is."""

    def __init__(self, engine):
        self.close = engine.dispose


def _customer_open(url, tenant, read_only=False, copying=False, bound=None, marks=(), refused=None):
    """Decision 1: the customer's store at url, of its one tenant; a SQLite file that is not there is not made.
    Amendment A-2: the connections that read its form are counted against the installation's bound too. P-3 (Q-15):
    refused(tenant, engine), the router's one counting road (_refused_closed), closes the engine of a form refused."""
    _held_file(url)
    if bound is not None and not bound.acquire(timeout=POOL_WAIT):
        raise Busy(BUSY_SAID)
    try:
        engine = _engine(url, customer=True)
        try:
            version = _guard(lambda: _customer_form(engine, tenant, marks))
        except BaseException:
            refused(tenant, engine) if refused is not None else engine.dispose()
            raise
    finally:
        if bound is not None:
            bound.release()
    return CustomerStore(engine, version, tenant, read_only=read_only, copying=copying, bound=bound)


def _customer_made(url, tenant, name, suffix, at, mark, copying=False, bound=None, refused=None):
    """Decision 5: a customer's store made in an empty database, marked (MADE_MARK; a copy's or a split's mark), its
    one tenant row in it where name is given (a copy puts it as it was held). C-10: counted against the bound. P-3:
    refused, as in _customer_open, closes the engine of a making that failed. ADR-0028 D-4: on a database server
    an address that cannot be reached, or whose database is not empty, is named at a making's first run too."""
    marked, place = [], named(url) if mark == MADE_MARK and kind(url) != "sqlite" else None
    if bound is not None and not bound.acquire(timeout=POOL_WAIT):
        raise Busy(BUSY_SAID)
    try:
        engine = _naming(place, lambda: _engine(url, customer=True))
    except BaseException:
        if bound is not None:
            bound.release()
        raise
    try:
        def work():
            seen = inspect(engine)   # ADR-0023 O-3: "empty" read as every road reads it (_held) - no table, and no
            if seen.get_table_names() or seen.get_view_names() or (   # view or sequence of another's in the default
                    engine.dialect.name == "postgresql" and seen.get_sequence_names()):   # schema
                raise StoreError("%sthe database given for the customer's store is not empty (a table, a view "
                                 "or a sequence of its default schema): nothing was written" % (
                                     "" if place is None else place + ": "))
            form = {"one": 1, "version": VERSION, "copying": mark}
            if mark in MARKED_FIRST:   # ADR-0028 A-4, B-4
                _marked_first(engine, SCHEMA, form, marked)
            with engine.begin() as c:
                metadata.create_all(c)
                if mark not in MARKED_FIRST:
                    c.execute(insert(SCHEMA).values(**form))
                if name is not None:
                    c.execute(insert(TENANTS).values(tenant=tenant, key=name_key(name), name=name, made=at,
                                                     suffix=suffix, factor=0))
        _guard(work)
    except BaseException:
        refused(tenant, engine) if refused is not None else engine.dispose()
        raise
    finally:
        if bound is not None:
            bound.release()
    s = CustomerStore(engine, VERSION, tenant, copying=copying, bound=bound)
    s.making = marked[0] if marked and mark == MADE_MARK else None   # ADR-0028 C-6: its own mark, word for word
    s.made_in = _file_of(engine)
    return s


ANOTHER_MAKING = ("another making of it took the place of this one, or finished it: this one's code is no code "
                  "of it, and none is shown")
BEGUN_ENDED = ("the making begun before was finished, or taken away, by another run meanwhile: this one made "
               "nothing, and shows no code")


def _unmarked(s):
    """Decision 5: the mark taken off a customer's store, last. ADR-0028 C-6: of one this process made, its
    own mark alone, or none at all (a console's start took it off: it finished it); where another making's is
    there, or (D-5) its file is another's, refused (Taken)."""
    own = getattr(s, "making", None)

    def work():
        with s._engine.begin() as c:
            where = [SCHEMA.c.one == 1]
            if own:
                where.append(or_(SCHEMA.c.copying == own, SCHEMA.c.copying.is_(None)))
            if c.execute(update(SCHEMA).where(*where).values(copying=None)).rowcount != 1 and own:
                raise Taken(ANOTHER_MAKING)
    _ended(s._engine, s.made_in, work, ANOTHER_MAKING) if own else _guard(work)
    s._copying = False


def _nobody():
    """A store of no tenant, in memory: a tenant the directory does not name is answered as the store held before
    answered it - nothing found, every write refused (Unknown) - by the same calls."""
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    sa_event.listen(engine, "connect", _pragmas)   # A-14: every engine the code makes, this one too
    with engine.begin() as c:
        metadata.create_all(c)
        c.execute(insert(SCHEMA).values(one=1, version=VERSION, copying=None))
    return CustomerStore(engine, VERSION, None, read_only=True, nobody=True)


def _why(exc):
    """Decision 4: why a customer's store is not served, in one word of WHY."""
    if isinstance(exc, Empty):
        return "missing"
    if isinstance(exc, Older):
        return "older"
    if isinstance(exc, Marked):
        return "marked"
    if isinstance(exc, Another):
        return "another"
    return "unreadable"


def _routed(name):
    method = getattr(Store, name)

    @functools.wraps(method)
    def routed(self, *args, **kwargs):
        tenant = args[0] if args else kwargs.get("tenant")
        with self._calling(tenant):   # H-3 (S-2): counted from before its store is found to the call's end
            return getattr(self._store_of(tenant), name)(*args, **kwargs)
    return routed


def _directory_said(name):
    method = getattr(Directory, name, None) or getattr(Store, name)

    @functools.wraps(method)
    def said(self, *args, **kwargs):
        return getattr(self._directory, name)(*args, **kwargs)
    return said


ROUTER_DIRECTORY = ("provider", "provider_add", "provider_take", "operator", "operator_add", "operators",
                    "operator_session_add", "operator_session", "operator_session_used", "operator_session_end",
                    "operator_enter", "operator_entries", "operator_sessions_lapsed", "copy_entered", "operator_remove",
                    "operator_factor_off", "operator_factor_pending_clear", "operator_code_add", "operator_code_open",
                    "operator_code_take", "operator_codes", "operator_code_withdraw", "installation_record_add",
                    "installation_record", "installation_record_check", "installation_record_reading",
                    "operator_factor_begin", "operator_factor_confirm", "operator_factor_use", "provider_time",
                    "provider_time_set", "copy_own_rows", "copy_own_put", "attempt", "attempt_passed",
                    "customer_code", "tenant_named", "tenant_signing", "directory", "first_run_open", "owed")


class Stores:
    """ADR-0023 decision 1: the installation - its directory, and one store for each customer, found by the directory
    and opened on first use. Every call of a tenant goes to that tenant's own store (TENANT_FIRST), every call of the
    installation's to the directory, and no transaction spans two (decision 5). A tenant the directory does not name is
    answered by a store of no tenant (nothing found, nothing written); a customer whose store is not served by NotServed,
    and no other waits for it (decision 4, E). Open engines are bounded (OPEN_MOST, the least used closed first; IDLE_MOST
    unused, closed at the timer's sweep), and on a server of the database's own every customer's connection at once
    (CONNECTIONS_MOST). made(tenant, suffix): the URL of an empty database for a new customer, where the directory is
    not SQLite (the machine's, named by a command: ruled, B)."""

    def __init__(self, directory, url, made=None, walk=True):
        self._directory = directory
        self._url, self._made = url, made
        self.kind, self.version = directory.kind, VERSION   # every customer's store is of this form, or not served
        self.directory_version = directory.version
        parsed = _url(url)
        self._file = (os.path.abspath(parsed.database) if self.kind == "sqlite" and
                      parsed.database not in (None, "", ":memory:") else None)
        self._folder = os.path.dirname(self._file) if self._file is not None else None
        self._lock = threading.RLock()
        self._open = collections.OrderedDict()   # tenant -> its CustomerStore, the least used first
        self._used = {}                          # tenant -> the millisecond of the sweep it was last used at
        self._at = 0                             # the last sweep's millisecond (the timer's; no clock is read here)
        self._rows = {}                          # tenant -> its directory row, as read
        self._unserved = {}                      # tenant -> the word of WHY its store is not served
        self._nobody = None
        self._strangers = collections.OrderedDict()   # A-6: tenant -> the sweep it was last asked at (named by none)
        self._bound = threading.BoundedSemaphore(CONNECTIONS_MOST) if self.kind != "sqlite" else None
        self._unreachable = {}   # A-2: tenant -> the timer's passes in a row its database was not reached at
        self._changes = []       # A-3: (kind, tenant, why) - "not served" or "served again" - to be said with a time
        self._running = {}       # H-3 (S-2): tenant -> the calls on its store running now (the let-go mark waits)
        self._here = threading.local()   # I-1: this thread's own counts - a store is given only inside one of them
        self._parked = {}        # I-1, K-2: tenant -> engines taken out while a call ran on them, closed at its last call's
        self._users = {}         # K-2: engine -> the calls running now that were given it (closed at the last one's end)
        self._closing = {}       # M-5: engine -> its tenant, taken out and being closed now (counted until it returned)
        self._unclosed = 0       # M-5: engines whose close failed - counted as not closed, said where the open ones are
        self._unclosed_of = {}   # N-3: tenant -> its engines whose close failed: no let-go mark for it while this runs
        self._open_most = OPEN_MOST
        after = None
        while walk:   # decision 4, E: each customer's store looked at once at the opening; one not served is said
            rows = directory.customer_rows(after=after, limit=min(BATCH, BATCH_MOST))
            for row in rows:
                if row["state"] in REMOVED:   # decision 7: answered as a tenant no directory names; no store opened
                    continue
                if row["state"] == "not served":   # A-3: the state kept: said again only where it changes
                    self._unserved[row["tenant"]] = row["why"] or "not served"
                    continue
                if row["state"] == BEING_MADE:   # A-7: finished where its store is whole, else a finding
                    if not self.read_only and self._made_finished(row):
                        continue
                    self._not_serve(row["tenant"], BEING_MADE)
                    continue
                try:
                    with self._calling(row["tenant"]):   # I-1: the walk's own look, counted as every call is
                        self._store_of(row["tenant"])
                except (NotServed, Busy):
                    pass
            if len(rows) < min(BATCH, BATCH_MOST):
                break
            after = rows[-1]["tenant"]

    def open_most(self, most):
        """Amendment A-4: the stores open at once, lowered so that ten connections of each fit the process's files."""
        if isinstance(most, bool) or not isinstance(most, int) or most < 1:
            raise StoreError("most: a number of stores")
        self._open_most = min(OPEN_MOST, most)
        return self._open_most

    def _not_serve(self, tenant, why):
        """A-3: a customer turned not served - kept in memory now, said (its directory state, a finding of the
        installation, a line of its record and of the log) at the next changes() of the console's or the timer's."""
        with self._lock:
            if self._unserved.get(tenant) == why:
                return
            self._unserved[tenant] = why
            self._changes.append(("not served", tenant, why))
        with self._lock:   # K-2: taken out; closed now only where no call runs on it, else at its last call's end
            gone = self._out(tenant, self._open.pop(tenant, None))
        self._close_each(gone)

    def _made_finished(self, row, giving=None, where=None):
        """A-7: a customer `being made` at a start, finished where its store is whole (its mark taken off, its row
        serving). Returns whether it was. I-1: counted from its opening to its keeping; I-3: closed where not
        kept. ADR-0028 D-5, D-1: giving and where, of an adding run again, as customer_state takes them; Taken
        where its row was finished, or taken away, by another meanwhile."""
        with self._calling(row["tenant"]):
            try:
                own = _customer_open(self.where(row), row["tenant"], bound=self._bound, marks=(MADE_MARK,),
                                     refused=self._refused_closed)
            except StoreError:
                return False
            try:
                _unmarked(own)
                ended = self._directory.customer_state(row["tenant"], SERVING, giving=giving, where=where)
            except StoreError:
                self._unkept_closed(row["tenant"], own)   # O-4: through the one counting road
                return False
            except BaseException:
                self._unkept_closed(row["tenant"], own)
                raise
            if not ended and giving is not None:
                self._unkept_closed(row["tenant"], own)
                raise Taken(BEGUN_ENDED)
            self._kept(row["tenant"], own)
            return True

    @property
    def read_only(self):
        return self._directory.read_only

    @property
    def copying(self):
        return self._directory.copying

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()

    def close(self):
        """Let go of every database's connections; reads and writes nothing."""
        with self._lock:
            taken = list(self._open.items()) + [(t, held) for t, parked in self._parked.items() for held in parked]
            self._open = collections.OrderedDict()
            self._parked, self._users = {}, {}   # K-2: those taken out are closed at the console's stop too
            nobody, self._nobody = self._nobody, None
            opened = [held for _t, held in taken]
            opened += [held for held in self._closing if not any(held is one for one in opened)]   # N-1: and those
            for tenant, held in taken:   # counted as closing whose close has not come (closed twice at worst: a second
                self._closing[held] = tenant   # close of a closed engine does nothing)
        try:   # M-5: each closed in its turn, whatever the one before did
            self._close_each(opened + ([nobody] if nobody is not None else []))
        finally:
            self._directory.close()

    # the route

    def where(self, row):
        """Decision 1: the URL of a customer's store, from its directory row - on SQLite a path under the directory's
        own folder."""
        if self.kind == "sqlite":
            if self._folder is None:
                raise StoreError("a directory in memory has no folder for its customers' stores")
            return "sqlite:///" + os.path.join(self._folder, *row["store"].split("/"))
        return row["store"]

    @contextlib.contextmanager
    def _calling(self, tenant):
        """H-3 (S-2): a call on a customer's store, counted while it runs - from before its row or engine is read to its
        end - so that the timer's pass writes the let-go mark only where none is running. I-1: counted in this thread's
        own counts too: the console gives (_store_of) or keeps (_kept) a customer's store only inside one."""
        key = tenant if isinstance(tenant, str) else None
        mine = self._mine()
        with self._lock:
            self._running[key] = self._running.get(key, 0) + 1
        mine[key] = mine.get(key, 0) + 1
        try:
            yield
        finally:
            given = None
            if mine.get(key, 1) > 1:
                mine[key] -= 1
            else:
                mine.pop(key, None)
                given = self._given().pop(key, None)   # K-2: the engine this call was given, let go at its end
            with self._lock:
                closing = self._ungiven(given) if given is not None else []
                left = self._running.get(key, 1) - 1
                if left > 0:
                    self._running[key] = left
                else:
                    self._running.pop(key, None)
            self._close_each(closing)   # K-2: an engine taken out while this call ran on it, closed at its last call's end

    def _mine(self):
        held = getattr(self._here, "counted", None)
        if held is None:
            held = self._here.counted = {}
        return held

    def _given(self):
        """K-2: this thread's calls' engines - {tenant: the one engine its running call was given}."""
        held = getattr(self._here, "given", None)
        if held is None:
            held = self._here.given = {}
        return held

    def _give(self, tenant, engine):
        """K-2 (under the lock): engine given to this thread's running call on the customer's store - counted among its
        users until that call ends. A call holds one engine of a customer: one it held before is let go. Returns the
        engines to be closed (one let go that was taken out and has no call left)."""
        given = self._given()
        was = given.get(tenant)
        if was is engine:
            return []
        given[tenant] = engine
        self._users[engine] = self._users.get(engine, 0) + 1
        return self._ungiven(was) if was is not None else []

    def _ungiven(self, engine):
        """K-2 (under the lock): a call that was given engine ended. Where no call is left on it and it was taken out,
        it is the caller's to close now: [engine]; else []."""
        left = self._users.get(engine, 1) - 1
        if left > 0:
            self._users[engine] = left
            return []
        self._users.pop(engine, None)
        for tenant, parked in list(self._parked.items()):
            if any(held is engine for held in parked):
                parked[:] = [held for held in parked if held is not engine]
                if not parked:
                    del self._parked[tenant]
                return self._to_close(tenant, [engine])
        return []

    def _to_close(self, tenant, engines):
        """M-5 (under the lock): engines taken out to be closed by the caller outside the lock - counted with those taken
        out (parked()) until each close has returned, so that no let-go mark is written while one is closing."""
        for engine in engines:
            self._closing[engine] = tenant
        return engines

    def _close_each(self, engines):
        """M-5: each engine closed in its turn, whatever the one before did; one whose close fails is said in the journal
        (naming no customer) and counted as not closed (unclosed()); each is no longer counted as closing once its close
        returned. Returns how many were closed."""
        done, fault = 0, None
        for engine in engines:
            try:
                engine.close()
                done += 1
            except Exception as exc:   # said and counted; the next is closed all the same
                LOG.error(LOG_UNCLOSED, type(exc).__name__)
                self._unclosed_one(engine)
            except BaseException as exc:   # the next is closed all the same; raised after
                fault = fault if fault is not None else exc
                self._unclosed_one(engine)
            finally:
                with self._lock:
                    self._closing.pop(engine, None)
        if fault is not None:
            raise fault
        return done

    def _unkept_closed(self, tenant, engine):
        """ADR-0023 O-4 (Q-21; N-3 made whole): an engine opened and closed without being kept (a making finished, a
        store looked at, a store still serving read, a refusal) closed through the one counting road - counted as
        closing against its customer until its close returned; a close that fails is said in the journal (naming no
        customer) and counted, and holds back that customer's let-go mark (N-3). Whether it was closed."""
        with self._lock:
            self._to_close(tenant, [engine])
        return self._close_each([engine]) == 1

    def _refused_closed(self, tenant, engine):
        """P-3 (Q-15): the engine of an opening whose form is refused, of a making that failed or of a making dropped -
        never a customer's store yet - closed through the same one counting road."""
        return self._unkept_closed(tenant, _Raw(engine))

    def _unclosed_one(self, engine):
        """M-5, N-3: an engine whose close failed - counted as not closed, and against its customer (in memory alone,
        named in no journal): no let-go mark is written for that customer while this console runs."""
        with self._lock:
            self._unclosed += 1
            tenant = self._closing.get(engine)
            if tenant is not None:
                self._unclosed_of[tenant] = self._unclosed_of.get(tenant, 0) + 1

    def _out(self, tenant, engine):
        """K-2 (under the lock): an engine taken out of the table (popped by the caller) - given to no call again; to be
        closed now where no call runs on it ([engine], the caller closes it outside the lock), else kept apart and
        closed at the end of the last call running on it ([])."""
        if engine is None:
            return []
        if self._users.get(engine):
            self._parked.setdefault(tenant, []).append(engine)
            return []
        return self._to_close(tenant, [engine])

    def _parked_free(self):
        """K-2 (under the lock): every engine taken out with no call left on it, whatever its customer's row says now
        (attached again too) - taken off the list, for the caller to close."""
        free = []
        for tenant, parked in list(self._parked.items()):
            kept = [held for held in parked if self._users.get(held)]
            free += self._to_close(tenant, [held for held in parked if not self._users.get(held)])
            if kept:
                self._parked[tenant] = kept
            else:
                del self._parked[tenant]
        return free

    def _counted(self, tenant):
        """I-1: refused (Uncounted) unless this thread counts a call on the customer's store now - the count is kept
        where the store is given, not by each method's own care."""
        if not self._mine().get(tenant if isinstance(tenant, str) else None):
            raise Uncounted("a customer's store was taken outside the count of the calls running on it (ADR-0023 I-1): "
                            "a fault of the code; nothing was read or written")

    def running(self, tenant):
        """H-3 (S-2): how many calls on the customer's store run now."""
        with self._lock:
            return self._running.get(tenant, 0)

    def _serving_still(self, tenant, s):
        """H-3 (S-2): the row's state read again after its store is opened and before its engine is kept: where it is no
        longer served (detached between), the engine is closed and never kept. Whether it is still served. I-3 (S-7):
        where the read itself fails, the store is closed before the failure goes on."""
        try:
            row = self._directory.customer_row(tenant)
        except BaseException:
            self._unkept_closed(tenant, s)   # O-4: through the one counting road
            raise
        if row is not None and row["state"] == SERVING:
            return True
        self._unkept_closed(tenant, s)
        return False

    def _store_of(self, tenant):
        self._counted(tenant)   # I-1: inside the count, or refused
        _tenant(tenant)
        closing = []
        with self._lock:
            held = self._open.get(tenant)
            mine = self._given().get(tenant)   # K-2: the engine this call was given before, if any
            if held is not None and (mine is None or mine is held):
                self._open.move_to_end(tenant)
                self._used[tenant] = self._at
                closing = self._give(tenant, held)
            unserved = self._unserved.get(tenant)
        if held is not None and (mine is None or mine is held):
            self._close_each(closing)
            return held
        if mine is not None:   # M-6: this call's own engine, taken out while it ran - given to it again whatever its row
            return mine        # says now, before the table of customers not known is read (one engine for one call)
        with self._lock:
            if tenant in self._strangers:   # A-6: a tenant named by none, kept as an open store is - no read again
                self._strangers.move_to_end(tenant)
                self._strangers[tenant] = self._at
                return self._nobody_store()
        if unserved is not None:
            raise NotServed("the customer is not served: %s (ADR-0023 decision 4); its calls are answered busy until "
                            "it is" % WHY.get(unserved, unserved))
        row = self._directory.customer_row(tenant)   # A-6: one read of the directory, named or not, before a store
        if row is None:
            with self._lock:   # A-6: bounded apart from the engines (a stranger's ids never close a customer's)
                self._strangers[tenant] = self._at
                while len(self._strangers) > STRANGERS_MOST:
                    self._strangers.popitem(last=False)
            return self._nobody_store()
        if row["state"] in REMOVED:   # decision 7 (E-7): detached or destroyed - the one refusal, as a tenant named
            with self._lock:           # by none is answered (A-6: kept as one, no read again until the timer's pass
                self._strangers[tenant] = self._at   # finds it attached)
                while len(self._strangers) > STRANGERS_MOST:
                    self._strangers.popitem(last=False)
            return self._nobody_store()
        with self._lock:
            self._rows[tenant] = row
        if row["state"] != SERVING:
            self._not_serve(tenant, row["why"] or row["state"])
            raise NotServed("the customer is not served: %s (ADR-0023 decision 4)" % WHY.get(row["state"], row["state"]))
        try:
            s = _customer_open(self.where(row), tenant, read_only=self.read_only, copying=self.copying,
                               bound=self._bound, marks=(MARK, SPLIT_MARK) if self.copying else (),
                               refused=self._refused_closed)
        except Unreachable:   # A-2: busy now; not served only where not reached at two passes in a row
            with self._lock:
                self._unreachable.setdefault(tenant, 0)
            raise Busy(BUSY_SAID) from None
        except Busy:
            raise
        except StoreError as exc:
            self._not_serve(tenant, _why(exc))
            raise NotServed("the customer is not served: %s (ADR-0023 decision 4); its calls are answered busy until "
                            "it is" % WHY[_why(exc)]) from None
        with self._lock:
            self._unreachable.pop(tenant, None)
        if not self._serving_still(tenant, s):   # H-3 (S-2): detached while it was opened - answered as one named by none
            with self._lock:
                self._strangers[tenant] = self._at
                while len(self._strangers) > STRANGERS_MOST:
                    self._strangers.popitem(last=False)
            return self._nobody_store()
        return self._kept(tenant, s)

    def _unreachable_seen(self, tenant):
        """C-4: a connection of a customer's store failed at a call: counted by the timer's passes as the first is."""
        with self._lock:
            self._unreachable.setdefault(tenant, 0)

    def _kept(self, tenant, s):
        try:
            self._counted(tenant)   # I-1: kept only inside the count; a store not kept is closed (I-3)
        except Uncounted:
            self._unkept_closed(tenant, s)   # O-4: through the one counting road
            raise
        s.unreachable = self._unreachable_seen
        with self._lock:
            self._strangers.pop(tenant, None)   # named now
            if tenant in self._open:   # another thread opened it first: one engine each customer
                other = self._open[tenant]
                gone = self._to_close(tenant, [s]) + self._give(tenant, other)
            else:
                self._open[tenant] = s
                self._used[tenant] = self._at
                gone, other = self._give(tenant, s), s
                while len(self._open) > self._open_most:   # K-2: the least used with no call running, else the least
                    old = next((t for t, e in self._open.items() if not self._users.get(e)), None)   # used (it waits
                    old = old if old is not None else next(iter(self._open))   # for its last call's end)
                    held = self._open.pop(old)
                    self._used.pop(old, None)
                    gone += self._out(old, held)
        self._close_each(gone)   # M-5: counted as taken out until each close returned; one failing leaves no other
        return other

    def _nobody_store(self):
        with self._lock:
            if self._nobody is None:
                self._nobody = _nobody()
            return self._nobody

    # decision 4, 5: what the timer and the master page ask of the installation

    def sweep(self, at):
        """Decision 5, the timer's: the time now (no clock is read here); every engine unused for IDLE_MOST closed.
        Returns how many were closed."""
        now_ = millis(at)
        with self._lock:
            self._at = now_
            idle = [t for t, used in self._used.items() if used < now_ - IDLE_MOST * 1000 and t in self._open]
            gone = self._parked_free()   # K-2: any taken out with no call left, whatever its row says
            for t in idle:   # K-2: one a call still runs on is taken out and closed at that call's end
                gone += self._out(t, self._open.pop(t))
                self._used.pop(t, None)
            for t in [t for t, used in self._strangers.items() if used < now_ - IDLE_MOST * 1000]:
                del self._strangers[t]   # A-6: idle as an engine is, and forgotten as it is
        return self._close_each(gone)

    def opened(self):
        """Decision 5: how many customers' engines are open now (in the table; those taken out: parked())."""
        with self._lock:
            return len(self._open)

    def parked(self):
        """K-2: how many engines were taken out of the table while a call ran on them and are not closed yet - each
        closed at the end of the last call running on it; at most one for each call running now. M-5: and those taken
        out whose close has not returned yet, on every road."""
        with self._lock:
            return sum(len(parked) for parked in self._parked.values()) + len(self._closing)

    def unclosed(self):
        """M-5: how many engines' close failed (each said in the journal, naming no customer) - not closed."""
        with self._lock:
            return self._unclosed

    def not_served(self):
        """Decision 4, E: {tenant: the word of WHY} of every customer whose store is not served now."""
        with self._lock:
            return dict(self._unserved)

    def served(self, tenant):
        """Decision 4: None where the customer's store is served (or not yet opened), else the words of why not."""
        with self._lock:
            why = self._unserved.get(tenant)
        return WHY.get(why, why) if why is not None else None

    def recheck(self, run=None):
        """Decision 4, A-2, A-3, the timer's pass: each customer not served looked at again (one served again is a
        change, said by changes()), and each not reached at the last pass tried again - not reached at
        UNREACHABLE_PASSES passes in a row, it is not served (unreachable). C-5: run(kind, tenants, one) runs each
        customer's look apart, by the timer's deadline (None: one after another). Returns the tenants served again."""
        run = run or (lambda kind, tenants, one: {t: ("done", one(t)) for t in tenants})
        got = run("recheck", sorted(self.not_served()), self._looked_again)
        again = [t for t, (kind, value) in sorted(got.items()) if kind == "done" and value]
        with self._lock:
            trying = sorted(self._unreachable)
        run("retry", trying, self._tried_again)
        return again

    def _looked_again(self, tenant):
        """C-5: one customer not served looked at again; whether it is served again. I-1: counted from its first read to
        its end, so that a look run late across a pass holds back that pass's let-go mark."""
        with self._calling(tenant):
            return self._looked(tenant)

    def _looked(self, tenant):
        row = self._directory.customer_row(tenant)
        if row is not None and row["state"] in REMOVED:   # decision 7: detached since - let go, never served again here
            with self._lock:
                self._unserved.pop(tenant, None)
            return False
        if row is None or row["state"] == BEING_MADE:
            return False
        try:
            own = _customer_open(self.where(row), tenant, read_only=self.read_only, bound=self._bound,
                                 refused=self._refused_closed)
        except StoreError:
            return False   # still not served, for the reason it was: nothing said again
        try:
            if self.read_only:   # H-3 (S-2): the row read again after its store is opened, before its engine is kept
                again = self._directory.customer_row(tenant)
                still = again is not None and again["state"] not in REMOVED
            else:   # the write itself judges the row: never out of detached or destroyed
                still = self._directory.customer_state(tenant, SERVING)
        except BaseException:   # I-3 (S-7): a store opened and not kept is closed on every path - O-4: through the
            self._unkept_closed(tenant, own)   # one counting road
            raise
        if not still:
            self._unkept_closed(tenant, own)
            with self._lock:
                self._unserved.pop(tenant, None)
            return False
        with self._lock:
            was = self._unserved.pop(tenant, None)
            self._rows[tenant] = dict(row, state=SERVING, why=None)
            self._changes.append(("served again", tenant, was))
        self._kept(tenant, own)
        return True

    def removed_let_go(self, at):
        """Decision 7, the timer's pass: a customer detached or destroyed at the machine while the console runs is let
        go - its engine closed, nothing of it kept in memory - and one attached again is no longer answered as one named
        by none. F-5: for each detach, once let go, the console's word that it let go is written in its row (at: the
        timer's time; the store reads no clock). Returns how many engines were closed."""
        gone, marking, after = [], [], None
        with self._lock:   # K-2: any engine taken out with no call left is closed at a pass, whatever its row says now
            gone += self._parked_free()
        try:
            while True:
                rows = self._directory.customer_rows(after=after, limit=min(BATCH, BATCH_MOST))
                for row in rows:
                    tenant = row["tenant"]
                    with self._lock:
                        if row["state"] in REMOVED:   # I-1: judged with the count under one lock - a call that ends
                            running = self._running.get(tenant, 0)   # after this keeps nothing (it read it as removed)
                            gone += self._out(tenant, self._open.pop(tenant, None))   # K-2: closed now where no call
                            if not running:   # runs on it, else at its last call's end
                                gone += self._parked_free()
                            for kept in (self._used, self._unserved, self._rows, self._unreachable):
                                kept.pop(tenant, None)
                            self._changes = [change for change in self._changes if change[1] != tenant]
                            if (row["state"] == DETACHED and LET_GO_SAID not in (row["why"] or "") and not
                                    self.read_only and not running and not self._parked.get(tenant)):   # H-3 (S-2),
                                #   I-1, K-2: only where the count is none and nothing of it is held, else at a later pass
                                marking.append(row)
                        elif row["state"] == SERVING:
                            self._strangers.pop(tenant, None)
                if len(rows) < min(BATCH, BATCH_MOST):
                    break
                after = rows[-1]["tenant"]
        except BaseException:   # N-1 (S-1): those already taken out are closed though a later read fails; no mark
            self._close_each(gone)
            raise
        closed = self._close_each(gone)
        for row in marking:   # F-5: written once its engine is closed - the word destroy waits for
            with self._lock:   # M-5: not while an engine of it taken out on another road is still being closed; N-3:
                if any(t == row["tenant"] for t in self._closing.values()) or self._unclosed_of.get(row["tenant"]):
                    continue   # nor while an engine of it is counted as not closed (the console started again writes it)
            self._directory.customer_let_go(row["tenant"], row["why"], at)
        return closed

    def removed(self):
        """Decision 7: {tenant: its state} of every customer detached or destroyed (the directory alone)."""
        out, after = {}, None
        while True:
            rows = self._directory.customer_rows(after=after, limit=min(BATCH, BATCH_MOST))
            out.update({r["tenant"]: r["state"] for r in rows if r["state"] in REMOVED})
            if len(rows) < min(BATCH, BATCH_MOST):
                return out
            after = rows[-1]["tenant"]

    def attempts_forgotten(self, suffix, names):
        """F-9 (Q-5): the sign-in counts kept under a destroyed customer's suffix for its accounts' names, removed."""
        self._writable()
        keys = [k for name in names for k in self._directory.attempt_keys_of(suffix, name)]
        return self._directory.attempts_removed(keys)

    def destroyed_rows(self, limit=BATCH):
        """F-6: the rows kept as destroyed, listed apart (the directory's)."""
        return self._directory.destroyed_rows(limit=limit)

    def destroyed_count(self):
        """H-3 (S-7): how many rows are kept as destroyed - those beyond a list's bound are counted and said."""
        return self._directory.destroyed_count()

    def output_private_set(self, tenant, allowed, at, entry):
        """H-3 (S-3), the master page's write to the customer's own store: the row's state read in the directory just
        before it, inside the call counted as running (S-2). Its own store's transaction cannot hold the directory's row
        (decision 5): the careful side, said in the questions of P10.3d."""
        with self._calling(tenant):   # K-5: the row judged in _own before the write, whether an engine is held or not
            return self._own(tenant).output_private_set(tenant, allowed, at, entry)

    def sso_private_set(self, tenant, allowed, at, entry):
        """H-3 (S-3): as output_private_set."""
        with self._calling(tenant):
            return self._own(tenant).sso_private_set(tenant, allowed, at, entry)

    def _judged_serving(self, tenant):
        """K-5: the row read now - detached or destroyed is Removed (nothing written); else nothing said here."""
        row = self._directory.customer_row(tenant) if isinstance(tenant, str) and TENANT_ID.match(tenant) else None
        if row is not None and row["state"] in REMOVED:
            raise Removed(REMOVED_SAID)

    def _own(self, tenant):
        """I-3 (S-6), K-5: the master page's customer's store, inside the count, for an act that writes in it - the row
        judged first, whether the console holds its engine or not (K-5: nothing is written into a store that is not
        serving): detached or destroyed since the page's read is Removed, as on every other road, never the refusal of
        a customer named by none; and judged again where the store given is no customer's (let go between)."""
        self._judged_serving(tenant)
        s = self._store_of(tenant)
        if s is self._nobody:
            self._judged_serving(tenant)
        return s

    def own_folder(self, tenant):
        """K-8 q-2: the folder of the customer's own store where that store is a file (SQLite): where its policy is
        judged; None on a database server, where no customer has a folder at the console. M-4, N-2: the row read here
        once, on every kind - where it is not serving (detached, destroyed, not named, or not served), Removed: its
        policy is judged nowhere and nothing of it is written."""
        row = self._directory.customer_row(tenant) if isinstance(tenant, str) and TENANT_ID.match(tenant) else None
        if row is None or row["state"] != SERVING:
            raise Removed(REMOVED_SAID)
        if self.kind != "sqlite" or self._folder is None:
            return None
        return os.path.dirname(_url(self.where(row)).database)

    def database_absent(self, url):
        """ADR-0023 I-5 (3): where a customer's database could not be used, whether its server answers that it is not
        there - True; False where the server lists it; None where it cannot be told here (SQLite, whose file is looked
        at apart; a database on another server than the directory's, or one whose server is not named by one host and
        one port in its address and the directory's alike - K-3; the directory's own read failing). Read from the directory's own connection, in the server's list of its databases (no
        statement by hand); nothing changed."""
        if self.kind == "sqlite" or kind(url) != self.kind or self.kind != "postgresql":
            return None
        try:
            mine, theirs = _server(_url(self._url)), _url(url)
        except (StoreError, ValueError):   # K-3: an address that cannot be read names no server that can be told
            return None
        if mine is None or mine != _server(theirs) or not theirs.database:   # K-3: one host and one port, each named
            return None
        try:
            with self._directory._read() as c:
                return c.execute(select(func.count()).select_from(DATABASES).where(
                    DATABASES.c.datname == theirs.database)).scalar() == 0
        except (StoreError, SQLAlchemyError):
            return None

    def database_left(self, said):
        """ADR-0024 F-5: whether a database that a destroy's line named, in the words of named(), is there still by the
        directory's own server - True; False where that server lists none so named; None where it cannot be told here
        (as database_absent says it). Nothing changed."""
        if self.kind != "postgresql":
            return None
        mine = _url(self._url)
        if " on " + said.rpartition(" on ")[2] != " on " + named(self._url).rpartition(" on ")[2]:
            return None
        try:
            with self._directory._read() as c:
                names = list(c.execute(select(DATABASES.c.datname)).scalars())
        except (StoreError, SQLAlchemyError):
            return None
        return any(named(mine.set(database=n).render_as_string(hide_password=False)) == said for n in names)

    def key_ids(self):
        """F-2: the keys' identifiers the directory keeps, [(tenant, key_id)]."""
        return self._directory.key_ids()

    def bound_sessions(self, tenant):
        """Decision 7: the operators' sessions bound to the customer now."""
        return self._directory.sessions_bound(tenant)

    def detach(self, tenant, at):
        """Decision 7 (store-detach): the directory's row kept as detached. Returns whether it was."""
        self._writable()
        return self._directory.customer_detach(tenant, at)

    def attach(self, tenant):
        """Decision 7 (store-attach): a detached customer's row serving again. Returns whether it was."""
        self._writable()
        return self._directory.customer_attach(tenant)

    def destroyed(self, tenant, at):
        """Decision 7 (store-destroy): a detached customer's row kept as destroyed, the day alone."""
        self._writable()
        return self._directory.customer_destroyed(tenant, at)

    def key_replace(self, tenant, key_id):
        """E-5: a customer's key made anew at the machine, its identifier kept in place of the one before."""
        self._writable()
        return self._directory.customer_key_replace(tenant, key_id)

    def act_row(self, suffix):
        """Decision 7: the directory's row of the customer of that suffix (any state), or None."""
        if not isinstance(suffix, str) or not SUFFIX.match(suffix) or suffix == PROVIDER_SUFFIX:
            return None
        tenant = self._directory.tenant_signing(suffix)
        return self._directory.customer_row(tenant) if tenant is not None else None

    def act_store(self, row, read_only=False):
        """Decision 7: a customer's own store opened for an act at the machine, whatever its state but destroyed - apart
        from the router's engines (a detached customer's is never kept there). Raises as an opening does."""
        if row["state"] == DESTROYED:
            raise StoreError("the customer is destroyed: it has no store")
        return _customer_open(self.where(row), row["tenant"], read_only=read_only, bound=self._bound,
                              refused=self._refused_closed)

    def _tried_again(self, tenant):
        """C-5: one customer not reached at the last pass, tried again."""
        try:   # C-4: its engine may be open: a connection is asked of it, as a call would
            with self._calling(tenant):
                self._store_of(tenant).tenant(tenant)
            with self._lock:
                self._unreachable.pop(tenant, None)
        except Busy:
            with self._lock:
                passes = self._unreachable.get(tenant, 0) + 1
                self._unreachable[tenant] = passes
            if passes >= UNREACHABLE_PASSES:
                with self._lock:
                    self._unreachable.pop(tenant, None)
                self._not_serve(tenant, "unreachable")
        except NotServed:
            with self._lock:
                self._unreachable.pop(tenant, None)

    def changes(self, at):
        """Amendment A-3: each change since the last - into "not served", or "served again" - kept in the directory (the
        customer's state and reason; a finding of the installation opened, or ended) and returned to be said by the
        console in the installation's record and its log: [(kind, tenant, suffix, why, first)]. A store opened to be
        read keeps them unsaid."""
        if self.read_only:
            return []
        with self._lock:
            changes = list(self._changes)
        said = []
        for change in changes:
            kind, tenant, why = change
            try:
                row = self._directory.customer_row(tenant)
                suffix = row["suffix"] if row is not None else "-"
                if kind == "not served":
                    if row is not None and row["state"] != BEING_MADE:
                        self._directory.customer_state(tenant, "not served", why)
                    self._directory.finding_open(NOT_SERVED_KIND, tenant, why, at)
                    first = None
                else:
                    ended = self._directory.findings_ended(tenant, NOT_SERVED_KIND, at)
                    first = ended["first"] if ended else None
            except StoreError:   # C-9: a fault of the directory midway leaves this and the rest to the next pass
                break
            with self._lock:   # C-9: taken off the list only after its writes
                self._changes.remove(change)
            said.append((kind, tenant, suffix, why, first))
        return said

    def installation_findings(self, limit=BATCH, open_only=True):
        """A-3: the installation's own findings (the master page's head)."""
        return self._directory.installation_findings(limit=limit, open_only=open_only)

    def customer(self, tenant):
        """Decision 2: the directory's row of a customer - {tenant, name, suffix, state} - or None; nothing of its
        store."""
        row = self._directory.customer_row(tenant)
        return {k: row[k] for k in ("tenant", "name", "suffix", "state")} if row is not None else None

    def owe(self, tenant, who, what, at):
        """Amendment A-17: a line owed to a customer's record where writing it failed (written by the timer's pass)."""
        _tenant(tenant), _text(who, NAME, "who"), _time(at, "at")
        self._writable()
        return self._directory.owe_line(tenant, who, what, at)

    def customer_key(self, tenant):
        """A-9: the identifier of the customer's key kept in the directory (None: none made yet, or no such customer)."""
        return self._directory.customer_key(tenant)

    def customer_key_set(self, tenant, key_id):
        """A-9: the identifier of a customer's key kept where none is; the one kept now returned."""
        self._writable()
        return self._directory.customer_key_set(tenant, key_id)

    def finding(self, kind, tenant, why, at):
        """A-9, decision 6: a finding of the installation opened, or seen again; whether it was opened now."""
        self._writable()
        return self._directory.finding_open(kind, tenant, why, at)

    def finding_ended(self, tenant, kind, at):
        """A-9, decision 6: the open finding of a customer and a kind ended; {first} of it, or None."""
        self._writable()
        return self._directory.findings_ended(tenant, kind, at)

    def counting(self, key):
        """Ruled, D: the installation's key the sign-in counts' digests of names are made with."""
        if not isinstance(key, bytes) or len(key) < COUNT_KEY_BYTES:
            raise StoreError("the counts' key: %d bytes at least" % COUNT_KEY_BYTES)
        self._directory.count_key = key

    # the installation's own, across the directory

    def provider_tenants(self):
        """The provider's own list of tenants: every customer the directory names, by id."""
        out, after = [], None
        while True:   # decision 7: a destroyed customer is no customer: its row (the day alone) is walked by none
            rows = self._directory.customer_rows(after=after, limit=min(BATCH, BATCH_MOST))
            out += [r["tenant"] for r in rows if r["state"] != DESTROYED]
            if len(rows) < min(BATCH, BATCH_MOST):
                return out
            after = rows[-1]["tenant"]

    def timer_tenants(self, after=None, limit=BATCH):
        """ADR-0004 decision 5: the timer's walk - the customers served, by id, after the id given, at most limit
        (decision 4: a customer not served is not walked; its absence is written when it is served again)."""
        _limit(limit)
        out = []
        while True:
            rows = self._directory.customer_rows(after=after, limit=limit)
            for row in rows:
                with self._lock:
                    if row["state"] == SERVING and row["tenant"] not in self._unserved:
                        out.append(row["tenant"])
            if len(out) >= limit or len(rows) < limit:
                return out[:limit]
            after = rows[-1]["tenant"]

    def _place(self, tenant, suffix, where):
        """Decision 1: (the URL of a new customer's store, what the directory keeps of it): on SQLite a file in a
        folder of its own under the directory's folder; else a database made beforehand, named (ruled, B)."""
        if where is not None:
            _address_judged(where)
        if self.kind == "sqlite":
            if where is not None:
                raise StoreError("on SQLite a customer's store is made in its own folder beside the directory")
            if self._folder is None:
                raise StoreError("a directory in memory has no folder for its customers' stores")
            base = stores_folder(self._file)
            folder = os.path.join(base, tenant)
            for made in (base, folder):   # A-18: each folder 0700 by its own making, whatever the umask
                if not os.path.isdir(made):
                    os.mkdir(made, 0o700)
                    os.chmod(made, 0o700)
            relative = "%s/%s/%s" % (os.path.basename(base), tenant, STORE_FILE)
            path = os.path.join(folder, STORE_FILE)
            if os.path.lexists(path) and not _no_byte(path):   # ADR-0028 B-4: of no byte, not yet made
                raise AtItsPlace("a store is there already for that id; nothing was written (%s)" % relative)
            return "sqlite:///" + path, relative
        where = self._address(tenant, suffix, where)
        return where, where

    def _address(self, tenant, suffix, where):
        """On a database server: the address given for a customer's database, made beforehand (ruled, B)."""
        made = self._made or TESTS_MADE
        if where is None and made is not None:
            where = made(tenant, suffix)
        if where is None:
            raise _needs_database(suffix)   # ADR-0028 D-4: the suffix sought, named
        return _address_judged(where)

    def _customer_add(self, tenant, name, at, suffix, code, ends, first, where, aside=None):
        with self._calling(tenant):   # I-1: counted from its first read to its store kept
            return self._added(tenant, name, at, suffix, code, ends, first, where, aside)

    def _begun_before(self, held, tenant, at, suffix, code, ends, where, aside):
        """A-7: an adding of that name begun before, its row being made, met by one run again: finished
        (True), or taken away so that it is begun again (False). ADR-0028 C-6: one begun less than
        MAKING_SECONDS ago, by its row's time and the server's now (at), or by its store's mark and the
        database's clock, is refused and nothing removed. C-4: where (on a database server) is the address
        given now; where the row kept another place, nothing is read or removed there: the row alone is taken
        away, and the older place named in aside. D-1: at the same place too it is connected to by the address
        given now, whole; that is the one kept where it is finished. D-5: the row is taken away, or finished
        with this giving's code, only while it is still being made."""
        _young_refused((millis(at) - millis(held["made"])) // 1000)
        if self.kind == "sqlite":
            where = None   # its own folder beside the directory: no address is given
        elif not _same_place(where, held["store"]):
            self._row_gone(held["tenant"])
            if aside is not None:
                aside.append(named(held["store"]))
            return False
        row = held if where is None else dict(held, store=where)
        with self._calling(row["tenant"]):
            self._made_young(row)
        giving = (code, at, ends) if code is not None and ends is not None else None
        if self._made_finished(row, giving, where):   # B-4: opened by this giving's code alone
            return True
        self._made_removed(row)
        return False

    def _row_gone(self, tenant):
        """D-5: the row of a customer being made taken away; Taken where it ended, or was gone, meanwhile."""
        if self._directory.customer_gone(tenant) != 1:
            raise Taken(BEGUN_ENDED)
        with self._lock:
            self._unserved.pop(tenant, None)

    def _made_young(self, row):
        """C-6: BeingMade where the store of a customer being made holds a young mark; one that is not there, or
        cannot be read, is judged by what follows."""
        url = self.where(row)
        if self.kind == "sqlite" and os.path.islink(_url(url).database):
            return
        if self._bound is not None and not self._bound.acquire(timeout=POOL_WAIT):   # C-10: in the bound
            raise Busy(BUSY_SAID)
        try:
            _mark_of(url, judged=True)
        except BeingMade:
            raise
        except StoreError:
            pass
        finally:
            if self._bound is not None:
                self._bound.release()

    def _added(self, tenant, name, at, suffix, code, ends, first, where, aside=None):
        """The customer added, or finished (A-7): (its id, its suffix)."""
        _tenant(tenant), _text(name, NAME, "name"), _time(at, "at"), _suffix(suffix)
        if code is not None:
            _hex(code, "code")
        self._writable()
        held = self._directory.customer_named(name) if not self.copying else None
        if held is not None and held["state"] == BEING_MADE:   # A-7: run again - finished, or removed and begun again
            asked, given = suffix or held["suffix"], where   # C-4: the address given now, judged first
            if self.kind != "sqlite":
                given = self._address(tenant, asked, where)
            if self._begun_before(held, tenant, at, suffix, code, ends, given, aside):
                return held["tenant"], held["suffix"]
            suffix = self._directory.customer_free(tenant, name, suffix)
            where = given if suffix == asked else where
        else:
            suffix = self._directory.customer_free(tenant, name, suffix)   # judged before anything is made
        url, kept = self._place(tenant, suffix, where)
        if self.copying:   # a copy's target: its stores keep its mark, its rows serving
            made = _customer_made(url, tenant, name, suffix, at, self._directory_mark(), copying=True,
                                  bound=self._bound, refused=self._refused_closed)
            try:
                self._directory.customer_put(tenant, name, suffix, kept, at, code=code, ends=ends, first=first)
            except BaseException:
                self._unkept_closed(tenant, made)   # O-4: through the one counting road
                raise
        else:   # A-7: 1 the row, being made; 2 its store made, marked; 3 the mark taken off; 4 the row serving
            try:
                self._directory.customer_put(tenant, name, suffix, kept, at, code=code, ends=ends, first=first,
                                             state=BEING_MADE)
            except BaseException:   # ADR-0028 B-4: no row names the folder _place made: none is left
                if self.kind == "sqlite":
                    _folder_removed(_url(url).database)
                raise
            try:
                made = _customer_made(url, tenant, name, suffix, at, MADE_MARK, bound=self._bound,
                                      refused=self._refused_closed)
            except BaseException:   # ADR-0028 B-4: _place had seen that no file was there, or one of no byte
                _unmade(url)
                raise
            try:
                _unmarked(made)
                # C-6: its row is there no longer; D-5: or another finished it, by a code of its own
                if not self._directory.customer_state(tenant, SERVING, code=code):
                    raise Taken(ANOTHER_MAKING)
            except BaseException:
                self._unkept_closed(tenant, made)   # O-4: through the one counting road
                raise
        with self._lock:
            self._rows.pop(tenant, None)
        self._kept(tenant, made)
        return tenant, suffix

    def _made_removed(self, row):
        """A-7: what an adding that did not end marked, removed by its own mark (MADE_MARK), and its row taken away;
        a store not of that mark is not touched (refused). I-1: counted as every road to a customer's store is."""
        with self._calling(row["tenant"]):
            self._made_dropped(row)

    def _made_dropped(self, row):
        url = self.where(row)
        if self.kind == "sqlite":   # ADR-0028 B-4: of its mark, or of no byte; anything else refused, and named
            _made_file_removed(_url(url).database, row["store"])
        else:
            if self._bound is not None and not self._bound.acquire(timeout=POOL_WAIT):   # C-10: counted in the bound
                raise Busy(BUSY_SAID)
            try:   # C-4: a refusal names the database, and never as one to empty
                engine = _naming(named(url), lambda: _engine(url, customer=True))
            except BaseException:
                if self._bound is not None:
                    self._bound.release()
                raise
            try:
                def work():
                    if _held(engine) == "empty":
                        return
                    with engine.connect() as c:
                        if _mark_kind(c.execute(select(SCHEMA.c.copying)).scalar()) != MADE_MARK:
                            raise AtItsPlace(NOT_A_MAKING)
                    with engine.begin() as c:
                        metadata.drop_all(c)
                _naming(named(url), lambda: _guard(work))
            finally:
                try:
                    self._refused_closed(row["tenant"], engine)   # P-3: through the one counting road
                finally:
                    if self._bound is not None:
                        self._bound.release()
        self._row_gone(row["tenant"])

    def tenant_add(self, tenant, name, at, code=None, suffix=None, where=None):
        """Decision 5, adding a customer: its store made and marked "being made", its tenant row in it; then the
        directory's row (code: the digest of the installation's first-run code beside it); then the mark taken off.
        where: the URL of a database made beforehand for it (not SQLite). ADR-0028 B-4: the mark is the first
        thing written in its store."""
        return self._customer_add(tenant, name, at, suffix, code, None, code is not None, where) and None

    def customer_add(self, tenant, name, suffix, at, code, ends, where=None, ids=None, left=None):
        """ADR-0008 decision 4 and ADR-0023 decision 5: a new customer, as tenant_add, with the digest of its first
        administrator's code, good until ends. Returns its suffix. ADR-0028 B-4: over an adding of that name
        that did not end and whose store is whole, it is finished under the id that adding gave it, with this
        code. ids: a list that takes the id of the customer made, or finished. C-4: left, a list that takes the
        older address, in words, at which what was begun before was left as it is."""
        _hex(code, "code"), _time(ends, "ends")
        made, suffix = self._customer_add(tenant, name, at, suffix, code, ends, False, where, left)
        if ids is not None:
            ids.append(made)
        return suffix

    def first_run_take(self, code, admin, kdf, salt, digest, at, entry, tenant=None, stood=None, gave=None):
        """Decision 5, a first administrator by code (TENANT.CODE), as C-10 rules: the account and its line in the
        customer's store, in one write; then the code voided in the directory - two writes, of two stores, which no
        transaction spans (decision 5; ADR-0024 E-1: accepted, in that order). Returns {tenant, name, suffix}, and
        where the code could not be voided after it, or is not known to have been, open: the kind of that failure.
        ADR-0024 E-2, each refusal its own: NotOpen, no first run is open with that code; Stands, the customer holds an
        account; any other is the store's failure, before anything was made (or unsure, where the making's commit was
        not answered). E-1: wherever the making is not taken as done, an account the customer's store is found to hold -
        made by a write whose answer was lost, by an earlier giving, by another road - closes the code (stood: the
        entry of that closing, as code_stood takes it): the refusal then says closed; and (F-2) where that look found
        none it says none, so that nothing else is said as no account. F-6 names E-2's one exception: the code of a
        customer detached or destroyed is no code (NotOpen). F-7: where the console closed this very code between the
        making and its taking, gave is this giving's line (code_take); unsaid: the kind of the failure that kept it from
        being written."""
        self._writable()
        _hex(code, "code"), _text(admin, NAME, "admin"), _secret(kdf, salt, digest), _time(at, "at")
        who, what = _entry(entry)
        refused = NotOpen("no first run is open with that code; nothing was changed")
        if not isinstance(tenant, str) or not TENANT_ID.match(tenant):
            raise refused
        with self._calling(tenant):   # I-1 (S-1): counted from its store found to the account made on it
            try:   # K-5: the row judged before the act's first write, whether an engine is held or not
                self._judged_serving(tenant)
            except Removed:
                raise refused from None
            row = self._directory.customer_row(tenant)   # E-2: read before the making, not after it
            own = self._store_of(tenant)   # A-1: found served (NotServed, Busy: the code as it was) before it is voided
            if row is None or not self._directory.first_run_open(code, at, tenant=tenant):
                raise refused
            try:   # C-10: made only where it holds none, judged in the same transaction as its making
                own.account_add(tenant, admin, ROLES[0], kdf, salt, digest, at, (who, what), alone=True)
            except StoreError as exc:
                stands, closed = self._code_spent(own, tenant, at, stood)
                if stands and not exc.unsure and not isinstance(exc, Stands):   # failed, and one stands by an earlier
                    exc = Stands("it holds an account already; nothing was changed")   # giving
                exc.closed, exc.none = closed, stands is False
                raise exc from None
        made = {"tenant": tenant, "name": row["name"], "suffix": row["suffix"]}
        try:   # C-10: then every open code of that customer voided (a code withdrawn between: the account stands)
            self._directory.code_take(tenant, code, at, gave=gave or self.CODE_GAVE)
        except StoreError as exc:
            try:
                left = self._directory.first_run_open(code, at, tenant=tenant)
            except StoreError:
                left = True   # not known: said as open, and closed by the console's next look where it is
            if left:
                made["open"] = type(exc).__name__
            elif not isinstance(exc, NotOpen) and not exc.unsure:   # F-7: closed between, and its line not written
                made["unsaid"] = type(exc).__name__
        return made

    # ADR-0024 E-1, F-6: the entry of a closing whose caller gave none; F-7: that of a giving whose caller gave none
    CODE_STOOD = ("the console", lambda suffix: "the first administrator's code of %s closed: an account of it stood" %
                  suffix, "the first administrator's code closed: an account stood")
    CODE_GAVE = ("the console", lambda suffix: "the first administrator's code of %s had made the account that stood" %
                 suffix)

    def _code_spent(self, own, tenant, at, entry=None):
        """ADR-0024 E-1: (whether the customer's own store is found to hold an account - None, F-2: not known, the look
        itself failed -, whether its open code was closed for it now): it makes no other (C-10), and left open it would
        lead every sign-in of an installation's first organisation back to its first run. A store that cannot be read,
        or a code not closed now, waits for the console's next look (first_run_stood, codes_stood)."""
        stands = None
        try:
            stands = bool(own.accounts(tenant, limit=1))
            return stands, stands and self._closed_stood(tenant, at, entry)
        except StoreError:
            return stands, False

    def _closed_stood(self, tenant, at, entry):
        """ADR-0024 E-1, F-6: the customer's open code closed because an account of it stands, then the line owed to its
        own record written there, as a withdrawal's is - or waiting for the timer's pass. Whether one was closed now."""
        owed = self._directory.code_stood(tenant, at, entry or self.CODE_STOOD)
        if owed is None:
            return False
        try:
            self._pay(owed)
        except StoreError:   # closed all the same: its line is owed still, or written and not yet taken away
            pass
        return True

    def _code_stood(self, tenant, at, entry):
        """ADR-0024 E-1, one customer: None where its store holds no account, or it is not served, busy or removed (its
        code stays as it is: said elsewhere, looked at again); else whether its open code was closed now. A failure is
        raised."""
        try:
            with self._calling(tenant):
                self._judged_serving(tenant)
                if not self._store_of(tenant).accounts(tenant, limit=1):
                    return None
        except (NotServed, Busy, Removed):
            return None
        return self._closed_stood(tenant, at, entry)

    def first_run_stood(self, at, entry=None):
        """ADR-0024 E-1: the installation's own first run, open: closed where its customer is found to hold an account.
        Returns None where none does (it is open still); (None, the kind of the failure) where the look itself failed
        (it stays as it is; F-2: whether one stands is not known); else (whether it was closed now, the kind of the
        failure that kept it open or None): with an account standing no sign-in is led to it either way."""
        tenants = self._directory.codes_open(at, first=True, limit=1)
        if not tenants:
            return None
        try:
            with self._calling(tenants[0]):
                self._judged_serving(tenants[0])
                stands = bool(self._store_of(tenants[0]).accounts(tenants[0], limit=1))
        except StoreError as exc:   # not known: the first run stays as it is
            return None, type(exc).__name__
        if not stands:
            return None
        try:
            self._writable()
            return self._closed_stood(tenants[0], at, entry), None
        except StoreError as exc:
            return False, type(exc).__name__

    def codes_stood(self, at, entry=None, run=None):
        """ADR-0024 E-1, the timer's: every open code of a first administrator whose customer is found to hold an
        account, closed - each customer looked at apart, by the timer's deadline (run, as owed_write takes it).
        Returns (how many were closed, how many more were open than the one batch a pass reads: F-8)."""
        self._writable()
        run = run or (lambda kind, tenants, one: {t: ("done", one(t)) for t in tenants})
        most = min(BATCH, BATCH_MOST)
        tenants = self._directory.codes_open(at, limit=most)
        beyond = self._directory.codes_open_count(at) - most if len(tenants) == most else 0
        got = run("code", tenants, lambda tenant: self._code_stood(tenant, at, entry)) if tenants else {}
        return sum(1 for kind, value in got.values() if kind == "done" and value), max(0, beyond)

    def _pay(self, n):
        """Decision 5: an owed line written in its customer's record, then taken away; False where it could not be
        written now (it waits for the timer's next pass)."""
        row = self._directory.owed_row(n) if n is not None else None
        if row is None:
            return False
        try:
            with self._calling(row["tenant"]):   # K-5: a customer not serving is written nothing - its line waits owed
                self._judged_serving(row["tenant"])
                self._store_of(row["tenant"]).record_add(row["tenant"], row["who"], row["what"], row["at"])
        except StoreError:
            return False
        self._directory.owed_paid(n)
        return True

    def owed_write(self, run=None):
        """Decision 5, the timer's: every line owed to a customer's record written there, then taken away. C-5:
        run(kind, tenants, one) writes each customer's apart, by the timer's deadline. Returns how many were
        written."""
        self._writable()
        run = run or (lambda kind, tenants, one: {t: ("done", one(t)) for t in tenants})
        got = run("owed", self._directory.owed_tenants(limit=min(BATCH, BATCH_MOST)), self._owed_one)   # A-15
        return sum(value for kind, value in got.values() if kind == "done")

    def _owed_one(self, tenant):
        paid = 0
        for row in self._directory.owed(limit=min(OWED_PASS, BATCH_MOST), tenant=tenant):
            try:   # written twice where a death fell between: said too much, never too little
                with self._calling(tenant):   # K-5: a customer not serving is written nothing - its lines wait owed
                    self._judged_serving(tenant)
                    self._store_of(tenant).record_add(tenant, row["who"], row["what"], row["at"])
            except StoreError:
                break   # this customer's wait the next pass; the others go on
            self._directory.owed_paid(row["n"])
            paid += 1
        return paid

    def operator_leave(self, digest, at, who, whats, end=False, lapsed=None):
        """ADR-0008 C-2, decision 5: leaving - the binding taken away in the directory first, with an owed line in the
        same write; then the line in the customer's record, and the owed line taken away. A failure between leaves an
        owed line, written by the timer's next pass; never a binding without its line. Returns {tenant, role}, None
        or False, as before."""
        self._writable()
        left = self._directory.unbind(digest, at, who, whats, end=end, lapsed=lapsed)
        if not left:
            return left
        self._pay(left.pop("owed"))
        return left

    def operator_enter_one(self, digest, operator, tenant, role, reason, at, who, entered, whats):
        """ADR-0008 C-2, decision 5: every entry of the operator left first, each its own leaving; then the entry's line
        in the customer's record; then the binding in the directory. A customer's store that cannot be written refuses
        the entry (StoreError); a binding refused after the line leaves a line with no entry - said too much, never too
        little. False where the session is not the operator's confirmed one."""
        self._writable()
        _hex(digest, "digest"), _text(operator, NAME, "operator"), _tenant(tenant), _time(at, "at")
        _text(who, NAME, "who")
        if role not in ("auditor", "administrator"):
            raise StoreError("role: auditor or administrator")
        if reason is not None:
            _text(reason, REASON, "reason")
        if not self._directory.confirmed(digest, operator):
            return False
        held = self._directory.customer_row(tenant)   # F-5: by the row's state, whatever this console holds
        if held is not None and held["state"] in REMOVED:
            raise Removed(REMOVED_SAID)
        for row in self._directory.operator_entries(operator):
            self.operator_leave(row["digest"], at, who, whats)
        if self._directory.bound_to(digest) is not None:   # A-8: bound to none, or no entry and no line of one
            return False
        with self._calling(tenant):
            self._store_of(tenant).record_add(tenant, who, entered, at)
        return self._directory.bind(digest, operator, tenant, role, reason)

    def customer_code_make(self, tenant, code, at, ends, entry):
        """A-6, decision 5: another code for the tenant's first administrator - the line in its record first, then the
        code; refused where its first administrator was made or it holds accounts."""
        self._writable()
        _tenant(tenant), _hex(code, "code"), _time(at, "at"), _time(ends, "ends")
        who, what = _entry(entry)
        with self._calling(tenant):
            s = self._own(tenant)   # A-1: wherever it holds no account, judged by its store; I-3: Removed in the race
            if s.accounts(tenant, limit=1):
                raise StoreError("it holds accounts; nothing was changed")
            s.record_add(tenant, who, what, at)
        self._directory.code_put(tenant, code, at, ends)

    def customer_held(self, tenant):
        """ADR-0024 F-3: whether the customer holds an account - that, and nothing of any: what customer_code_make
        judges by before it makes another code."""
        with self._calling(tenant):
            return bool(self._own(tenant).accounts(tenant, limit=1))

    def customer_code_withdraw(self, tenant, at, entry):
        """A-6, decision 5: the open code voided first, with an owed line; then the line; then the owed line away."""
        self._writable()
        _tenant(tenant), _time(at, "at")
        who, what = _entry(entry)
        self._pay(self._directory.code_withdraw(tenant, at, who, what))

    # the copy's (decision 4: one tenant's walk)

    def copy_put(self, tenant, table, rows, whole=False):
        """The copy's and the split's: a tenant's row of TENANTS makes its store (marked as the directory is) and its
        directory row; every other row goes to that store."""
        if not self.copying:
            raise StoreError("rows are put as they were only into a store opened empty for a copy")
        with self._calling(tenant):   # I-1: a copy's target's store, given and kept inside the count as the console's
            return self._put(tenant, table, rows, whole)

    def _put(self, tenant, table, rows, whole):
        if table != "tenants":
            own = self._store_of(tenant)
            return own.copy_put(tenant, table, rows, whole=True) if whole else own.copy_put(tenant, table, rows)
        _tenant(tenant)
        rows = list(rows)
        if any(not isinstance(row, dict) or row.get("tenant") != tenant for row in rows):
            raise StoreError("a row of another tenant was given; nothing was put")
        if len(rows) != 1:
            raise StoreError("a tenant is put once; nothing was put")
        row = rows[0]
        with self._lock:
            if tenant in self._rows or tenant in self._open:
                raise StoreError("a tenant is put once; nothing was put")
        url, kept = self._place(tenant, row.get("suffix"), None)
        mark = self._directory_mark()
        try:
            s = _customer_made(url, tenant, None, None, None, mark, copying=True, bound=self._bound,
                               refused=self._refused_closed)
        except BaseException:
            if mark == SPLIT_MARK:   # ADR-0028 A-4: _place had seen that no file was there, or one of no byte
                _unmade(url)
            raise
        try:
            put = s.copy_put(tenant, "tenants", rows, whole=True) if whole else s.copy_put(tenant, "tenants", rows)
            self._directory.customer_put(tenant, row["name"], row["suffix"], kept, row["made"])
        except BaseException:
            self._unkept_closed(tenant, s)   # O-4: through the one counting road
            raise
        self._kept(tenant, s)
        return put

    def _writable(self):
        if self.read_only:
            raise StoreError("this store was opened to be read (a copy's source): it writes nothing")

    def _directory_mark(self):
        with self._directory._read() as c:
            return c.execute(select(DIRECTORY.c.mark)).scalar()


for _name in TENANT_FIRST:
    if not hasattr(Stores, _name):
        setattr(Stores, _name, _routed(_name))
for _name in ROUTER_DIRECTORY:
    setattr(Stores, _name, _directory_said(_name))


def held_form(url):
    """ADR-0023 decision 9: what the database at url holds, read and nothing changed - ("directory", its form),
    ("single", the form of a store held before the split) or ("customer", its form). Empty where it holds nothing."""
    _held_file(url)
    engine = _engine(url)
    try:
        def work():
            held = _held(engine)
            if held == "empty":
                raise Empty("the database holds no store")
            if held == "directory":
                with engine.connect() as c:   # A-12: a split that agreed and did not end is known, to be finished
                    mark = c.execute(select(DIRECTORY.c.mark)).scalar()
                if mark == SPLIT_DONE:
                    return "split agreed", DIRECTORY_VERSION
                if _mark_kind(mark) == MADE_MARK:   # ADR-0028 B-4: an installation never whole is none yet
                    raise Empty("the database holds the making of an installation that did not end, by its "
                                "mark: %s" % AGAIN[MADE_MARK])
                return held, _directory_version(engine)
            return held, _form(engine)
        return _guard(work)
    finally:
        engine.dispose()


def _directory_version(engine):
    """The directory's form, read alone (not refused where older: the move reads it); refused where marked or newer."""
    with engine.connect() as c:
        rows = list(c.execute(select(DIRECTORY.c.version, DIRECTORY.c.mark)))
    if len(rows) != 1:
        raise StoreError("the directory's form table holds %d rows, not one" % len(rows))
    version, mark = rows[0]
    if mark is not None:
        raise StoreError("the directory is marked as %s, and what marked it did not end: refused" % mark)
    if version > DIRECTORY_VERSION:
        raise StoreError("the directory is of the form %d, newer than this code knows (%d): refused" % (
            version, DIRECTORY_VERSION))
    return version


def directory_findings(url, tenants=False):
    """C-11: the installation's findings open, read from the directory at url alone - [{kind, suffix, why, first,
    last}], the newest first, at most BATCH."""
    _held_file(url)
    engine = _engine(url)
    try:
        def work():
            if _held(engine) != "directory":
                raise StoreError("the database holds no installation's directory")
            f = INSTALLATION_FINDINGS
            with engine.connect() as c:
                rows = c.execute(select(f.c.kind, f.c.tenant, f.c.why, f.c.first, f.c.last).where(f.c.ended.is_(None))
                                 .order_by(f.c.n.desc()).limit(BATCH)).all()
                names = dict(c.execute(select(CUSTOMERS.c.tenant, CUSTOMERS.c.suffix)).all())
            return [dict({"kind": r.kind, "suffix": names.get(r.tenant, "-"), "why": r.why, "first": r.first,
                          "last": r.last}, **({"tenant": r.tenant} if tenants else {})) for r in rows]
        return _guard(work)
    finally:
        engine.dispose()


def directory_record(url, last=BATCH):
    """ADR-0024 F-4: the installation's own record read from the directory at url alone, the last lines of it, at most
    last, the oldest of them first - ([each line as it is kept], how many the record holds). Nothing is written: on
    SQLite the file is opened to be read only; and no customer's store is opened."""
    _limit(last)
    _held_file(url)
    parsed = _url(url)
    engine = _engine("sqlite:///file:%s?mode=ro&uri=true" % os.path.abspath(parsed.database)
                     if parsed.get_backend_name() == "sqlite" else url, read_only=True)
    r = INSTALLATION_RECORD
    try:
        def work():
            held = _held(engine)
            if held == "single":
                raise Unsplit(UNSPLIT_SAID)
            if held == "empty":
                raise Empty("the database holds no installation's directory")
            if held != "directory":
                raise StoreError("the database holds one customer's store, not an installation's directory")
            _directory_version(engine)
            with engine.connect() as c:
                rows = list(c.execute(select(r.c.line).order_by(r.c.seq.desc()).limit(last)).scalars())
                return rows[::-1], c.execute(select(func.count()).select_from(r)).scalar()
        return _guard(work)
    finally:
        engine.dispose()


def directory_stores(url):
    """Decision 4: the customers the directory at url names, in its order (by id) - [{tenant, suffix, url}] - read
    from the directory alone, no customer's store opened."""
    _held_file(url)
    engine = _engine(url)
    try:
        def work():
            if _held(engine) != "directory":
                raise StoreError("the database holds no installation's directory")
            _directory_version(engine)
            with engine.connect() as c:   # decision 7: a destroyed customer has no store; a detached one is named
                return [dict(r._mapping) for r in c.execute(select(CUSTOMERS.c.tenant, CUSTOMERS.c.suffix,
                                                                   CUSTOMERS.c.store, CUSTOMERS.c.state,
                                                                   CUSTOMERS.c.why)
                                                            .where(CUSTOMERS.c.state != DESTROYED)
                                                            .order_by(CUSTOMERS.c.tenant))]
        rows = _guard(work)
    finally:
        engine.dispose()
    parsed = _url(url)
    folder = os.path.dirname(os.path.abspath(parsed.database)) if parsed.get_backend_name() == "sqlite" else None
    return [{"tenant": r["tenant"], "suffix": r["suffix"], "state": r["state"], "why": r["why"],
             "url": "sqlite:///" + os.path.join(folder, *r["store"].split("/")) if folder else r["store"]}
            for r in rows]


def directory_destroyed_count(url):
    """H-3 (S-7): how many customers are kept as destroyed in the directory at url - read alone."""
    _held_file(url)
    engine = _engine(url)
    try:
        def work():
            if _held(engine) != "directory":
                raise StoreError("the database holds no installation's directory")
            with engine.connect() as c:
                return c.execute(select(func.count()).select_from(CUSTOMERS).where(CUSTOMERS.c.state == DESTROYED)
                                 ).scalar()
        return _guard(work)
    finally:
        engine.dispose()


def directory_destroyed(url):
    """Decision 7: the customers kept as destroyed in the directory at url - [{tenant, day}] - read alone, at most
    BATCH_MOST (H-3, S-7: those beyond are counted by directory_destroyed_count and said)."""
    _held_file(url)
    engine = _engine(url)
    try:
        def work():
            if _held(engine) != "directory":
                raise StoreError("the database holds no installation's directory")
            with engine.connect() as c:
                return [{"tenant": r.tenant, "day": r.why} for r in c.execute(
                    select(CUSTOMERS.c.tenant, CUSTOMERS.c.why).where(CUSTOMERS.c.state == DESTROYED)
                    .order_by(CUSTOMERS.c.tenant).limit(BATCH_MOST))]
        return _guard(work)
    finally:
        engine.dispose()


def _directory_step_1(c):
    """The directory's form 1 to 2 (ADR-0023 A-9): the table of each customer's key's identifier, made empty; a key
    made before is known by its file at the console's next start with --keys."""
    _step_tables(c, CUSTOMER_KEYS)
    return "the table of each customer's key's identifier"


DIRECTORY_STEPS[1] = _directory_step_1


def move_directory(url, said):
    """Decision 4: the directory moved forward, each step of DIRECTORY_STEPS in a transaction of its own, said after it
    by said(from, to, got); none yet. Returns (the form found, the form now)."""
    _held_file(url)
    engine = _engine(url)
    try:
        def work():
            if _held(engine) != "directory":
                raise StoreError("the database holds no installation's directory")
            found = version = _directory_version(engine)
            while version < DIRECTORY_VERSION:
                step = DIRECTORY_STEPS.get(version)
                if step is None:
                    raise StoreError("no step moves a directory of the form %d forward" % version)
                with engine.begin() as c:
                    got = step(c)
                    c.execute(update(DIRECTORY).where(DIRECTORY.c.one == 1).values(version=version + 1))
                said(version, version + 1, got)
                version += 1
            return found, version
        return _guard(work)
    finally:
        engine.dispose()


def stores_unnamed(url):
    """Decision 5 (`raqib2 server stores --check`): on SQLite, each folder under the directory's stores/ that the
    directory names not - [(its path, the mark of the store in it, or "no store")]; read alone, nothing removed."""
    parsed = _url(url)
    if parsed.get_backend_name() != "sqlite":
        return []
    named_ = {row["tenant"] for row in directory_stores_marked(url)}
    base = stores_folder(parsed.database)
    out = []
    try:
        names = sorted(os.listdir(base))[:BATCH_MOST]
    except FileNotFoundError:
        return []
    for name in names:
        if name in named_:
            continue
        path = os.path.join(base, name)
        out.append((path, _mark_of("sqlite:///" + os.path.join(path, STORE_FILE))))
    return out


def _mark_of(url, judged=False):
    """The mark of the store at url (a SQLite file's), its word; "no store" where none is there. judged
    (ADR-0028 C-6): a making's mark that is young refused (BeingMade)."""
    try:
        _held_file(url)
    except Empty:
        return "no store"
    engine = _engine(url)
    try:
        def work():
            if SCHEMA.name not in inspect(engine).get_table_names():
                return "no store"
            with engine.connect() as c:
                mark = c.execute(select(SCHEMA.c.copying)).scalar()
                if judged and _mark_kind(mark) == MADE_MARK:
                    _young_refused(_mark_age(c, mark))
                return _mark_kind(mark) or "not marked"
        return _guard(work)
    finally:
        engine.dispose()


SPLIT_DONE = "split agreed"   # decision 4: every store and the directory compared and agreeing - the split's last
#                              acts (the renaming, the marks taken off) are finished by a run again


def split_agreed(target):
    """Decision 4: the point of no return of a split - the directory's mark changed from SPLIT_MARK to SPLIT_DONE in
    one write, once everything it wrote agrees."""
    if not isinstance(target, Stores) or not target.copying:
        raise StoreError("only a split's directory carries its mark")

    def work():
        with target._directory._engine.begin() as c:
            done = c.execute(update(DIRECTORY).where(DIRECTORY.c.one == 1, DIRECTORY.c.mark == SPLIT_MARK)
                             .values(mark=SPLIT_DONE))
            if done.rowcount != 1:
                raise StoreError("the directory is not a split's, marked as being split")
    _guard(work)


def directory_mark(url):
    """Decision 4: the mark of the directory at url (None: none, or no directory there) - read alone."""
    try:
        _held_file(url)
    except Empty:
        return None
    engine = _engine(url)
    try:
        def work():
            if _held(engine) != "directory":
                return None
            with engine.connect() as c:
                return _mark_kind(c.execute(select(DIRECTORY.c.mark)).scalar())
        return _guard(work)
    finally:
        engine.dispose()


def split_ended(url):
    """Decision 4: the last acts of a split that agreed (its directory marked SPLIT_DONE) - the mark of a split taken
    off each store the directory names, then the directory's. Returns how many stores."""
    stores = directory_stores_marked(url)
    for row in stores:
        engine = _engine(row["url"], customer=True)
        try:
            def work():
                with engine.begin() as c:
                    c.execute(update(SCHEMA).where(SCHEMA.c.one == 1, SCHEMA.c.copying == SPLIT_MARK).values(
                        copying=None))
            _guard(work)
        finally:
            engine.dispose()
    engine = _engine(url)
    try:
        def work():
            with engine.begin() as c:
                c.execute(update(DIRECTORY).where(DIRECTORY.c.one == 1, DIRECTORY.c.mark == SPLIT_DONE).values(
                    mark=None))
        _guard(work)
    finally:
        engine.dispose()
    return len(stores)


def directory_stores_marked(url):
    """directory_stores() of a directory whatever its mark (the split's own reading)."""
    _held_file(url)
    engine = _engine(url)
    try:
        def work():
            if _held(engine) != "directory":
                raise StoreError("the database holds no installation's directory")
            with engine.connect() as c:
                return [dict(r._mapping) for r in c.execute(select(CUSTOMERS.c.tenant, CUSTOMERS.c.suffix,
                                                                   CUSTOMERS.c.store)
                                                            .where(CUSTOMERS.c.state != DESTROYED)
                                                            .order_by(CUSTOMERS.c.tenant))]
        rows = _guard(work)
    finally:
        engine.dispose()
    parsed = _url(url)
    folder = os.path.dirname(os.path.abspath(parsed.database)) if parsed.get_backend_name() == "sqlite" else None
    return [{"tenant": r["tenant"], "suffix": r["suffix"],
             "url": "sqlite:///" + os.path.join(folder, *r["store"].split("/")) if folder else r["store"]}
            for r in rows]


def split_leftover(url):
    """Decision 4: what a split's run left in the database at url, by its own mark - "directory" or "store" (marked
    SPLIT_MARK), None where it holds nothing; StoreError where it holds anything else (not the split's)."""
    try:
        _held_file(url)
    except Empty:
        return None
    engine = _engine(url)
    try:
        def work():
            held = _held(engine)
            if held == "empty":
                return None
            with engine.connect() as c:
                if held == "directory" and c.execute(select(DIRECTORY.c.mark)).scalar() == SPLIT_MARK:
                    return "directory"
                if held == "customer" and c.execute(select(SCHEMA.c.copying)).scalar() == SPLIT_MARK:
                    return "store"
            raise StoreError("the database holds what no split marked: it is not touched")
        return _guard(work)
    finally:
        engine.dispose()


def customer_dropped(url, tenant):
    """Decision 7, store-destroy on a database server: the tables of one customer's own store dropped (its schema's
    row naming that tenant alone) - the database itself is dropped at the machine (ruled B). Empty where none is."""
    _held_file(url)
    engine = _engine(url, customer=True)
    try:
        def work():
            held = _held(engine)
            if held == "empty":
                raise Empty("the database holds no store")
            if held != "customer":
                raise StoreError("the database holds no customer's store: not touched")
            with engine.connect() as c:
                tenants = list(c.execute(select(TENANTS.c.tenant).limit(2)).scalars())
            if tenants not in ([tenant], []):
                raise Another("the store holds another customer's row: not touched")
            with engine.begin() as c:
                metadata.drop_all(c)
        _guard(work)
    finally:
        engine.dispose()


def split_leftover_dropped(url):
    """Decision 4, on a database server: the tables of a split's own leftover (split_leftover) dropped - the only
    tables this module ever drops, each of its own mark."""
    left = split_leftover(url)
    if left is None:
        return
    engine = _engine(url)
    try:
        def work():
            with engine.begin() as c:
                (directory_metadata if left == "directory" else metadata).drop_all(c)
        _guard(work)
    finally:
        engine.dispose()
