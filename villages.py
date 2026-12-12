"""Task `villages`: every village with its households and household tap connections, one queue item per state.

Source: JJM report "State wise PWS and FHTC Coverage" (Physical/Rpt_JJM_VillageWisePWSReport.aspx), drilled down
state -> district -> list of all villages. One record per village, keyed by the village id the report gives.

  python villages.py --local <state_querystring_id> [max_districts]    # no hub, prints records
"""
import gzip
import json
import os
import sys
import time

import requests
from scrape_hub_client import HubClient, LocalHub, stop_flag, timed_get, timed_post

import jjm

PROJECT = os.environ.get("SCRAPE_POOL_PROJECT", "")
DEADLINE = time.time() + float(os.environ.get("SCRAPE_MAX_HOURS", "1")) * 3600 - 120
TIMEOUT = 180


def text(r):
    if not r.encoding or r.encoding.lower() == "iso-8859-1":
        r.encoding = r.apparent_encoding or "utf-8"
    return r.text


def scrape_state(hub, s, item, stop, max_districts=None):
    """Store every village of one state. Returns (villages stored, districts failed)."""
    p = item["payload"]
    url = f"{jjm.VILLAGE_D}?st={p['st']}&type={jjm.CATEGORY_ALL}"
    r = timed_get(hub, s, url, timeout=TIMEOUT)
    if r is None or r.status_code != 200 or jjm.is_error_page(r.url):
        raise RuntimeError(f"district page did not load ({getattr(r, 'status_code', 'no answer')})")
    dpage, durl = text(r), r.url
    districts = jjm.parse_districts(dpage)
    if not districts:
        raise RuntimeError("no districts on the district page")
    stored, failed = 0, 0
    for n, (district, target, stats) in enumerate(districts[:max_districts]):
        if stop.is_set() or time.time() > DEADLINE:
            raise RuntimeError("out of time")
        if not target:              # no link: the district has no villages on the dashboard
            continue
        r = timed_post(hub, s, durl, data=jjm.postback(dpage, target), timeout=TIMEOUT)
        if r is None or r.status_code != 200 or jjm.is_error_page(r.url):
            hub.failure("district", f"{p['state']}/{district}", "village list did not load")
            failed += 1
            continue
        lpage, lurl = text(r), r.url
        if jjm.page_count(lpage) > 1:           # 50 villages a page: ask for "All Page"
            r = timed_post(hub, s, lurl, data=jjm.postback(lpage, "ctl00$CPHPage$ddPagrno", **{"ctl00$CPHPage$ddPagrno": "0"}),
                           timeout=TIMEOUT)
            if r is None or r.status_code != 200 or jjm.is_error_page(r.url):
                hub.failure("district", f"{p['state']}/{district}", "all-pages list did not load")
                failed += 1
                continue
            lpage = text(r)
        rows = jjm.parse_villages(lpage)
        expected = stats.get("villages")
        if isinstance(expected, int) and len(rows) < expected:
            hub.failure("district", f"{p['state']}/{district}", f"{len(rows)} of {expected} villages in the list")
            hub.metric("villages_short", expected - len(rows))
        hub.upload_many([(f"pages/{p['code']}/{jjm.slug(district)}.html.gz", gzip.compress(lpage.encode()), "application/gzip")])
        for vid, d in rows:
            # the list spells some districts in capitals ("AGRA" next to "Agra"): keep the district page's name, and the list's too
            hub.record(vid, {**d, "district": district, "district_in_list": d.get("district"), "state": p["state"],
                             "state_code": p["code"], "district_stats": stats, "source": lurl})
        stored += len(rows)
        time.sleep(max(0.5, hub.settings.get("delay_ms", 0) / 1000))
    return stored, failed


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
                hub.complete([item["key"]], "failed", error=f"{failed} districts did not load", fetched=n)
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
        st = sys.argv[2] if len(sys.argv) > 2 else "3SF6adRVTpM%3d"
        hub = LocalHub()
        n, failed = scrape_state(hub, session(), {"key": "local", "payload": {"st": st, "state": "local", "code": "00"}},
                                 stop_flag(install=False), int(sys.argv[3]) if len(sys.argv) > 3 else None)
        print(f"{n} villages, {failed} districts failed, counters {hub.counts}", file=sys.stderr)
    else:
        main()
