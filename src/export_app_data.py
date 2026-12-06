"""Day 11: export the small table the Streamlit app needs.

Run:  python src\\export_app_data.py

Writes results/app_headlines.csv: every headline with severity > 0 (title, link,
date, label, severity, countries). Only short headlines and links are shared,
never article texts (GDELT allows redistribution with citation).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SCORED_FILE = ROOT / "data" / "processed" / "headlines_scored.csv"
OUT_FILE = ROOT / "results" / "app_headlines.csv"

df = pd.read_csv(SCORED_FILE)
out = df.loc[df["severity"] > 0, ["date", "title", "url", "domain", "label", "severity", "countries"]]
out = out.sort_values(["date", "severity"], ascending=[True, False])
out.to_csv(OUT_FILE, index=False, encoding="utf-8")
print(f"Saved {len(out)} headlines to {OUT_FILE.relative_to(ROOT)}")
