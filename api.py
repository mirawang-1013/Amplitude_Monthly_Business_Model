import os,requests, json,base64
from requests.auth import HTTPBasicAuth
from dotenv import load_dotenv
load_dotenv()

API_KEY   = os.getenv("AMPLITUDE_API_KEY") 
SECRET    = os.getenv("AMPLITUDE_SECRET_KEY") 
CHART_ID  = "sgf0k2ef"
BASE      = os.getenv("AMPLITUDE_BASE", "https://amplitude.com")  # EU? use https://analytics.eu.amplitude.com

print('API_KEY', API_KEY)
print('SECRET', SECRET)
# Build the same Authorization header curl uses
token = base64.b64encode(f"{API_KEY}:{SECRET}".encode()).decode()
headers = {
    "Authorization": f"Basic {token}",
    "Accept": "text/csv",
    "User-Agent": "curl/8.0 (+compatible)"  # avoid WAF blocks on default python-requests UA
}
url = f"{BASE}/api/3/chart/{CHART_ID}/csv"
r = requests.get(url, headers=headers, timeout=60)
print(r.status_code, url)
if r.status_code != 200:
    print(r.text[:500])
r.raise_for_status()

text = r.text
if text.strip().startswith('{"data"'):
    text = json.loads(text)["data"]

# keep lines from the real header ("Segment,...") onward
lines = [ln for ln in text.splitlines() if ln.strip()]
start = next(i for i, ln in enumerate(lines) if "Segment" in ln)
clean_csv = "\n".join(lines[start:])

with open("chart_398t7qn6.csv", "w", encoding="utf-8") as f:
    f.write(clean_csv)
print("Saved chart_{CHART_ID}.csv")