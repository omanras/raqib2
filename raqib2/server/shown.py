"""ADR-0025: a time shown in the organisation's own time - the one way of showing (time_shown), the zone of the page
being made (shown_in), and the words of words.py that hold a kept time (Told, each time in them given as Kept).

Apart from web.py (Amendment A, A-1), so that what makes words for a page and for what leaves alike - a report, a
certificate's refusal - gives them once: on a page each time in them is shown in the page's zone, its kept form beside
it; as text (str) - a report's file, a command's answer, a log, the record - they are the words as they were, the kept
form in them, byte for byte (decisions 1 and 8). Amendment B-1: a report is made of text, for its file and for the
reading API alike, and the page's road alone asks these words of it (report.told): no object of this module reaches an
answer that leaves. Nothing here reads a clock, a store or a request."""

import contextlib
import contextvars
import datetime
import re
import secrets

from . import store, words

# Decision 2: a kept time read whole - the one written form, or a certificate's own (to the second, with Z).
SHOWN_FORM = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(\.[0-9]{3})?Z\Z")
SHOWN = contextvars.ContextVar("shown", default=None)   # decision 3: the zone of the page being made, its request's
SHOWN_UTC = {"tz": datetime.timezone.utc, "zone": store.ZONE_UTC, "provider": False, "unread": False}


def offset_said(offset):
    """An offset from UTC as +04:00 or -03:30 (and its seconds, where a zone's history holds them: never rounded)."""
    total = offset.days * 86400 + offset.seconds
    sign, total = "-" if total < 0 else "+", abs(total)
    said = "%s%02d:%02d" % (sign, total // 3600, total % 3600 // 60)
    return said + (":%02d" % (total % 60) if total % 60 else "")


def time_shown(kept, tz):
    """Decision 2, the one way of showing: a kept time as the same instant in tz - the day, the time to the second (cut,
    never rounded) and the zone's offset from UTC at that instant, always (2026-11-28 14:00:00 +04:00); None where it
    is not a kept time read whole."""
    given = SHOWN_FORM.match(kept) if isinstance(kept, str) else None
    if given is None:
        return None
    try:
        moment = datetime.datetime.strptime(given.group(1), "%Y-%m-%dT%H:%M:%S").replace(
            tzinfo=datetime.timezone.utc).astimezone(tz)
    except (ValueError, OverflowError):
        return None
    return "%04d-%02d-%02d %02d:%02d:%02d %s" % (moment.year, moment.month, moment.day, moment.hour, moment.minute,
                                                moment.second, offset_said(moment.utcoffset()))


@contextlib.contextmanager
def shown_in(tz, zone, provider=False, unread=False):
    """Decision 3: the zone a page is made in, for the page alone (UTC where none is)."""
    token = SHOWN.set({"tz": tz, "zone": zone, "provider": provider, "unread": unread})
    try:
        yield
    finally:
        SHOWN.reset(token)


def shown_zone():
    return SHOWN.get() or SHOWN_UTC


class Html(str):
    """Markup the page takes as it is (its __html__): made here alone, every text in it escaped (escape)."""

    def __html__(self):
        return self


def escape(text):
    """A text escaped as the pages escape it (&, <, >, the two quotes)."""
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&#34;")
            .replace("'", "&#39;"))


def time_markup(value, otherwise=None):
    """Decision 4, the one filter: a kept time as its shown form in the page's zone, the kept form beside it in the time
    element's datetime; a kept time that cannot be read shown as it is kept, marked, never guessed. A value that is not
    a kept time - None, empty (otherwise, where given, in its place), a count - is shown as today."""
    if value is None or value == "":
        return otherwise if otherwise is not None else value
    if not isinstance(value, str):
        return value
    shown = time_shown(value, shown_zone()["tz"])
    if shown is None:
        return Html('<span class="unread">%s</span> <span class="quiet">(%s)</span>' % (escape(value),
                                                                                       escape(words.TIME_AS_KEPT)))
    return Html('<time datetime="%s">%s</time>' % (escape(value), escape(shown)))


class Kept(str):
    """Decision 4: a kept time given to words (Told), shown through the one filter where the words are shown."""


def kept(value, otherwise=None):
    """The filter that marks a kept time given to words; empty or None: otherwise, where given."""
    if isinstance(value, str) and value:
        return Kept(value)
    return otherwise if otherwise is not None else value


def said_together(*parts):
    """Words said one after the other, those given (Told, where one holds a kept time)."""
    return " ".join(p for p in parts if p)


class Told:
    """Decision 4: words of words.py that hold a kept time (each given as Kept). On a page, each such time is shown
    through the one filter and the rest escaped; as text, the words as they are, the kept form in them."""

    def __init__(self, said, *given):
        self.said, self.given = said, given

    def __str__(self):
        return self.said(*[str(g) if isinstance(g, (Kept, Told)) else g for g in self.given])

    def __eq__(self, other):   # the same words, as text
        return str(self) == (str(other) if isinstance(other, (str, Told)) else other)

    def __hash__(self):
        return hash(str(self))

    def __html__(self):
        marks, given = [], []
        for value in self.given:
            if isinstance(value, (Kept, Told)):   # a time, or words that hold one
                mark = "\x00%d.%s\x00" % (len(marks), secrets.token_hex(8))
                marks.append((mark, str(time_markup(str(value))) if isinstance(value, Kept) else value.__html__()))
                given.append(mark)
            else:
                given.append(value)
        text = escape(self.said(*given))
        for mark, markup in marks:
            text = text.replace(mark, markup)
        return text
