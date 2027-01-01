"""ADR-0023 decision 6: the provider's reads of its customers, each customer apart - a deadline of its own, at most
four at once - so that a customer whose store is slow, not served or older is a row that says so, never waited for,
and the next customer is read on time.

A read past its deadline is not stopped (nothing here stops a thread: it ends when its store answers); it is said as
"not reached", and while it still runs no other read of that kind is begun for that customer - so that a store that
never answers holds one thread of each kind, not one for each page shown."""

import queue
import threading
import time

AT_ONCE = 4            # decision 6: at most four customers read at once
PAGE_SECONDS = 2       # decision 6: a customer's reads on a page (the master page)
REPORT_SECONDS = 10    # decision 6: a customer's reads in the provider's report
TIMER_SECONDS = 10     # decision 6: the timer's pass of a customer, bounded likewise (chosen as the report's)
WHOLE_SECONDS = 10     # K-8 q-1: the whole time of the page of all customers, and of the provider's report (chosen;
#                        NOT measured until P10.6) - a customer not read by then is a row that says so

DONE, LATE, FAULT = "done", "late", "fault"
CUT, CUT_BEGUN = "cut", "cut begun"   # K-8 q-1: the whole bound fell before its read began / before its read ended
RUNNING, CROWDED = "running", "crowded"   # C-6: a read of that kind of that customer runs already; too many run late
LATE_MOST = 8   # C-6: the reads past their deadline the installation lets run, of one family; beyond, none is begun
TIMER_KINDS = ("timer", "lapse", "recheck", "retry", "owed", "code")   # F-10 (T-2): the timer's own family, counted
#                              apart, so that the provider's late reads never keep its passes from beginning
LOOK_KINDS = ("key",)   # ADR-0029 AM-1: a look at a customer's key held as in trouble, a third family: its late reads
#                              keep no pass of the timer's and no page's read from beginning, and neither keeps a look
_LOCAL = threading.local()   # the deadline of the read the current thread runs (C-1)


def family_of(kind):
    """F-10 (T-2), ADR-0029 AM-1: the family a read of this kind is counted in where it runs late - the timer's own,
    the looks', or the third, every other kind (the pages' and the report's)."""
    return "timer" if kind in TIMER_KINDS else "look" if kind in LOOK_KINDS else "page"


def in_time():
    """C-1: whether the read this thread runs is still within its deadline (True outside a read of each())."""
    ends = getattr(_LOCAL, "ends", None)
    return ends is None or time.monotonic() < ends


def remaining_ms():
    """C-6: the milliseconds left of the read this thread runs (at least 1), or None outside a read of each() - the
    statement's own deadline a database server is given for it."""
    ends = getattr(_LOCAL, "ends", None)
    return None if ends is None else max(1, int((ends - time.monotonic()) * 1000))


class Apart:
    """The reads of each customer apart, by kind ("page", "report", "timer"); one for the console."""

    def __init__(self):
        self._lock = threading.Lock()
        self._running = set()   # C-6: (kind, tenant) of every read running, marked from its start
        self._late = set()      # (kind, tenant) of a read past its deadline that still runs

    def running_late(self, kind=None):
        """The customers whose read of this kind (any, where None) is past its deadline and still runs."""
        with self._lock:
            return sorted(t for k, t in self._late if kind is None or k == kind)

    def each(self, kind, tenants, read, seconds, at_once=AT_ONCE, clock=time.monotonic, whole=None):
        """read(tenant) for each tenant, at most at_once at a time, each by a deadline of seconds from its own start.
        Returns {tenant: (DONE, its value) | (LATE, None) | (FAULT, the exception)} - every tenant given, none left
        out. A tenant whose earlier read of this kind still runs past its deadline is LATE at once. K-8 q-1: whole, a
        bound in seconds on the whole of it - no read is begun after it falls (CUT; M-7: read before every begin, N-9:
        after the lock is held, so that a customer not begun never enters the late reads) and none is waited for past
        it: a read's own deadline is never later than it, and one it ends before that read's own is CUT_BEGUN. Which
        customers are read first when it cuts is not ruled: the order given (NOT built)."""
        tenants = list(tenants)
        results, running, waiting = {}, {}, list(tenants)
        finished = queue.Queue()
        bound = None if whole is None else clock() + whole

        def work(tenant, state, ends):
            _LOCAL.ends = ends
            try:
                box = (DONE, read(tenant))
            except Exception as exc:   # said as the customer's own row; the others go on
                box = (FAULT, exc)
            with self._lock:
                state["ended"] = True
                self._late.discard((kind, tenant))
                self._running.discard((kind, tenant))
            finished.put((tenant, box))

        while waiting or running:
            if bound is not None and waiting and clock() >= bound:   # K-8 q-1: none begun once the whole bound fell
                for tenant in waiting:
                    results[tenant] = (CUT, None)
                waiting = []
            while waiting and len(running) < at_once:
                tenant = waiting[0]
                with self._lock:   # C-6: at most one read of a kind for a customer, marked from its start
                    now = clock()   # M-7, N-9: the whole bound judged before every begin, on a clock read after the
                    fell = bound is not None and now >= bound   # lock is held - none is begun once it fell
                    if not fell:
                        waiting.pop(0)
                        if (kind, tenant) in self._running:
                            results[tenant] = (RUNNING, None)
                            continue
                        family = family_of(kind)   # F-10 (T-2), AM-1: counted within its own family
                        if sum(1 for k, _t in self._late if family_of(k) == family) >= LATE_MOST:
                            results[tenant] = (CROWDED, None)
                            continue
                        self._running.add((kind, tenant))
                        own = seconds if bound is None else min(seconds, bound - now)   # K-8: never past the bound
                        ends = now + own if clock is time.monotonic else time.monotonic() + own   # N-9: the thread's
                if fell:   # deadline from that same reading where the clock is its own - never later than the bound
                    for tenant in waiting:
                        results[tenant] = (CUT, None)
                    waiting = []
                    break
                state = {"ended": False}
                state["cut"] = own < seconds   # one it shortens is said as cut by it, not as late
                running[tenant] = (now + own, state)
                threading.Thread(target=work, args=(tenant, state, ends), daemon=True,
                                 name="raqib2-apart-%s" % kind).start()
            if not running:
                continue
            first = min(ends for ends, _state in running.values())
            try:
                tenant, box = finished.get(timeout=max(0.0, first - clock()))
            except queue.Empty:
                now = clock()
                for tenant, (ends, state) in list(running.items()):
                    if ends > now:
                        continue
                    with self._lock:
                        if state["ended"]:   # it ended as its deadline fell: its answer is in the queue
                            continue
                        self._late.add((kind, tenant))
                    del running[tenant]
                    results[tenant] = (CUT_BEGUN if state.get("cut") else LATE, None)
                continue
            if tenant in running:
                del running[tenant]
                results[tenant] = box
        return {t: results[t] for t in tenants}


SHARED = Apart()   # the console's, the report's and the timer's: one table of reads past their deadline
