"""Day 9: severity score per headline and a daily risk index per country.

Run:  python src\\risk_index.py

Labels: Gemini's label for every headline that has one (data/processed/labels_b_all.csv),
classifier A's label for the rest (new headlines Gemini could not label yet).

Severity (0-10) of one headline = base points for its label
  not_conflict 0, diplomacy 1, protest 2, threat_coercion 3, armed_violence 5
plus extra points for words about harm:
  killed / dead / died +2, wounded / injured +1, 10+ dead +1, 100+ dead +1 more,
  missile / airstrike / drone / bomb / shelling +1 (only for armed_violence).

Daily country index = severity points of that country's headlines per 100 headlines
seen that day. Dividing by all headlines of the day makes days with more or fewer
downloaded headlines comparable. If a headline names several countries, its points
are shared equally between them. Days with fewer than 50 headlines are flagged.

Outputs:
  data/processed/headlines_scored.csv  every headline with label, severity, countries (not uploaded)
  results/daily_country_index.csv      date, country, index, 7-day average (uploaded)
  results/daily_global_index.csv       date, headlines, global index (uploaded)
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
NER_FILE = ROOT / "data" / "processed" / "headlines_ner.csv"
LABELS_B_FILE = ROOT / "data" / "processed" / "labels_b_all.csv"
SCORED_FILE = ROOT / "data" / "processed" / "headlines_scored.csv"
COUNTRY_FILE = ROOT / "results" / "daily_country_index.csv"
GLOBAL_FILE = ROOT / "results" / "daily_global_index.csv"

BASE = {"not_conflict": 0, "diplomacy": 1, "protest": 2, "threat_coercion": 3, "armed_violence": 5}
MIN_HEADLINES_PER_DAY = 50

KILLED = re.compile(r"\b(kill(s|ed|ing)?|dead|deaths?|died|dies|massacre)\b", re.I)
INJURED = re.compile(r"\b(wound(s|ed)?|injur(e|es|ed|ies|ing))\b", re.I)
WEAPONS = re.compile(r"\b(missiles?|air ?strikes?|drones?|bomb(s|ing|ings|ed)?|shelling|rockets?)\b", re.I)
NUMBER_DEAD = re.compile(r"\b(\d[\d,]*)\s+(?:\w+\s+){0,2}(?:killed|dead|deaths|died)\b", re.I)


def severity(title: str, label: str) -> int:
    score = BASE.get(label, 0)
    if score == 0:
        return 0
    if KILLED.search(title):
        score += 2
        numbers = [int(n.replace(",", "")) for n in NUMBER_DEAD.findall(title)]
        if numbers and max(numbers) >= 10:
            score += 1
        if numbers and max(numbers) >= 100:
            score += 1
    if INJURED.search(title):
        score += 1
    if label == "armed_violence" and WEAPONS.search(title):
        score += 1
    return min(score, 10)


def choose_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Use Gemini's label where it exists, otherwise classifier A's label (per headline)."""
    df = df.copy()
    df["label"] = df["label_a"]
    df["label_source"] = "classifier_a"
    if LABELS_B_FILE.exists():
        b = pd.read_csv(LABELS_B_FILE)
        b = b[b["label_b"] != "invalid"].drop_duplicates("url")
        df = df.merge(b[["url", "label_b"]], on="url", how="left")
        has_b = df["label_b"].notna()
        df.loc[has_b, "label"] = df.loc[has_b, "label_b"]
        df.loc[has_b, "label_source"] = "gemini"
    counts = df["label_source"].value_counts()
    print(f"Labels used: Gemini for {counts.get('gemini', 0)} headlines, "
          f"classifier A for {counts.get('classifier_a', 0)} (Gemini missing or busy)")
    return df


def main() -> None:
    df = choose_labels(pd.read_csv(NER_FILE))

    df["severity"] = [severity(t, l) for t, l in zip(df["title"], df["label"])]
    df["countries"] = df["countries"].fillna("")
    df.to_csv(SCORED_FILE, index=False, encoding="utf-8")

    per_day = df.groupby("date").agg(headlines=("id", "size"), severity=("severity", "sum"))
    per_day["global_index"] = (per_day["severity"] / per_day["headlines"] * 100).round(1)
    per_day["low_coverage"] = per_day["headlines"] < MIN_HEADLINES_PER_DAY
    per_day.reset_index().to_csv(GLOBAL_FILE, index=False)

    rows = df[(df["severity"] > 0) & (df["countries"] != "")].copy()
    rows["country"] = rows["countries"].str.split(";")
    rows["share"] = rows["severity"] / rows["country"].str.len()
    rows = rows.explode("country")
    country = rows.groupby(["date", "country"])["share"].sum().reset_index()
    country = country.merge(per_day[["headlines", "low_coverage"]], left_on="date", right_index=True)
    country["index"] = (country["share"] / country["headlines"] * 100).round(2)
    country = country.sort_values(["country", "date"])
    country["index_7d"] = (country.groupby("country")["index"]
                           .transform(lambda s: s.rolling(7, min_periods=1).mean()).round(2))
    country[["date", "country", "index", "index_7d", "headlines", "low_coverage"]].to_csv(COUNTRY_FILE, index=False)

    print(f"\nHeadlines: {len(df)} on {len(per_day)} days; with severity > 0: {(df['severity'] > 0).sum()}")
    print("Severity points per label:", df.groupby("label")["severity"].mean().round(2).to_dict())
    print(f"\nGlobal index per day (severity points per 100 headlines): "
          f"min {per_day['global_index'].min()}, median {per_day['global_index'].median()}, "
          f"max {per_day['global_index'].max()} on {per_day['global_index'].idxmax()}")
    low = per_day[per_day["low_coverage"]].index.tolist()
    print(f"Days with fewer than {MIN_HEADLINES_PER_DAY} headlines (flagged): {low if low else 'none'}")

    total = country.groupby("country")["share"].sum().sort_values(ascending=False)
    days = per_day["headlines"].sum()
    print("\nTop 10 countries over the whole period (severity points per 100 headlines):")
    print((total.head(10) / days * 100).round(2).to_string())
    top = country.sort_values("index", ascending=False).head(5)
    print("\nHighest single days:")
    print(top[["date", "country", "index"]].to_string(index=False))
    print("\nHighest-severity headlines:")
    for _, r in df.sort_values("severity", ascending=False).head(5).iterrows():
        print(f"  {r['severity']:>2}  {r['date']}  {r['title'][:95]}")
    print(f"\nSaved {COUNTRY_FILE.relative_to(ROOT)} and {GLOBAL_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
