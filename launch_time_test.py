"""Amplitude: fetch event segmentation (e.g. app launches) split by platform ± Registered cohort.

**Segments returned**
- All Users
- iOS Users
- Android Users
- iOS Users‑Registered   (only if AMP_REG_COHORT_ID is set)
- Android Users‑Registered (only if AMP_REG_COHORT_ID is set)

**Env vars** (export before run)
```
AMPLITUDE_API_KEY     # required
AMPLITUDE_SECRET_KEY  # required
AMP_EVENT             # event name, default "launch_app"
AMP_REG_COHORT_ID     # *slug* from cohort URL, e.g. 5mjbq8w  (optional)
AMP_START / AMP_END   # yyyyMMdd (optional)
AMPLITUDE_BASE        # default https://amplitude.com (EU: https://analytics.eu.amplitude.com)
```
⚠️  Cohort **slug is mandatory** for Registered segments. “Registered Users” (display name) will **NOT** work; API needs the opaque ID from the URL.

Example:
```bash
# https://amplitude.com/analytics/12345/cohort/**5mjbq8w**
export AMP_REG_COHORT_ID=5mjbq8w
python amplitude_launch_by_segment.py
```
"""
import json
import os
import sys
from datetime import date
from typing import List, Tuple, Optional

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("AMPLITUDE_API_KEY", "").strip()
SECRET  = os.getenv("AMPLITUDE_SECRET_KEY", "").strip()
if not (API_KEY and SECRET):
    sys.exit("[ERR] Missing AMPLITUDE_API_KEY or AMPLITUDE_SECRET_KEY env vars.")

BASE        = os.getenv("AMPLITUDE_BASE", "https://amplitude.com").rstrip("/")
EVENT_TYPE  = os.getenv("AMP_EVENT", "launch_app")
COHORT_SLUG = os.getenv("AMP_REG_COHORT_ID")  # e.g. 5mjbq8w

# quick sanity‑check: slug looks like an 8‑char alphanum
if COHORT_SLUG and (len(COHORT_SLUG) < 6 or " " in COHORT_SLUG):
    sys.exit(f"[ERR] AMP_REG_COHORT_ID='{COHORT_SLUG}' doesn’t look like a cohort slug from URL.")

EVENT = {"event_type": EVENT_TYPE}


def build_seg(platform: Optional[str] = None, cohort_slug: Optional[str] = None) -> List[dict]:
    """Return one segment list for Amplitude `s=` parameter."""
    seg: List[dict] = []
    if platform:
        seg.append({"prop": "platform", "op": "is", "values": [platform]})
    if cohort_slug:
        seg.append({"prop": "userdata_cohort", "op": "is", "values": [cohort_slug]})
    if not seg:  # no filters ⇒ all platforms
        seg.append({"prop": "platform", "op": "is", "values": ["iOS", "Android"]})
    return seg


segments_named: List[Tuple[str, List[dict]]] = [
    ("All Users",   build_seg()),
    ("iOS Users",   build_seg("iOS")),
    ("Android Users", build_seg("Android")),
]

if COHORT_SLUG:
    segments_named += [
        ("iOS Users-Registered",      build_seg("iOS",      COHORT_SLUG)),
        ("Android Users-Registered",  build_seg("Android",  COHORT_SLUG)),
    ]


def fetch_event_segmentation(event: dict, start: str, end: str, segments: List[List[dict]], *, metric: str = "uniques", interval: int = 1) -> dict:
    url = f"{BASE}/api/2/events/segmentation"
    params: List[Tuple[str, str]] = [
        ("e", json.dumps(event)),
        ("start", start),
        ("end", end),
        ("i", str(interval)),
        ("m", metric),
    ]
    for seg in segments:
        params.append(("s", json.dumps(seg)))

    r = requests.get(url, params=params, auth=(API_KEY, SECRET), timeout=30)
    try:
        r.raise_for_status()
    except requests.HTTPError as e:
        sys.exit(f"[API ERR] {e}\nDetail: {r.text}")

    return r.json()["data"]


def print_table(dates: list, series: list, labels: list, names: List[Tuple[str, List[dict]]]):
    for (name, _), vals, lbl in zip(names, series, labels):
        print(f"\n{name} ({lbl})")
        for d, v in zip(dates, vals):
            print(f"{d}: {v}")


if __name__ == "__main__":
    start = os.getenv("AMP_START", date.today().replace(day=1).strftime("%Y%m%d"))
    end   = os.getenv("AMP_END",   date.today().strftime("%Y%m%d"))

    data = fetch_event_segmentation(EVENT, start, end, [seg for _, seg in segments_named])
    print_table(data["xValues"], data["series"], data.get("seriesLabels", []), segments_named)
