"""ADR-0009 decision 4: an engine's file collected from an endpoint, set against what the server kept of each run of
the agent's - its count and its chain value.

A run of the agent's begins at the file's start (a new file, or the file sent again), so the lines it counted are
the file's first `count` whole lines. Their chain value is worked out again - store.chain_value() over each line's
digest, the engine's own (raqib.event.digest of its bytes, a carriage return before its end aside), in order - and
set against the value kept: the same, the file agrees; another, or fewer lines, it does not (a line of them was
changed, added or removed since). A run the server kept no value of is said as not kept. Nothing here reads a
database or a clock: the runs are given (Store.runs() of the endpoint, within its own tenant).
"""

from raqib import event

from raqib2.server import store

AGREES, DOES_NOT, NOT_KEPT = "agrees", "does not agree", "not kept"


def lines_of(handle):
    """The file's whole lines, each its bytes without its newline; a last part with no newline is not yet a line."""
    for line in handle:
        if line.endswith(b"\n"):
            yield event.bare(line[:-1])


def against(handle, runs):
    """Each run ({run, count, chain}, as Store.runs() gives them) set against the file open for reading in binary:
    [{run, count, answer: AGREES, DOES_NOT or NOT_KEPT, why}], in the order given. The file is read once."""
    wanted = sorted({r["count"] for r in runs if r.get("chain") is not None})
    values, value, read = {}, store.CHAIN_FIRST, 0
    left = iter(wanted)
    target = next(left, None)
    for raw in lines_of(handle):
        if target is None:
            break
        value = store.chain_value(value, event.digest(raw))
        read += 1
        while target is not None and read == target:
            values[target] = value
            target = next(left, None)
    out = []
    for r in runs:
        count, chain = r["count"], r.get("chain")
        if chain is None:
            answer, why = NOT_KEPT, ("the server kept no chain value of this run: it was begun before the server "
                                     "kept them, or a gap of it came with no digest")
        elif count not in values:
            answer, why = DOES_NOT, ("the file holds %d whole lines, fewer than the %d this run counted: it is not the "
                                     "one this run read, or was changed since" % (read, count))
        elif values[count] != chain:
            answer, why = DOES_NOT, ("the file's first %d lines are not the lines this run counted: the file is not "
                                     "the one this run read, or was changed since" % count)
        else:
            answer, why = AGREES, "the file's first %d lines are the lines this run counted" % count
        out.append({"run": r["run"], "count": count, "answer": answer, "why": why})
    return out
