"""Day 10: compare our daily global index with the Geopolitical Risk (GPR) Index.

Run:  python src\\compare_gpr.py

Needs the daily GPR Excel file from https://www.matteoiacoviello.com/gpr.htm
("Daily data for the Recent GPR index: Excel format") saved in data/raw/gpr/.
Licence: CC BY; cite Caldara and Iacoviello (2022) and the download date.

Three pairs are compared day by day:
  our global index      vs GPRD          (overall geopolitical risk)
  our attacks index     vs GPRD_ACT      (actual events: armed_violence only)
  our threats index     vs GPRD_THREAT   (threats: threat_coercion only)
with Pearson correlation (straight-line relation) and Spearman correlation (same ranking).

Output: results/gpr_comparison.csv (uploaded), results/gpr_summary.json (uploaded)
"""
import json
from pathlib import Path

import pandas as pd
from scipy.stats import pearsonr, spearmanr

ROOT = Path(__file__).resolve().parent.parent
GPR_DIR = ROOT / "data" / "raw" / "gpr"
SCORED_FILE = ROOT / "data" / "processed" / "headlines_scored.csv"
OUT_CSV = ROOT / "results" / "gpr_comparison.csv"
OUT_JSON = ROOT / "results" / "gpr_summary.json"


def load_gpr() -> pd.DataFrame:
    files = sorted(GPR_DIR.glob("*.xls*"))
    if not files:
        raise SystemExit(f"No GPR file found. Save the daily Excel file in {GPR_DIR.relative_to(ROOT)}")
    gpr = pd.read_excel(files[-1])
    cols = {c.lower(): c for c in gpr.columns}
    if "date" in cols:
        dates = pd.to_datetime(gpr[cols["date"]], errors="coerce")
    elif "day" in cols:
        dates = pd.to_datetime(gpr[cols["day"]].astype(str), format="%Y%m%d", errors="coerce")
    else:
        raise SystemExit(f"No date column in {files[-1].name}. Columns: {list(gpr.columns)}")
    out = pd.DataFrame({"date": dates.dt.strftime("%Y-%m-%d")})
    for name in ("GPRD", "GPRD_ACT", "GPRD_THREAT"):
        if name.lower() not in cols:
            raise SystemExit(f"Column {name} missing in {files[-1].name}. Columns: {list(gpr.columns)}")
        out[name] = pd.to_numeric(gpr[cols[name.lower()]], errors="coerce")
    print(f"GPR file: {files[-1].name}, {out['date'].min()} to {out['date'].max()}")
    return out.dropna()


def our_indexes() -> pd.DataFrame:
    df = pd.read_csv(SCORED_FILE)
    g = df.groupby("date")
    out = pd.DataFrame({
        "headlines": g.size(),
        "our_global": g["severity"].sum(),
        "our_attacks": df[df["label"] == "armed_violence"].groupby("date")["severity"].sum(),
        "our_threats": df[df["label"] == "threat_coercion"].groupby("date")["severity"].sum(),
    }).fillna(0)
    for col in ("our_global", "our_attacks", "our_threats"):
        out[col] = (out[col] / out["headlines"] * 100).round(1)
    return out.reset_index()


def correlate(x: pd.Series, y: pd.Series) -> dict:
    p_r, p_p = pearsonr(x, y)
    s_r, s_p = spearmanr(x, y)
    return {"pearson_r": round(float(p_r), 2), "pearson_p": round(float(p_p), 3),
            "spearman_rho": round(float(s_r), 2), "spearman_p": round(float(s_p), 3)}


def main() -> None:
    both = our_indexes().merge(load_gpr(), on="date", how="inner")
    full = both[both["headlines"] >= 50]
    both.to_csv(OUT_CSV, index=False)
    print(f"Days in both datasets: {len(both)} (with 50+ headlines: {len(full)})\n")

    pairs = [("our_global", "GPRD"), ("our_attacks", "GPRD_ACT"), ("our_threats", "GPRD_THREAT")]
    summary = {"days": len(both), "days_50plus_headlines": len(full), "pairs": {}}
    print(f"{'pair':<28}{'Pearson r':>10}{'p':>8}{'Spearman':>10}{'p':>8}")
    for ours, theirs in pairs:
        res = correlate(full[ours], full[theirs])
        summary["pairs"][f"{ours} vs {theirs}"] = res
        print(f"{ours + ' vs ' + theirs:<28}{res['pearson_r']:>10}{res['pearson_p']:>8}"
              f"{res['spearman_rho']:>10}{res['spearman_p']:>8}")
    print("\n(r near +1 = move together, near 0 = no relation; p below 0.05 = unlikely to be chance)")

    # Weekend check: GPR counts US/UK/Canadian newspapers, which publish less at weekends.
    full = full.assign(weekend=pd.to_datetime(full["date"]).dt.dayofweek >= 5)
    means = full.groupby("weekend")[["our_global", "our_attacks", "GPRD", "GPRD_ACT"]].mean().round(1)
    print("\nAverage on weekdays (False) and weekends (True):")
    print(means.to_string())
    summary["weekday_vs_weekend_means"] = {str(k): v for k, v in means.to_dict("index").items()}
    print(f"\n{'pair, weekend effect removed':<28}{'Pearson r':>10}{'p':>8}")
    for ours, theirs in pairs:
        x = full[ours] - full.groupby("weekend")[ours].transform("mean")
        y = full[theirs] - full.groupby("weekend")[theirs].transform("mean")
        r, p = pearsonr(x, y)
        summary["pairs"][f"{ours} vs {theirs}"]["weekend_adjusted_r"] = round(float(r), 2)
        summary["pairs"][f"{ours} vs {theirs}"]["weekend_adjusted_p"] = round(float(p), 3)
        print(f"{ours + ' vs ' + theirs:<28}{r:>10.2f}{p:>8.3f}")

    top_ours = full.nlargest(3, "our_global")["date"].tolist()
    top_gpr = full.nlargest(3, "GPRD")["date"].tolist()
    summary["top3_days_ours"], summary["top3_days_gpr"] = top_ours, top_gpr
    print(f"Top 3 days, our index: {top_ours}")
    print(f"Top 3 days, GPR index: {top_gpr}")
    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSaved {OUT_CSV.relative_to(ROOT)} and {OUT_JSON.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
