#!/usr/bin/env python3
"""Says whether a reel is due now. GitHub starts scheduled runs late and sometimes skips one, so the workflow asks
several times an hour, and this lets exactly one run through for each slot. usage: due.py  (prints yes or no)"""
import datetime as dt, json, os
from pathlib import Path

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SLOTS = ["08:20", "12:20", "18:20", "20:50"]  # India time. Making and posting takes about 5 minutes more
LATE = dt.timedelta(minutes=100)  # after this the slot is given up


def due(now, posted):
    for s in SLOTS:
        start = now.replace(hour=int(s[:2]), minute=int(s[3:]), second=0, microsecond=0)
        if start <= now < start + LATE and not any(p >= start for p in posted):
            return True
    return False


if __name__ == "__main__":
    log = json.loads((Path(__file__).parent / "posted.json").read_text("utf8"))
    print("yes" if due(dt.datetime.now(IST), [dt.datetime.fromisoformat(x["posted"]) for x in log]) else "no")
