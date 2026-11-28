"""Append lines of one run, written by the engine's own writer, to an engine event file, for a look by hand at the
ingest (ADR-0004); not a test module. On one machine, the console on a loopback port, a SQLite file:

    python -m raqib2.cli server init --db sqlite:///console.db --organisation "Example organisation"
    python -m raqib2.cli server run --db sqlite:///console.db
      (in a browser at http://127.0.0.1:8443/: the first run with the code init printed, sign in, then
       Enrolment: make a token)
    python -m raqib2.cli agent enrol --server http://127.0.0.1:8443 --token TOKEN --name laptop-1.example \
        --home agent-home --events events.jsonl
    python tests/engine_lines_by_hand.py --events events.jsonl --run run-1 --findings 2
    python -m raqib2.cli agent run --once --home agent-home
    python -m raqib2.cli agent status --home agent-home
      (the Endpoint page of laptop-1.example shows the lines; stop sending for three beats and the console's
       timer says a silence on the Findings page; run the agent again and it is heard again)

Each call appends a run of its own (give a new --run each time): a start, the findings asked for, and a hole.
Names are made up, of .example.
"""

import argparse
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [p for p in (os.path.dirname(HERE), HERE) if p not in sys.path]

import server_fixtures as fx   # noqa: E402


def main(argv=None):
    top = argparse.ArgumentParser(description="Append a run of engine lines to an event file, for a look by hand.")
    top.add_argument("--events", required=True, metavar="FILE", help="the engine's event file the agent reads")
    top.add_argument("--run", required=True, metavar="ID", help="the run's id, a new one each time")
    top.add_argument("--findings", type=int, default=1, metavar="N", help="findings in the run (default 1)")
    args = top.parse_args(argv)
    moment = datetime.datetime.now(datetime.timezone.utc)
    at = moment.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (moment.microsecond // 1000)
    wanted = [("watch", at, None)] + [
        ("finding", at, {"summary": "a made-up finding %d of %s" % (i + 1, args.run), "path": "/srv/made-up/%d" % i})
        for i in range(args.findings)] + [("hole", at, "a made-up hole of %s" % args.run)]
    part = args.events + ".part"
    lines = fx.engine_lines(part, args.run, "made-up-host.example", 60.0, wanted)
    with open(args.events, "ab") as handle:
        handle.write(b"".join(line + b"\n" for line in lines))
    os.remove(part)
    print("appended %d lines of the run %s to %s" % (len(lines), args.run, args.events))
    return 0


if __name__ == "__main__":
    sys.exit(main())
