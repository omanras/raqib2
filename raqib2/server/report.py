"""ADR-0018: general reports, with statistics (D-14, D-21, D-22) - made in memory from the store's bounded reads, each
inside one tenant; shown as a page, or given once as one file a person can keep, never written to the server's disk.

Decision 2: six reports, fixed (KINDS): (a) the fleet's sight, (b) alarms kept, (c) the same by endpoint and by the group
each endpoint is in now, (d) protected places, (e) the administrators' acts, (f) notices to persons and cases. No
expression and no column's name comes from a request: each report asks the store for its own fixed parts.

Decisions 3 and 11: a span is a first and a last day of the organisation's own calendar, cut by its zone (zoneinfo, the
standard library's, from the system's own data) and the day its week begins - by day (at most BY_DAY_DAYS days), by week,
by month, or as one period (at most PERIOD_DAYS days). Only the instants where a piece begins and ends are worked out
here; what is kept, and every comparison the database makes, stays in the server's one time (T-21). A piece not over is
marked so; a piece whose clocks changed is said with its hours. Before anything is counted the span is measured on the
store's indexes: past LINES_MOST kept lines, or FINDINGS_MOST findings or record lines, it is refused in words (Past) -
never counted in part and shown as whole. A table shows at most ROWS_MOST rows by count and then name (ranked here, by
the names' bytes: the same on every database), and one row of the others with their number and their sum.

Decision 4: every row of time carries the sight of its own time - the server's blind minutes (each absence with the hold
after it), the minutes past the timer's last pass, and the endpoints silent for part of it with their silent minutes;
a row that counts nothing over a time not wholly seen says so, never nothing alone.

Decision 6: the provider's report reads customer by customer, each read inside one tenant through that customer's own
calls (D-10), counts alone; a customer that could not be read, or whose span was past its bound, is a row that says so.

Decision 1: the file is comma-separated, UTF-8, every cell quoted, made by the standard library's csv in memory; a cell
that would begin a formula is given a leading mark (T-18), controls and the characters that reorder what is read are
replaced, and the head says both with their numbers. The same data gives the same bytes but for when and by whom.

No clock is read here: the caller gives now. Nothing here opens a file.
"""

import csv
import datetime
import io
import math
import re
import unicodedata
import zoneinfo

from raqib2.server import apart, store, words
from raqib2.server.shown import Told, kept

KINDS = ("sight", "alarms", "endpoints", "places", "acts", "cases")   # decision 2: (a) to (f), fixed
GRAINS = ("day", "week", "month", "period")   # decision 3, D-22: as is customary
PROVIDER_SPANS = ("day", "week", "month", "period")   # decision 6: the span of the provider's report
PERIOD_DAYS, BY_DAY_DAYS = 366, 92            # decision 3
LINES_MOST, FINDINGS_MOST, RECORD_MOST = 1000000, 200000, 200000   # decision 3: measured on the indexes first
ROWS_MOST = 200                               # decision 3: the rows of a table, then one row of the others
CUSTOMERS_MOST = 200                          # decision 6: the customers shown, then one row of the others
AT_ONCE = 2                                   # decision 3, A-6: each organisation's, and the provider's, at once
SERVER_AT_ONCE = 4                            # A-6: the reports the whole server makes at once (the console's)
DIRECTORY_MOST = 100000                       # decision 6: the customers walked in the directory to count the others
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
# A-2 (F-10): the days a report can cut - after the first instant the store keeps in any zone, before the calendar's end
FIRST_DAY, LAST_DAY = datetime.date(1970, 1, 2), datetime.date(9999, 12, 30)
# T-18, A-1 (F-1): the signs a cell may not open with - with their wide and small forms and the minus sign - after any
# leading blank of any kind (a space of any width, or a character of format that shows nothing); and a cell may not open
# with a tab or a line's end either
FORMULA = frozenset("=+-@" "\uff1d\uff0b\uff0d\uff20" "\ufe66\ufe62\ufe63\ufe6b" "\u2212")
OPENINGS = frozenset("\t\r\n\x0b\x0c\x85\u2028\u2029")
MARK = "'"                                    # the leading mark such a cell is given
REPLACED = "\ufffd"                           # what a control or a reordering character is replaced by
EPOCH = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc)
DAY_MS = store.DAY
LEVELS = store.LEVELS


class Refused(Exception):
    """A report refused, in words that hold no value of a request (args[0])."""


class Past(Refused):
    """Decision 3: a span past a bound measured on the indexes - refused in words to narrow it."""


# --- the organisation's own time (decision 11) ---------------------------------------------------------------------

def zone_problem(name):
    """The words of a zone's name refused (not known here, or no data of zones at all), or None where it is taken."""
    try:
        store._zone(name)
    except store.StoreError:
        return words.ZONE_NO_DATA if not store._zones() else words.ZONE_NOT_KNOWN
    return None


def tz_of(name):
    """The zone of a name this server knows (UTC always, even where the system holds no data of zones); Refused where
    a zone set before is no longer known here."""
    try:
        store._zone(name)
    except store.StoreError:
        raise Refused(words.REPORT_ZONE_GONE) from None
    if name == store.ZONE_UTC:
        return datetime.timezone.utc
    return zoneinfo.ZoneInfo(name)


def ms_of(moment):
    return (moment - EPOCH) // datetime.timedelta(milliseconds=1)


def begins(day, tz):
    """The instant, in milliseconds, at which the organisation's day begins (PEP 495, fold 0: a midnight the clocks
    skip is read by the offset before the change)."""
    return ms_of(datetime.datetime(day.year, day.month, day.day, tzinfo=tz))


def local_day(ms, tz):
    """The organisation's own day of an instant."""
    return (EPOCH + datetime.timedelta(milliseconds=ms)).astimezone(tz).date()


def date_given(text):
    """A day given as YYYY-MM-DD in ASCII digits, a real day; else None (refused by the caller, not said back)."""
    if not isinstance(text, str) or not DATE.match(text):
        return None
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        return None


class Span:
    """Decision 3: a span of the organisation's own days, first to last (both taken), cut by grain in its zone: pieces,
    each {first, last (days, both taken), low, high (milliseconds: low taken, high not), days, hours, changed: the clocks
    changed in it, over, begun}."""

    def __init__(self, grain, first, last, zone, week, now):
        if grain not in GRAINS:
            raise Refused(words.REPORT_GRAIN_WRONG)
        if last < first:
            raise Refused(words.REPORT_SPAN_ORDER)
        days = (last - first).days + 1
        if days > PERIOD_DAYS:
            raise Refused(words.report_span_long(PERIOD_DAYS))
        if grain == "day" and days > BY_DAY_DAYS:
            raise Refused(words.report_by_day_long(BY_DAY_DAYS))
        if first < FIRST_DAY or last > LAST_DAY:   # A-2 (F-10): said in words, never a fault
            raise Refused(day_range())
        self.grain, self.first, self.last, self.zone, self.week, self.now = grain, first, last, zone, week, now
        tz = tz_of(zone)
        one = datetime.timedelta(days=1)
        end, bounds, day = last + one, [first], first + one
        while day < end:
            if grain == "day" or (grain == "week" and day.weekday() == week) or (grain == "month" and day.day == 1):
                bounds.append(day)
            day += one
        bounds.append(end)
        cuts = [begins(b, tz) for b in bounds]
        if any(a >= b for a, b in zip(cuts, cuts[1:])):
            raise Refused(words.REPORT_ZONE_ODD)
        self.cuts, self.low, self.high = cuts, cuts[0], cuts[-1]
        self.pieces = []
        for (a, b), (lo, hi) in zip(zip(bounds, bounds[1:]), zip(cuts, cuts[1:])):
            n = (b - a).days
            self.pieces.append({"first": a.isoformat(), "last": (b - one).isoformat(), "low": lo, "high": hi,
                                "days": n, "hours": (hi - lo) / 3600000.0, "changed": hi - lo != n * DAY_MS,
                                "over": hi <= now, "begun": lo < now})

    def said(self):
        return words.report_span_said(self.first.isoformat(), self.last.isoformat(), self.grain, self.zone, self.week)


def day_range():
    return words.report_day_range(FIRST_DAY.isoformat(), LAST_DAY.isoformat())


def span_of(grain, first, last, zone, week, now):
    """A Span of what a page gave - grain, and the first and last days as YYYY-MM-DD - or Refused in words; with neither
    day given, the last seven days of the organisation's own calendar, by day."""
    tz = tz_of(zone)
    if not first and not last:
        today = local_day(now, tz)
        return Span(grain or "day", today - datetime.timedelta(days=6), today, zone, week, now)
    a, b = date_given(first), date_given(last)
    if a is None or b is None:
        raise Refused(words.REPORT_DAY_WRONG)
    return Span(grain, a, b, zone, week, now)


def provider_span(kind, on, first, last, zone, week, now):
    """Decision 6: the provider's span - the day, the week (from the day its week begins) or the month that holds the
    day on, or a period from first to last - as one piece."""
    tz = tz_of(zone)
    if kind not in PROVIDER_SPANS:
        raise Refused(words.REPORT_GRAIN_WRONG)
    if kind == "period":
        a, b = date_given(first), date_given(last)
        if a is None or b is None:
            raise Refused(words.REPORT_DAY_WRONG)
        return Span("period", a, b, zone, week, now)
    day = date_given(on) if on else local_day(now, tz)
    if day is None:
        raise Refused(words.REPORT_DAY_WRONG)
    try:   # A-2 (F-10): a day whose week or month leaves the calendar is said in words, never a fault
        if kind == "day":
            a = b = day
        elif kind == "week":
            a = day - datetime.timedelta(days=(day.weekday() - week) % 7)
            b = a + datetime.timedelta(days=6)
        else:
            a = day.replace(day=1)
            b = (a + datetime.timedelta(days=32)).replace(day=1) - datetime.timedelta(days=1)
    except OverflowError:
        raise Refused(day_range()) from None
    return Span("period", a, b, zone, week, now)


# --- what is seen (decision 4) -------------------------------------------------------------------------------------

def merged(spans):
    out = []
    for lo, hi in sorted(s for s in spans if s[0] < s[1]):
        if out and lo <= out[-1][1]:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return out


def overlap(spans, lo, hi):
    """The milliseconds of merged spans inside lo to hi."""
    return sum(max(0, min(b, hi) - max(a, lo)) for a, b in spans)


def minutes(ms):
    """Minutes, up: a time not seen is never shown as none."""
    return int(math.ceil(ms / 60000.0))


class Sight:
    """Decision 4: what the server judged of its own sight over a span - its blind spans (each absence and the hold
    after it), the span past its timer's last pass, and each endpoint's spans not heard (a silence judged, until it was
    heard again) - from the store's bounded reads of one tenant."""

    def __init__(self, s, tenant, span, now):
        got = s.report_sight(tenant, span.low, span.high)
        if got["bounded"]:
            raise Past(words.report_sight_past(store.REPORT_ENDPOINTS_MOST))
        self.now, self.passed, self.made = now, got["passed"], store.millis(got["made"])
        self.blind = merged([(store.millis(a["heard"]), min(now, a["moment"] + store.HOLD * 1000))
                             for a in got["absences"]])
        since = self.made if self.passed is None else store.millis(self.passed) + store.STALE * 1000
        self.past = [[since, now]] if now > since else []
        start, names, spans = {}, {}, {}
        for key, row in got["before"].items():
            if row["kind"] == store.SILENT:
                start[key], names[key] = store.millis(row["heard"]), row["endpoint"]
        for row in got["silences"]:
            key = row["endpoint_key"]
            names[key] = row["endpoint"]
            if row["kind"] == store.SILENT:
                start.setdefault(key, store.millis(row["heard"]) if row["heard"] else row["moment"])
            else:
                began = start.pop(key, store.millis(row["heard"]) if row["heard"] else row["moment"])
                spans.setdefault(key, []).append((began, row["moment"]))
        for key, row in got["after"].items():   # A-4: not heard since before the span's end, judged after it
            if row["kind"] == store.SILENT and row["heard"] and store.millis(row["heard"]) < span.high and (
                    key not in start):
                start[key], names[key] = store.millis(row["heard"]), row["endpoint"]
        for key, began in start.items():
            spans.setdefault(key, []).append((began, min(span.high, now)))
        self.silent = {key: merged(v) for key, v in spans.items()}
        self.names = names

    def of(self, lo, hi):
        """The sight of lo to hi: {blind, past: minutes; silent: endpoints silent for part of it; silent_minutes}."""
        hi = min(hi, self.now)
        if hi <= lo:
            return {"blind": 0, "past": 0, "silent": 0, "silent_minutes": 0, "whole": True}
        silent = [overlap(v, lo, hi) for v in self.silent.values()]
        silent = [x for x in silent if x > 0]
        got = {"blind": minutes(overlap(self.blind, lo, hi)), "past": minutes(overlap(self.past, lo, hi)),
               "silent": len(silent), "silent_minutes": minutes(sum(silent))}
        got["whole"] = not (got["blind"] or got["past"] or got["silent"])
        return got


def timer_word(s_passed, high, now, page=False):
    """Decision 4 (ADR-0016 A-1): the timer's own word where the span reaches past its last whole pass by more than its
    allowance, or it never passed; else None. Text, its time in the kept form - what a report's file and the reading
    API's answer hold, as before ADR-0025 (its Amendment B-1); page: the page's road alone asks the shown form."""
    if s_passed is None:
        return words.TIMER_NEVER
    if store.millis(s_passed) < min(high, now) - store.STALE * 1000:
        return told(page, words.timer_old, s_passed, words.ago((now - store.millis(s_passed)) / 1000.0), times=1)
    return None


def told(page, said, *given, times):
    """ADR-0025 B-1: the words of what is given (said: a function of it; the first times of it kept times, or None) -
    text, for whoever makes a report, whatever it is sent in; on the page's road alone (page) words that show each time
    in the page's zone (shown.Told). No object of the showing way is made for what leaves."""
    if not page:
        return said(*given)
    return Told(said, *[kept(g) for g in given[:times]], *given[times:])


# --- the tables ----------------------------------------------------------------------------------------------------

def ranked(rows, most=None):
    """Decision 3: rows of (name, count) by count and then name (by the name's bytes, the same on every database), at
    most most, and the others as (their number, their sum) or None - so that totals add up."""
    most = ROWS_MOST if most is None else most
    rows = sorted(rows, key=lambda r: (-r[1], r[0].encode("utf-8", "surrogatepass")))
    rest = rows[most:]
    return rows[:most], ((len(rest), sum(c for _n, c in rest)) if rest else None)


def table(title, columns, rows, others=None, note=None, refused=None):
    return {"title": title, "columns": list(columns), "rows": [list(r) for r in rows],
            "others": list(others) if others else None, "note": note, "refused": refused}


def grouped(s, tenant, part, span, named=None):
    """A ranked table's rows of one grouped part over the span, or None where more keys hold it than the store reads
    (the table is then refused, never cut)."""
    got = s.report_grouped(tenant, part, span.low, span.high)
    if got is None:
        return None
    counts = {}
    for key, name, count in got:
        row = (True, words.LINE_NOT_READ) if key is None else (False, named(key, name) if named else name)
        counts[row] = counts.get(row, 0) + count
    return [(name, count, fixed) for (fixed, name), count in counts.items()]


def ranked_table(title, column, rows, count_column, note=None):
    """Decision 3, A-5: rows of (name, count, fixed) as one table - the named rows (what an endpoint or a person chose)
    ranked, at most ROWS_MOST, then the console's own fixed rows (not read, declared none, a group not kept, all), kept
    apart and marked so that no name can fold into them, then the others in one row."""
    columns = (column, count_column, words.REPORT_ROW)
    if rows is None:
        return table(title, columns, [], note=note, refused=words.report_groups_past(store.REPORT_GROUPS_MOST))
    shown, others = ranked([(n, c) for n, c, fixed in rows if not fixed])
    fixed = sorted(((n, c) for n, c, f in rows if f), key=lambda r: (-r[1], r[0].encode("utf-8")))
    return table(title, columns, [(n, c, words.REPORT_ROW_NAMED) for n, c in shown] + [
        (n, c, words.REPORT_ROW_FIXED) for n, c in fixed], others=(words.report_others(others[0]), others[1],
                                                                   words.REPORT_ROW_FIXED) if others else None,
        note=note)


def time_rows(span, sight, counts, names, nothing=None):
    """Decision 4: a table of time - each piece of the span with its counts (counts: {name: [a count a piece]}, in the
    order names gives) and its sight; a piece that counts nothing (nothing: the count that says it) over a time not
    wholly seen says so."""
    columns = [words.REPORT_FROM, words.REPORT_TO] + [words.REPORT_COUNTS[n] for n in names] + list(
        words.REPORT_SIGHT_COLUMNS) + [words.REPORT_SAID]
    rows = []
    for i, piece in enumerate(span.pieces):
        seen = sight.of(piece["low"], piece["high"])
        said = []
        if not piece["begun"]:
            said.append(words.REPORT_NOT_BEGUN)
        elif not piece["over"]:
            said.append(words.REPORT_NOT_OVER)
        if piece["changed"]:
            said.append(words.report_clocks(piece["hours"], piece["days"]))
        if piece["high"] <= sight.made:
            said.append(words.REPORT_BEFORE_MADE)
        if nothing and piece["begun"] and all(counts[n][i] == 0 for n in nothing) and not seen["whole"]:
            said.append(words.report_none_unseen(seen))
        rows.append([piece["first"], piece["last"]] + [counts[n][i] for n in names] + [
            seen["blind"], seen["past"], seen["silent"], seen["silent_minutes"]] + ["; ".join(said)])
    return columns, rows


def measured(s, tenant, span):
    """Decision 3: the span measured on the indexes before anything is counted; Past in words to narrow it."""
    got = s.report_measure(tenant, span.low, span.high, bounds())
    for what, most in bounds().items():
        if got[what] > most:
            raise Past(words.report_past(what, most))
    return got


def bounds():
    """Decision 3, A-3: the bounds a span is measured against, each read stopping at its bound and one more."""
    return {"lines": LINES_MOST, "findings": FINDINGS_MOST, "record": RECORD_MOST}


# --- the six reports (decision 2) ----------------------------------------------------------------------------------

def made(s, tenant, kind, span, now, organisation, who, at, page=False):
    """The report of one kind over the span, of the tenant's alone: {kind, title, organisation, span, zone, said: fixed
    words it says, sight: over the whole span, timer: the timer's word or None, tables, rows: the rows shown, made: at,
    by: who}. Refused or Past in words. All of it text and counts, for a file and for the reading API alike; page
    (ADR-0025 B-1): asked by the page's road alone, a time in the timer's word shown in the page's zone."""
    if kind not in KINDS:
        raise Refused(words.REPORT_KIND_WRONG)
    measured(s, tenant, span)
    sight = Sight(s, tenant, span, now)
    fleet = s.report_fleet(tenant)
    if fleet["bounded"]:
        raise Past(words.report_sight_past(store.REPORT_ENDPOINTS_MOST))
    tables, said = [], [words.REPORT_KEPT_STORED, words.REPORT_NOT_SENT]
    cut = lambda part, kind_=None: s.report_cut(tenant, part, span.cuts, kind=kind_)
    if kind == "sight":
        enrolled = sorted(store.millis(m) for m in fleet["enrolled"].values())
        counts = {"enrolled": [sum(1 for m in enrolled if m < p["high"]) for p in span.pieces],
                  "gaps": cut("gaps"), "holes": cut("holes"), "unwritten": cut("unwritten"), "breaks": cut("breaks"),
                  "digests": cut("digests")}
        columns, rows = time_rows(span, sight, counts, ("enrolled", "gaps", "holes", "unwritten", "breaks",
                                                         "digests"), nothing=("gaps", "holes", "unwritten", "breaks",
                                                                              "digests"))   # A-8
        tables.append(table(words.REPORT_BY_TIME, columns, rows))
        blind_now = sum(1 for e in fleet["endpoints"] if e["blind"])
        said += [words.REPORT_NO_HEARTBEAT, words.report_blind_now(blind_now, len(fleet["endpoints"]))]
    elif kind in ("alarms", "endpoints"):
        columns, rows = time_rows(span, sight, {"alarms": cut("alarms")}, ("alarms",), nothing=("alarms",))
        tables.append(table(words.REPORT_BY_TIME, columns, rows))
        if kind == "alarms":
            tables.append(ranked_table(words.REPORT_BY_RULE, words.RULE, grouped(s, tenant, "rule", span),
                                       words.REPORT_ALARMS))
            levels = grouped(s, tenant, "level", span)
            tables.append(ranked_table(words.REPORT_BY_LEVEL, words.LEVEL, levels, words.REPORT_ALARMS))
            tables.append(ranked_table(words.REPORT_BY_TECHNIQUE, words.TECHNIQUES, techniques(s, tenant, span),
                                       words.REPORT_ALARMS, note=words.REPORT_TECHNIQUES_NOTE))
            tables.append(ranked_table(words.REPORT_BY_PROGRAM, words.PROGRAM, grouped(s, tenant, "program", span),
                                       words.REPORT_ALARMS))
            said += [words.TECHNIQUES_SAID, words.REPORT_PERSON]
        else:
            by_endpoint = grouped(s, tenant, "endpoint", span)
            tables.append(ranked_table(words.REPORT_BY_ENDPOINT, words.REPORT_ENDPOINT, by_endpoint,
                                       words.REPORT_ALARMS))
            tables.append(ranked_table(words.REPORT_BY_GROUP, words.REPORT_GROUP, by_group(s, tenant, span, fleet),
                                       words.REPORT_ALARMS, note=words.REPORT_GROUP_NOW))
            said += [words.REPORT_PERSON, words.REPORT_GROUP_NOW]
    elif kind == "places":
        columns, rows = time_rows(span, sight, {"reaches": cut("reaches")}, ("reaches",), nothing=("reaches",))
        tables.append(table(words.REPORT_BY_TIME, columns, rows))
        tables.append(ranked_table(words.REPORT_REACHES_BY_ENDPOINT, words.REPORT_ENDPOINT,
                                   grouped(s, tenant, "reach_endpoint", span), words.REPORT_REACHES))
        tables.append(ranked_table(words.REPORT_REACHES_BY_RULE, words.RULE, grouped(s, tenant, "reach_rule", span),
                                   words.REPORT_REACHES))
        tables.append(places_now(fleet))
        said += [words.REPORT_PLACES_SAID, words.REPORT_PERSON]
    elif kind == "acts":
        columns, rows = time_rows(span, sight, {"record": cut("record")}, ("record",), nothing=("record",))
        tables.append(table(words.REPORT_BY_TIME, columns, rows))
        kinds, first, last, count = acts(s, tenant, span)
        tables.append(table(words.REPORT_ACTS_BY_KIND, (words.REPORT_ACT_KIND, words.REPORT_LINES),
                            [(k, kinds[k]) for k in words.RECORD_KIND_NAMES + (words.RECORD_OTHER,) if kinds.get(k)]))
        said.append(words.report_chain(count, chain(s, tenant, first, last) if count else []))
    else:
        counts = {name: cut("acts", act) for name, act in words.REPORT_CASE_ACTS}
        columns, rows = time_rows(span, sight, counts, tuple(n for n, _a in words.REPORT_CASE_ACTS))
        tables.append(table(words.REPORT_BY_TIME, columns, rows))
        tables.append(notices_now(fleet))
        said.append(words.REPORT_NOTICES_SAID)
    whole = sight.of(span.low, span.high)
    return {"kind": kind, "title": words.REPORT_KINDS[kind], "organisation": organisation, "span": span.said(),
            "first": span.first.isoformat(), "last": span.last.isoformat(), "grain": span.grain, "zone": span.zone,
            "week": span.week, "said": said, "sight": words.report_sight_said(whole),
            "timer": timer_word(sight.passed, span.high, now, page=page), "tables": tables, "made": at, "by": who,
            "rows": sum(len(t["rows"]) + (1 if t["others"] else 0) for t in tables)}


def techniques(s, tenant, span):
    """Decision 2 (b): the alarms by technique as declared - a line that declares several is counted under each; one
    that declared none, and one whose techniques were not read, are rows of their own."""
    got = s.report_grouped(tenant, "techniques", span.low, span.high)
    if got is None:
        return None
    counts = {}
    for key, _name, count in got:
        if key is None:
            rows = [(True, words.LINE_NOT_READ)]
        else:
            rows = [(False, t) for t in store.techniques_of(key)] or [(True, words.TECHNIQUES_NONE)]
        for row in rows:
            counts[row] = counts.get(row, 0) + count
    return [(name, count, fixed) for (fixed, name), count in counts.items()]


def by_group(s, tenant, span, fleet):
    """Decision 2 (c): the alarms by the group each endpoint is in now (said as now)."""
    got = s.report_grouped(tenant, "endpoint", span.low, span.high)
    if got is None:
        return None
    counts = {}
    for key, _name, count in got:
        if key not in fleet["groups"]:
            row = (True, store.ALL_NAME)   # A-5: the console's own rows - all, and a group not kept - kept apart
        elif fleet["groups"][key] is None or fleet["groups"][key] == store.ALL_NAME:
            row = (True, words.GROUP_NOT_KEPT if fleet["groups"][key] is None else store.ALL_NAME)
        else:
            row = (False, fleet["groups"][key])
        counts[row] = counts.get(row, 0) + count
    return [(name, count, fixed) for (fixed, name), count in counts.items()]


def places_now(fleet):
    """Decision 2 (d): the protected places by state as each endpoint last said them, with the endpoints that never
    said - states and counts, never a label (T-15)."""
    states, said, unsaid = {}, 0, 0
    for e in fleet["endpoints"]:
        listed = fleet["places"].get(e["key"], None)
        if listed is None:
            unsaid += 1
            continue
        said += 1
        for state in listed:
            states[state] = states.get(state, 0) + 1
    rows = [(words.REPORT_PLACE_STATES[st], states.get(st, 0)) for st in store.PLACE_STATES]
    rows += [(words.REPORT_ENDPOINTS_SAID, said), (words.REPORT_ENDPOINTS_UNSAID, unsaid)]
    return table(words.REPORT_PLACES_NOW, (words.REPORT_WHAT, words.REPORT_COUNT), rows, note=words.REPORT_AS_NOW)


def notices_now(fleet):
    """Decision 2 (f): the notices to persons, as the totals each endpoint last said since its service began - not of
    this span, said so."""
    total, said = {"made": 0, "policy": 0, "nobody": 0}, 0
    for e in fleet["endpoints"]:
        got = fleet["notices"].get(e["key"])
        if got is None:
            continue
        said += 1
        for k in total:
            total[k] += got[k]
    rows = [(words.REPORT_NOTICES[k], total[k]) for k in ("made", "policy", "nobody")]
    rows += [(words.REPORT_ENDPOINTS_SAID, said), (words.REPORT_ENDPOINTS_UNSAID, len(fleet["endpoints"]) - said)]
    return table(words.REPORT_NOTICES_TITLE, (words.REPORT_WHAT, words.REPORT_COUNT), rows,
                 note=words.REPORT_NOTICES_SAID)


def act_kind(what):
    """Decision 2 (e): the kind of a line of the record by its own words, from the one fixed table
    (words.RECORD_KINDS); a line of no known form is other, never dropped."""
    for name, beginnings in words.RECORD_KINDS:
        if what.startswith(beginnings):
            return name
    return words.RECORD_OTHER


def acts(s, tenant, span):
    """The record's lines of the span by kind, read in bounded batches: ({kind: count}, the first's seq, the last's,
    how many)."""
    kinds, after, first, count, batch = {}, 0, 0, 0, min(store.BATCH, store.BATCH_MOST)
    while True:
        rows = s.report_record(tenant, span.low, span.high, after=after, limit=batch)
        for row in rows:
            first = first or row["seq"]
            name = act_kind(row["what"])
            kinds[name] = kinds.get(name, 0) + 1
        count += len(rows)
        if len(rows) < batch:
            return kinds, first, rows[-1]["seq"] if rows else after, count
        after = rows[-1]["seq"]


def chain(s, tenant, first, last):
    """A-2 (F-2): the problems of the record's chain from the line numbered first to the one numbered last, checked whole
    in the batches the store allows (store.BATCH_MOST), each held to the line before it - or None where it could not be
    checked whole: past the report's own bound of lines, or a fault of the store's."""
    if last - first + 1 > RECORD_MOST:
        return None
    problems, after = [], first - 1
    try:
        while after < last:
            n = min(store.BATCH_MOST, last - after)
            problems += s.record_check(tenant, after=after, limit=n)
            after += n
    except store.StoreError:
        return None
    return problems


# --- the provider's report (decision 6) ----------------------------------------------------------------------------

def customer_counts(s, customer, span, now):
    """One customer's counts over the span, read inside that customer alone - or {said: why not}: never a nought."""
    try:
        got = s.report_measure(customer, span.low, span.high, bounds())
        for what, most in bounds().items():
            if got[what] > most:
                return {"said": words.report_past(what, most)}
        fleet = s.report_fleet(customer)
        if fleet["bounded"]:
            return {"said": words.report_sight_past(store.REPORT_ENDPOINTS_MOST)}
        sight = Sight(s, customer, span, now).of(span.low, span.high)
        levels = s.report_grouped(customer, "level", span.low, span.high)
        if levels is None:
            return {"said": words.report_groups_past(store.REPORT_GROUPS_MOST)}
        by_level = {level: 0 for level in LEVELS}
        unread = 0
        for key, _name, count in levels:
            if key in by_level:
                by_level[key] += count
            else:
                unread += count
        cuts = [span.low, span.high]
        return {"enrolled": sum(1 for m in fleet["enrolled"].values() if store.millis(m) < span.high),
                "levels": by_level, "unread": unread, "silent": sight["silent"],
                "silent_minutes": sight["silent_minutes"], "blind": sight["blind"], "past": sight["past"],
                "gaps": s.report_cut(customer, "gaps", cuts)[0], "breaks": s.report_cut(customer, "breaks", cuts)[0],
                "cases": sum(s.report_cut(customer, "acts", cuts, kind=k)[0] for k in ("made", "made from")),
                "exported": s.report_cut(customer, "acts", cuts, kind="exported")[0], "acts": got["record"],
                "said": None}
    except Refused as exc:
        return {"said": exc.args[0]}
    except store.NotServed:   # ADR-0023 decisions 4, 6: said, never a nought
        return {"said": words.customer_not_served(s.served(customer) or words.NOT_SERVED_UNSAID)}
    except store.Busy:
        return {"said": words.CUSTOMER_BUSY}
    except store.StoreError:
        return {"said": words.REPORT_CUSTOMER_UNREAD}


def provider_made(s, span, now, who, at, reads=None, daily=None, page=False):
    """Decision 6: one row for each customer, at most CUSTOMERS_MOST, read one after another through each customer's own
    calls (D-10), counts alone - nothing of a customer's content; the others in one row, not read. {span, zone, week,
    rows: [{tenant, name, suffix, counts}], others: their number, tables, ...}. page: as made()'s (ADR-0025 B-1)."""
    listed, after = [], None
    while len(listed) <= CUSTOMERS_MOST:
        got = s.directory(after=after, limit=store.BATCH)
        listed += got
        if len(got) < store.BATCH:
            break
        after = got[-1]["name"]
    shown, others = listed[:CUSTOMERS_MOST], len(listed[CUSTOMERS_MOST:])
    if len(listed) > CUSTOMERS_MOST:   # the others counted in the directory alone, never read
        after = listed[-1]["name"]
        while others < DIRECTORY_MOST:
            got = s.directory(after=after, limit=store.BATCH)
            others += len(got)
            if len(got) < store.BATCH:
                break
            after = got[-1]["name"]
    rows, read = [], []

    def one(customer):   # ADR-0023 C-1: its counts, then its day's line, both under its own deadline
        counts = customer_counts(s, customer, span, now)
        if counts.get("said") is None and not apart.in_time():   # its deadline fell: nothing written, nothing shown
            return {"said": words.customer_not_reached(apart.REPORT_SECONDS)}
        if counts.get("said") is None and daily is not None:
            try:   # F-10 (T-1): the store reads the deadline again after the line, and undoes it where it fell then;
                daily(customer)   # N-4: written before its counts can be shown, so no reading is shown without it
            except store.Late:
                return {"said": words.customer_not_reached(apart.REPORT_SECONDS)}
            except store.StoreError:
                return {"said": words.REPORT_LINE_UNWRITTEN}
        return counts
    got = (reads or apart.SHARED).each("report", [e["tenant"] for e in shown if e.get("state") not in store.REMOVED],
                                       one, apart.REPORT_SECONDS,   # ADR-0023 decision 6: each by a deadline of its
                                       whole=apart.WHOLE_SECONDS)   # own; K-8 q-1: and the whole by its bound
    for entry in shown:
        customer = entry["tenant"]
        kind, counts = got.get(customer, (None, None))
        if entry.get("state") == store.DETACHED:   # ADR-0023 decision 7: said, never read, never a nought
            counts = {"said": told(page, lambda since, let_go: words.customer_detached(since or "-", let_go),
                                   store.detached_at(entry.get("why")), store.let_go_at(entry.get("why")), times=2)}
        elif entry.get("state") == store.DESTROYED:
            counts = {"said": words.customer_destroyed(entry.get("why") or "-")}
        elif kind == apart.LATE:   # F-10 (T-1): its line undone where its deadline fell before the line was checked;
            counts = {"said": words.customer_not_reached(apart.REPORT_SECONDS)}   # N-4: else it stands (below)
        elif kind in (apart.CUT, apart.CUT_BEGUN):   # K-8 q-1: the whole bound fell. N-4: where it fell between the
            #   line's writing and the read's end, the line stands in that customer's own record for a reading whose
            #   counts the operator was not shown; the next report of that day finds it and writes no second
            counts = {"said": words.customer_cut(apart.WHOLE_SECONDS, kind == apart.CUT_BEGUN, "report")}
        elif kind in (apart.RUNNING, apart.CROWDED):   # C-6
            counts = {"said": words.CUSTOMER_RUNNING if kind == apart.RUNNING else words.CUSTOMER_CROWDED}
        elif kind == apart.FAULT:
            counts = {"said": words.REPORT_CUSTOMER_UNREAD}
        rows.append({"tenant": customer, "name": entry["name"], "suffix": entry["suffix"], "counts": counts})
        if counts.get("said") is None:   # C-1: the report is made of what was read, its line written there alone
            read.append(customer)
    columns = [words.REPORT_CUSTOMER, words.REPORT_SUFFIX] + list(words.PROVIDER_COLUMNS) + [words.REPORT_SAID]
    cells = []
    for r in rows:
        c = r["counts"]
        if c["said"] is not None:
            cells.append([r["name"], r["suffix"]] + [""] * len(words.PROVIDER_COLUMNS) + [c["said"]])
            continue
        cells.append([r["name"], r["suffix"], c["enrolled"]] + [c["levels"][level] for level in LEVELS] + [
            c["unread"], c["silent"], c["silent_minutes"], c["blind"], c["past"], c["gaps"], c["breaks"], c["cases"],
            c["exported"], c["acts"], words.report_customer_seen(c)])
    tables = [table(words.PROVIDER_TABLE, columns, cells, others=(words.report_customers_others(
        others, CUSTOMERS_MOST, others >= DIRECTORY_MOST), "") if others else None)]
    return {"kind": "provider", "title": words.PROVIDER_REPORT_TITLE, "organisation": words.PROVIDER_REPORT_WHOSE,
            "span": span.said(), "first": span.first.isoformat(), "last": span.last.isoformat(), "grain": "period",
            "zone": span.zone, "week": span.week, "said": [words.PROVIDER_REPORT_SAID, words.REPORT_NOT_SENT,
                                                            words.PROVIDER_READ_APART],
            "sight": None, "timer": None, "tables": tables, "made": at, "by": who, "read": read, "others": others,
            "rows": len(cells) + (1 if others else 0)}


# --- the file (decision 1) -----------------------------------------------------------------------------------------

def cleaned(value, said):
    """A cell's text: controls and the characters that reorder what is read replaced (counted in said["replaced"]), and
    a leading mark where it would begin a formula (counted in said["marked"]) - T-18."""
    text = "" if value is None else str(value)
    out = []
    for ch in text:
        if ord(ch) < 32 or 127 <= ord(ch) < 160 or ch in store.REORDERING or ch in ("\u2028", "\u2029"):
            out.append(REPLACED)
            said["replaced"] += 1
        else:
            out.append(ch)
    text = "".join(out)
    if opens_formula(value):
        said["marked"] += 1
        text = MARK + text
    return text


def opens_formula(value):
    """A-1: whether a cell's text, after any leading blank of any kind, opens with a sign of FORMULA, or opens with a
    tab or a line's end (OPENINGS) - judged on the text as given, before anything of it is replaced."""
    for ch in "" if value is None else str(value):
        if ch in OPENINGS:
            return True
        if ch.isspace() or unicodedata.category(ch) in ("Zs", "Cf"):
            continue
        return ch in FORMULA
    return False


def file_of(report):
    """Decision 1: the report as one file - comma-separated, UTF-8, every cell quoted, made in memory by the standard
    library: its head (the report, the organisation, the span, the zone it was cut by, when and by whom it was made, the
    sight over the span, what was marked and replaced), then each table. Returns (its bytes, its name)."""
    said = {"replaced": 0, "marked": 0}
    body = []
    for t in report["tables"]:
        body.append([cleaned(t["title"], said)])
        if t["refused"]:
            body.append([cleaned(t["refused"], said)])
        else:
            body.append([cleaned(c, said) for c in t["columns"]])
            body += [[cleaned(c, said) for c in row] for row in t["rows"]]
            if t["others"]:
                body.append([cleaned(c, said) for c in t["others"]])
        if t["note"]:
            body.append([cleaned(t["note"], said)])
        body.append([])
    head = [[words.FILE_REPORT, report["title"]], [words.FILE_ORGANISATION, report["organisation"]],
            [words.FILE_SPAN, report["span"]], [words.FILE_ZONE, words.file_zone(report["zone"], report["week"])],
            [words.FILE_MADE, report["made"]], [words.FILE_BY, report["by"]]]
    if report["sight"] is not None:
        head.append([words.FILE_SIGHT, report["sight"]])
    if report["timer"]:
        head.append([words.FILE_TIMER, report["timer"]])
    head += [[words.FILE_SAID, s] for s in report["said"]]
    head = [[cleaned(c, said) for c in row] for row in head]
    head.append([words.FILE_CELLS, words.file_cells(said["marked"], said["replaced"], MARK)])
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    writer.writerows(head + [[]] + body)
    name = "raqib2-report-%s-%s-to-%s.csv" % (report["kind"], report["first"], report["last"])
    return buffer.getvalue().encode("utf-8"), name
