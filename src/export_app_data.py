"""Export the small tables the Streamlit app needs.

Run:  python src\\export_app_data.py

Writes
  results/app_headlines.csv    every headline with severity > 0 (title, link, date, label,
                               severity, countries). Only short headlines and links are shared,
                               never article texts (GDELT allows redistribution with citation).
  results/country_totals.csv   severity points per 100 headlines per country for the whole
                               period, with the ISO numeric code used to draw the world map.
"""
from pathlib import Path

import pandas as pd
import pycountry

from ner_countries import DISPLAY

ROOT = Path(__file__).resolve().parent.parent
SCORED_FILE = ROOT / "data" / "processed" / "headlines_scored.csv"
COUNTRY_FILE = ROOT / "results" / "daily_country_index.csv"
GLOBAL_FILE = ROOT / "results" / "daily_global_index.csv"
HEADLINES_OUT = ROOT / "results" / "app_headlines.csv"
TOTALS_OUT = ROOT / "results" / "country_totals.csv"


def iso_numeric() -> dict[str, int]:
    codes = {}
    for c in pycountry.countries:
        for name in (c.name, getattr(c, "common_name", None), DISPLAY.get(c.name)):
            if name:
                codes[name] = int(c.numeric)
    return codes


def main() -> None:
    df = pd.read_csv(SCORED_FILE)
    out = df.loc[df["severity"] > 0, ["date", "title", "url", "domain", "label", "severity", "countries"]]
    out = out.sort_values(["date", "severity"], ascending=[True, False])
    out.to_csv(HEADLINES_OUT, index=False, encoding="utf-8")

    country = pd.read_csv(COUNTRY_FILE)
    total_headlines = pd.read_csv(GLOBAL_FILE)["headlines"].sum()
    points = country["index"] * country["headlines"] / 100
    totals = (points.groupby(country["country"]).sum() / total_headlines * 100).round(2)
    named = out["countries"].fillna("").str.split(";").explode()
    totals = totals.reset_index(name="points").merge(
        named[named != ""].value_counts().rename_axis("country").reset_index(name="headlines"),
        on="country", how="left")
    totals["iso_num"] = totals["country"].map(iso_numeric()).astype("Int64")
    totals.sort_values("points", ascending=False).to_csv(TOTALS_OUT, index=False)
    print(f"Saved {len(out)} headlines and {len(totals)} countries "
          f"({totals['iso_num'].isna().sum()} without a map code)")


if __name__ == "__main__":
    main()
