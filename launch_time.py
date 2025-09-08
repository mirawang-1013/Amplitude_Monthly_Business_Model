import os, json, requests
from dotenv import load_dotenv
load_dotenv()

API_KEY = (os.getenv("AMPLITUDE_API_KEY") or "").strip()
SECRET  = (os.getenv("AMPLITUDE_SECRET_KEY") or "").strip()
BASE    = os.getenv("AMPLITUDE_BASE", "https://amplitude.com")  # EU项目用 https://analytics.eu.amplitude.com
EVENT1 = {"event_type": os.getenv("AMP_EVENT", "launch_app")}
EVENT2 = {"event_type": os.getenv("AMP_EVENT", "view_content_detail_page")}   # 事件名，需精确匹配

# COHORT_PROP = os.getenv("AMP_COHORT_PROP", "Cohort")       # 你们“Cohort”用户属性的**准确键名**（区分大小写）
# COHORT_VAL  = os.getenv("AMP_COHORT_VAL", "Registered")       # 该属性的值

def fetch_event_segmentation(event, start, end, segments, metric="uniques", interval=1):
    url = f"{BASE}/api/2/events/segmentation"
    params = [("e", json.dumps(event)), ("start", start), ("end", end),
              ("i", str(interval)), ("m", metric)]
    for seg in segments:
        params.append(("s", json.dumps(seg)))  # 多段 => 多个 s=
    r = requests.get(url, params=params, auth=(API_KEY, SECRET))
    if r.status_code >= 400:
        # 打印服务端的详细报错（常见是 segment 定义有问题）
        raise SystemExit(f"{r.status_code} {r.reason}: {r.text}")
    return r.json()["data"]  # {series, seriesLabels, xValues}

segments_named = [
    ("AU",     [ {"prop":"platform","op":"is","values":["iOS","Android"]} ]),
    ("iOS AU", [ {"prop":"platform","op":"is","values":["iOS"]} ]),
    ("aOS AU", [ {"prop":"platform","op":"is","values":["Android"]} ]),
    ("RU",     [ {"prop":"platform","op":"is","values":["iOS","Android"]},
                 {"prop": "userdata_cohort", "op":"is","values":["4tdkjll7"]} ]),
    ("iOS RU", [ {"prop":"platform","op":"is","values":["iOS"]},
                {"prop": "userdata_cohort", "op":"is","values":["4tdkjll7"]} ]),
]
start, end = "20250801", "20250805"
data1 = fetch_event_segmentation(EVENT1, start, end, [seg for _, seg in segments_named])
data2 = fetch_event_segmentation(EVENT2, start, end, [seg for _, seg in segments_named])

dates  = data1["xValues"]
series = data1["series"]
labels = data1.get("seriesLabels", [])

dates2  = data2["xValues"]
series2 = data2["series"]
labels2 = data2.get("seriesLabels", [])

for (name, _), vals, lbl in zip(segments_named, series, labels):
    print(f"\n{name} ({lbl})")
    for d, v in zip(dates, vals):
        print(d, v)
    
print(EVENT2["event_type"],"--------------------------------")
for (name, _), vals, lbl in zip(segments_named, series2, labels2):
    print(f"\n{name} ({lbl})")
    for d, v in zip(dates2, vals):
        print(d, v)

# how to solve the retentino rate and 