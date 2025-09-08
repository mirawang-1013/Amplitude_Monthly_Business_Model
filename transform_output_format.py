import os
import re
import pandas as pd

IN_CSV = "amplitude_funnels_20250601_20250630.csv"
OUT_DIR = "funnel_steps_output"   # folder to hold per-funnel CSVs
os.makedirs(OUT_DIR, exist_ok=True)

df = pd.read_csv(IN_CSV)
df["funnel_name"] = df["funnel_name"].str.replace("‚Üí", "→", regex=False)
df = df.sort_values(["funnel_name", "segment_index", "step_index"])

def make_sheet(fdf: pd.DataFrame) -> pd.DataFrame:
    segments = list(fdf["segment_label"].drop_duplicates())
    steps = list(fdf.sort_values("step_index")["step_label"].drop_duplicates())

    rows = []
    for step in steps:
        sub = fdf[fdf["step_label"] == step]
        row_users = {"Step_label": step}
        for seg in segments:
            v = sub.loc[sub["segment_label"] == seg, "users_at_step"]
            row_users[seg] = (int(v.iloc[0]) if not v.empty and pd.notna(v.iloc[0]) else None)
        rows.append(row_users)

        row_step_pct = {"Step_label": "step_conversion_rate (%)"}
        for seg in segments:
            v = sub.loc[sub["segment_label"] == seg, "step_conversion_rate"]
            if not v.empty and pd.notna(v.iloc[0]):
                row_step_pct[seg] = f"{round(float(v.iloc[0]) * 100, 2)}%"
            else:
                row_step_pct[seg] = None
        rows.append(row_step_pct)

    return pd.DataFrame(rows, columns=["Step_label"] + segments)

def safe_filename(name: str) -> str:
    # keep it short & filesystem-safe
    name = name.replace("→", "_").strip()
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    return name[:80]  # truncate just in case

# --- Write one CSV per funnel ---
all_sheets = []
for funnel, fdf in df.groupby("funnel_name", sort=False):
    sheet = make_sheet(fdf)
    fname = os.path.join(OUT_DIR, f"{safe_filename(funnel)}.csv")
    sheet.to_csv(fname, index=False)
    # keep a copy for optional combined file
    tmp = sheet.copy()
    tmp.insert(0, "funnel_name", funnel)
    all_sheets.append(tmp)

print(f"Saved per-funnel CSVs under: {OUT_DIR}")

# --- Optional: also write one combined CSV with a 'funnel_name' column ---
m = re.search(r"(\d{8})_(\d{8})", IN_CSV)
start_str, end_str = m.groups() if m else ("", "")

combined = pd.concat(all_sheets, ignore_index=True)
COMBINED_CSV = f"funnel_steps_{start_str}_{end_str}.csv" if start_str else "funnel_steps_combined.csv"
combined.to_csv(COMBINED_CSV, index=False)
print("Saved combined CSV:", COMBINED_CSV)




