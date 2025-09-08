import os, json, requests, csv
from dotenv import load_dotenv

load_dotenv()
API_KEY = (os.getenv("AMPLITUDE_API_KEY") or "").strip()
SECRET_KEY = (os.getenv("AMPLITUDE_SECRET_KEY") or "").strip()
BASE = "https://amplitude.com/api/2/funnels"

def fetch_funnel(steps, start="20250701", end="20250731", mode="ordered",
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
    r.raise_for_status()
    return r.json()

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

    start_date, end_date = "20250701", "20250731"

    # 打开 CSV 文件写入
    with open("funnel_results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        # 表头
        writer.writerow(["funnel_name", "segment", "cumulativeRaw", "final_conversion(%)"])

        for funnel_name, steps in funnels.items():
            resp = fetch_funnel(steps=steps, start=start_date, end=end_date,
                                mode="ordered", cs_sec=2592000, limit=500,
                                segments=segments_named)

            series_list = resp.get("data", [])
            if not series_list:
                writer.writerow([funnel_name, "N/A", "[]", "N/A"])
                continue

            for idx, series in enumerate(series_list):
                seg_name = segments_named[idx][0] if idx < len(segments_named) else f"Segment {idx+1}"
                cum_raw = series.get("cumulativeRaw", [])
                cum = series.get("cumulative", [])
                final_rate = (cum[-1]*100) if cum else None
                writer.writerow([
                    funnel_name,
                    json.dumps(seg_name, ensure_ascii=False),
                    json.dumps(cum_raw),
                    f"{final_rate:.2f}" if final_rate is not None else "N/A"
                ])
