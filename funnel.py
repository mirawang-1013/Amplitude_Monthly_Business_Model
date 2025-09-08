#The code is for active users>>CLP>>CDP>>PDP

import os
import json
import requests
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = (os.getenv("AMPLITUDE_API_KEY") or "").strip()
SECRET_KEY  = (os.getenv("AMPLITUDE_SECRET_KEY") or "").strip()

def fetch_funnel(
    start="20250701",
    end="20250731",
    mode="ordered",
    cs_sec=2592000,
    limit=500,
    segments=None  # 用 None 默认值，避免 Python 3.9 不识别 `|`
):
    if not (API_KEY and SECRET_KEY):
        raise RuntimeError("请先设置 AMPLITUDE_API_KEY 和 AMPLITUDE_SECRET_KEY 环境变量")

    # 构建 query params，确保 e 参数是 JSON 串并被正确编码（双引号）
    params = [
        ("e", json.dumps({"event_type": "launch_app"})),
        ("e", json.dumps({"event_type": "view_content_listing_page"})),
        ("e", json.dumps({"event_type": "view_content_detail_page"})),
        ("e", json.dumps({"event_type": "ce:view_pdp_page"})),
        ("start", start),
        ("end", end),
        ("mode", mode),
        ("cs", str(cs_sec)),
        ("limit", str(limit)),
    ]

        # 多个 segment => 多个 s=...
        # segments 传 None 或 带条件的列表
    if segments:
        for seg in segments:
            params.append(("s", json.dumps(seg)))


    url = "https://amplitude.com/api/2/funnels"
    resp = requests.get(url, params=params, auth=(API_KEY, SECRET_KEY), timeout=60)
    print("Request URL:", resp.url)  # 调试用：确认完整 URL 是否正确
    resp.raise_for_status()
    return resp.json()

if __name__ == "__main__":
    segments_named = [
    # 全平台：iOS + Android
    [ {"prop":"platform","op":"is","values":["iOS","Android"]} ],
    # 仅 iOS
    [ {"prop":"platform","op":"is","values":["iOS"]} ],
    # 仅 Android
    [ {"prop":"platform","op":"is","values":["Android"]} ],
    # RU 平台 + cohort
    [
      {"prop":"platform","op":"is","values":["Android"]},
      {"prop":"userdata_cohort","op":"is","values":["4tdkjll7"]}
    ],
    # iOS + cohort
    [
      {"prop":"platform","op":"is","values":["iOS"]},
      {"prop":"userdata_cohort","op":"is","values":["4tdkjll7"]}
    ],
]
    start_date = "20250701"
    end_date = "20250731"
    resp = fetch_funnel(start_date, end_date, mode="ordered", cs_sec=2592000, segments=segments_named)
    data = resp.get("data", [])

      # data 的每个元素对应一个 segment（按你传入 s 的顺序）
    for idx, series in enumerate(data):
        cum_raw = series.get("cumulativeRaw", [])
        cum = series.get("cumulative", [])
        step2_rate = cum[1] * 100 if len(cum) > 1 and cum[1] is not None else None
        print(f"[Segment {idx+1}] cumulativeRaw: {cum_raw}")
        print(f"[Segment {idx+1}] Step 2 conversion rate: {step2_rate:.2f}%" if step2_rate is not None else "[Segment {idx+1}] Step 2 conversion rate: N/A")

    # if not data:
    #     print("No data found")
    # else:
    #     series = data[0]  # 默认第一个 Series
    #     cum_raw = series.get("cumulativeRaw", [])
    #     cum = series.get("cumulative", [])
    #     step2_rate = cum[1] if len(cum) > 1 else None
    #     print("time_range", start_date, "to", end_date)
    #     print("cumulativeRaw:", cum_raw)
    #     print("Step 2 conversion rate:", f"{step2_rate * 100:.2f}%" if step2_rate is not None else "N/A")
    