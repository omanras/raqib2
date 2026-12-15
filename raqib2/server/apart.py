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

DONE, LATE, FAULT = "done", "late", "fault"
_LOCAL = threading.local()   # the deadline of the read the current thread runs (C-1)


def in_time():
    """C-1: whether the read this thread runs is still within its deadline (True outside a read of each())."""
    ends = getattr(_LOCAL, "ends", None)
    return ends is None or time.monotonic() < ends


class Apart:
    """The reads of each customer apart, by kind ("page", "report", "timer"); one for the console."""

    def __init__(self):
        self._lock = threading.Lock()
        self._late = set()   # (kind, tenant) of a read past its deadline that still runs

    def running_late(self, kind):
        """The customers whose read of this kind is past its deadline and still runs."""
        with self._lock:
            return sorted(t for k, t in self._late if k == kind)

    def each(self, kind, tenants, read, seconds, at_once=AT_ONCE, clock=time.monotonic):
        """read(tenant) for each tenant, at most at_once at a time, each by a deadline of seconds from its own start.
        Returns {tenant: (DONE, its value) | (LATE, None) | (FAULT, the exception)} - every tenant given, none left
        out. A tenant whose earlier read of this kind still runs past its deadline is LATE at once."""
        tenants = list(tenants)
        results, running, waiting = {}, {}, list(tenants)
        finished = queue.Queue()

        def work(tenant, state, ends):
            _LOCAL.ends = ends
            try:
                box = (DONE, read(tenant))
            except Exception as exc:   # said as the customer's own row; the others go on
                box = (FAULT, exc)
            with self._lock:
                state["ended"] = True
                self._late.discard((kind, tenant))
            finished.put((tenant, box))

        while waiting or running:
            while waiting and len(running) < at_once:
                tenant = waiting.pop(0)
                with self._lock:
                    still = (kind, tenant) in self._late
                if still:
                    results[tenant] = (LATE, None)
                    continue
                state = {"ended": False}
                running[tenant] = (clock() + seconds, state)
                threading.Thread(target=work, args=(tenant, state, time.monotonic() + seconds), daemon=True,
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
                    results[tenant] = (LATE, None)
                continue
            if tenant in running:
                del running[tenant]
                results[tenant] = box
        return {t: results[t] for t in tenants}


SHARED = Apart()   # the console's, the report's and the timer's: one table of reads past their deadline
