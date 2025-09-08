import os, json, requests, csv
from dotenv import load_dotenv

load_dotenv()
API_KEY = (os.getenv("AMPLITUDE_API_KEY") or "").strip()
SECRET_KEY = (os.getenv("AMPLITUDE_SECRET_KEY") or "").strip()
BASE = "https://amplitude.com/api/2/funnels"

def fetch_funnel(steps, start="20250101", end="20250131", mode="ordered",
                 cs_sec=2592000, limit=500, segments=None):
    if not (API_KEY and SECRET_KEY):
        raise RuntimeError("Set AMPLITUDE_API_KEY / AMPLITUDE_SECRET_KEY")
    if not steps:
        raise ValueError("steps is required and must be a non-empty list")

    def norm(step):
        return {"event_type": step} if isinstance(step, str) else step

    params = []
    for s in steps:
        params.append(("e", json.dumps(norm(s))))
    params += [("start", start), ("end", end), ("mode", mode),
               ("cs", str(cs_sec)), ("limit", str(limit))]
    if segments:
        for seg in segments:
            params.append(("s", json.dumps(seg)))

    r = requests.get(BASE, params=params, auth=(API_KEY, SECRET_KEY), timeout=60)
    # print("Request URL:", r.url)  # uncomment if you want to debug
    r.raise_for_status()
    return r.json()

def norm_step_label(step):
    """Readable step label."""
    if isinstance(step, str):
        return step
    evt = step.get("event_type", "unknown_event")
    flt = step.get("filters", [])
    bits = []
    for f in flt:
        # event-level subprops commonly returned by Amplitude
        k = f.get("subprop_key") or f.get("prop") or "prop"
        op = f.get("subprop_op") or f.get("op") or "op"
        v  = f.get("subprop_value") or f.get("values") or []
        bits.append(f"{k} {op} {v}")
    return evt if not bits else f"{evt} ({' & '.join(bits)})"

def segment_label(seg_conditions):
    """Readable label for one segment (list of AND conditions)."""
    if not seg_conditions:
        return "ALL"
    parts = []
    for cond in seg_conditions:
        k = cond.get("subprop_key") or cond.get("prop") or "prop"
        op = cond.get("subprop_op") or cond.get("op") or "is"
        v  = cond.get("subprop_value") or cond.get("values") or []
        parts.append(f"{k} {op} {v}")
    return " AND ".join(parts)

def _pad(arr, n, fill=None):
    a = list(arr or [])
    if len(a) < n:
        a.extend([fill] * (n - len(a)))
    return a[:n]

def ensure_csv_with_header(path):
    need_header = not os.path.exists(path) or os.path.getsize(path) == 0
    if need_header:
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow([
                "start_date","end_date","funnel_name","segment_index","segment_label",
                "step_index","step_label","users_at_step","step_conversion_rate",
                "final_conversion_rate"
            ])

def append_rows(path, rows):
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerows(rows)

if __name__ == "__main__":
    segments_named = [
        [{"prop":"platform","op":"is","values":["iOS","Android"]}],
        [{"prop":"platform","op":"is","values":["iOS"]}],
        [{"prop":"platform","op":"is","values":["Android"]}],
        [{"prop":"platform","op":"is","values":["Android"]},
         {"prop":"userdata_cohort","op":"is","values":["4tdkjll7"]}],
        [{"prop":"platform","op":"is","values":["iOS"]},
         {"prop":"userdata_cohort","op":"is","values":["4tdkjll7"]}],
        [{"prop":"userdata_cohort","op":"is","values":["4tdkjll7"]}],
    ]

    funnels = {
        "AU→CLP→CDP→PDP": [
            "launch_app",
            "view_content_listing_page",
            "view_content_detail_page",
            "ce:view_pdp_page",
        ],
        "AU→Shopping Tab": [
            "launch_app",
            "click_shop_tab",
        ],
        "AU→Search": [
            "launch_app",
            {
                "event_type": "screen_view",
                "filters": [{
                    "subprop_type": "event",
                    "subprop_key": "content_group1",
                    "subprop_op": "is",
                    "subprop_value": ["search"]
                }],
            }
        ],
        "AU→Collection Users": [
            "launch_app",
            {
                "event_type": "screen_view",
                "filters": [{
                    "subprop_type": "event",
                    "subprop_key": "content_group1",
                    "subprop_op": "is",
                    "subprop_value": ["collection"]
                }],
            }
        ],
        "AU→Product Users": [
            "launch_app",
            {
                "event_type": "screen_view",
                "filters": [{
                    "subprop_type": "event",
                    "subprop_key": "content_group1",
                    "subprop_op": "is",
                    "subprop_value": ["product"]
                }],
            }
        ],
        "AU→ATC Users": [
            "launch_app",
            "add_to_cart",
        ],
    }

    start_date, end_date = "20250601", "20250630"
    out_csv = f"amplitude_funnels_{start_date}_{end_date}.csv"
    ensure_csv_with_header(out_csv)

    # Precompute step labels per funnel to keep things tidy
    for funnel_name, steps in funnels.items():
        step_labels = [norm_step_label(s) for s in steps]

        resp = fetch_funnel(
            steps=steps,
            start=start_date,
            end=end_date,
            mode="ordered",
            cs_sec=2592000,
            limit=500,
            segments=segments_named
        )
        series_list = resp.get("data", [])  # one series per segment (same order)
        if not series_list:
            append_rows(out_csv, [[start_date, end_date, funnel_name, None, "NO_DATA",
                                   None, None, None, None, None]])
            continue

        all_rows = []
        for seg_idx, series in enumerate(series_list):
            seg_name = segment_label(segments_named[seg_idx]) if seg_idx < len(segments_named) else f"Segment {seg_idx+1}"

            # Read arrays (some orgs see only first/last elements)
            cum_raw = series.get("cumulativeRaw", [])
            cum_pct = series.get("cumulative", [])  # 0~1 per step

            steps_count = len(step_labels)

            # Pad so we ALWAYS output all declared steps
            cum_raw = _pad(cum_raw, steps_count, 0)
            cum_pct = _pad(cum_pct, steps_count, None)

            # Final conversion = last step's cumulative %
            final_conv = (cum_pct[-1] * 100.0) if cum_pct[-1] is not None else None

            for i in range(steps_count):
                all_rows.append([
                    start_date,
                    end_date,
                    funnel_name,
                    seg_idx,
                    seg_name,
                    i + 1,
                    step_labels[i],     # AU / CLP / CDP / PDP
                    cum_raw[i],         # users at step
                    cum_pct[i],         # step conversion rate (0~1)
                    final_conv          # final % for the funnel/segment
                ])

        append_rows(out_csv, all_rows)

    # Optional: print where it’s saved
    print(f"Saved funnel results to {out_csv}")
