"""Task `districts`: house connections by district, with the implementing agencies of the state, one queue item per state.

Source: JJM report "Agency wise House Connection Details" (BasicInformation/rpt_Agencywisehouseconnectiondetails.aspx).
The report lists the implementing agencies of each state, but its agency filter has no effect: every agency gives the
state's all-agency figures (checked 2026-12-12 on Tamil Nadu). So the task shows the state once and stores one record per
district, with the agency names of the state. The levels below district give a server error on the public site.

One "Show" takes 1-3 minutes on the server. Run with 1 thread.

  python districts.py --local <ddState value>       # no hub, prints records
"""
import os
import sys
import time

import requests
from scrape_hub_client import HubClient, LocalHub, stop_flag, timed_get, timed_post

import jjm

PROJECT = os.environ.get("SCRAPE_POOL_PROJECT", "")
DEADLINE = time.time() + float(os.environ.get("SCRAPE_MAX_HOURS", "1")) * 3600 - 120
TIMEOUT = 420
STATE, AGENCY, SHOW = "ctl00$CPHPage$ddState", "ctl00$CPHPage$ddAgency", "ctl00$CPHPage$btnShow"


def ok(r):
    return r is not None and r.status_code == 200 and not jjm.is_error_page(r.url)


def text(r):
    if not r.encoding or r.encoding.lower() == "iso-8859-1":
        r.encoding = r.apparent_encoding or "utf-8"
    return r.text


def scrape_state(hub, s, item, stop):
    """Store one record per district of one state. Returns (records stored, 0)."""
    p = item["payload"]
    r = timed_get(hub, s, jjm.AGENCY, timeout=TIMEOUT)
    if not ok(r):
        raise RuntimeError("report did not load")
    r = timed_post(hub, s, jjm.AGENCY, data=jjm.postback(text(r), STATE, **{STATE: p["ddstate"]}), timeout=TIMEOUT)
    if not ok(r):
        raise RuntimeError("state did not load")
    spage = text(r)
    listed = jjm.options(spage, "ddAgency")
    agencies = [{"id": v, "name": n} for v, n in listed if v != "-1"]
    if not listed:
        raise RuntimeError("no agencies listed for the state")
    if stop.is_set() or time.time() > DEADLINE:
        raise RuntimeError("out of time")
    choice = "-1" if any(v == "-1" for v, _ in listed) else listed[0][0]
    r = timed_post(hub, s, jjm.AGENCY, data=jjm.postback(spage, "", **{STATE: p["ddstate"], AGENCY: choice, SHOW: "Show"}),
                   timeout=TIMEOUT)
    if not ok(r):
        raise RuntimeError("district table did not load")
    page = text(r)
    rows = jjm.parse_agency(page)
    if not rows:
        raise RuntimeError("no district rows")
    as_on = jjm.as_on(page)
    for district, stats in rows:
        hub.record(f"{p['ddstate']}-{jjm.slug(district)}",
                   {"state": p["state"], "district": district, "agencies": agencies, "start_of_fy": as_on, **stats})
    return len(rows), 0


def session():
    s = requests.Session()
    s.headers["User-Agent"] = jjm.UA
    return s


def main():
    stop = stop_flag()
    hub = HubClient(PROJECT, job_index=int(os.environ.get("SCRAPE_JOB_INDEX", "0")), total_jobs=int(os.environ.get("SCRAPE_TOTAL_JOBS", "1")))
    try:
        while time.time() < DEADLINE and not stop.is_set():
            if hub.settings.get("paused"):
                time.sleep(30)
                continue
            items = hub.claim(1, steal=True, retry_failed=True)
            if not items:
                break
            item = items[0]
            try:
                n, failed = scrape_state(hub, session(), item, stop)
            except Exception as e:
                hub.complete([item["key"]], "failed", error=f"{type(e).__name__}: {e}"[:200])
                continue
            if failed:
                hub.complete([item["key"]], "failed", error=f"{failed} parts did not load", fetched=n)
            else:
                hub.complete([item["key"]], "done", fetched=n)
        if stop.is_set():
            hub.close("failed", "stopped by signal")
        else:
            hub.close()
    except BaseException as e:
        hub.close("failed", f"{type(e).__name__}: {e}"[:200])
        raise


if __name__ == "__main__":
    if sys.argv[1:2] == ["--local"]:
        hub = LocalHub()
        n, _ = scrape_state(hub, session(), {"key": "local", "payload": {"ddstate": sys.argv[2] if len(sys.argv) > 2 else "1",
                                                                          "state": "local"}}, stop_flag(install=False))
        print(f"{n} records, counters {hub.counts}", file=sys.stderr)
    else:
        main()
