"""Conflict News Radar - Streamlit dashboard (day 11).

Run locally:  streamlit run app\\streamlit_app.py
Reads only the small result files in results/ (no models, no API keys).
"""
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

RESULTS = Path(__file__).resolve().parent.parent / "results"
LABEL_NAMES = {"armed_violence": "Armed violence", "threat_coercion": "Threat / coercion",
               "protest": "Protest", "diplomacy": "Diplomacy", "not_conflict": "Not conflict"}

st.set_page_config(page_title="Conflict News Radar", page_icon="📡", layout="wide")


@st.cache_data(ttl=3600)   # reload new data at most every hour
def load():
    country = pd.read_csv(RESULTS / "daily_country_index.csv", parse_dates=["date"])
    glob = pd.read_csv(RESULTS / "daily_global_index.csv", parse_dates=["date"])
    heads = pd.read_csv(RESULTS / "app_headlines.csv", parse_dates=["date"])
    gpr = pd.read_csv(RESULTS / "gpr_comparison.csv", parse_dates=["date"])
    metrics_a = json.loads((RESULTS / "metrics_a.json").read_text(encoding="utf-8"))
    metrics_b = json.loads((RESULTS / "metrics_b.json").read_text(encoding="utf-8"))
    gpr_sum = json.loads((RESULTS / "gpr_summary.json").read_text(encoding="utf-8"))
    return country, glob, heads, gpr, metrics_a, metrics_b, gpr_sum


country, glob, heads, gpr, metrics_a, metrics_b, gpr_sum = load()
start, end = glob["date"].min(), glob["date"].max()

# ---------- Header ----------
st.title("📡 Conflict News Radar")
st.markdown(
    "Reads public news headlines about conflict (GDELT), sorts them by event type with AI, "
    "finds the countries named, scores how severe each headline is, and builds a **daily risk "
    "index per country**."
)
st.caption(f"Period: {start:%d %b} – {end:%d %b %Y} · {glob['headlines'].sum():,} clean headlines · "
           "Index = severity points per 100 headlines that day · Labels by Gemini zero-shot")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Headlines analysed", f"{glob['headlines'].sum():,}")
c2.metric("Conflict headlines", f"{len(heads):,}")
c3.metric("Days", f"{len(glob)}")
c4.metric("Countries with points", f"{country['country'].nunique()}")

# ---------- Country ranking ----------
st.header("Which countries had the most severe conflict news?")
points = country["index"] * country["headlines"] / 100          # back to severity points per day
total = points.groupby(country["country"]).sum() / glob["headlines"].sum() * 100
rank = total.sort_values(ascending=False).head(15).round(2).reset_index(name="points")
st.altair_chart(
    alt.Chart(rank).mark_bar().encode(
        x=alt.X("points:Q", title="Severity points per 100 headlines (whole period)"),
        y=alt.Y("country:N", sort="-x", title=None),
        tooltip=["country", "points"],
    ).properties(height=420),
    width="stretch",
)
st.caption("A country counts when it is named in a headline, so attacker and target both get points.")

# ---------- One country ----------
st.header("Look at one country")
countries = rank["country"].tolist() + sorted(set(country["country"]) - set(rank["country"]))
choice = st.selectbox("Country", countries, index=0)
one = country[country["country"] == choice]
days = glob[["date"]].merge(one[["date", "index", "index_7d"]], on="date", how="left").fillna(0)
long = days.melt("date", ["index", "index_7d"], var_name="series", value_name="value")
long["series"] = long["series"].map({"index": "Daily index", "index_7d": "7-day average"})
st.altair_chart(
    alt.Chart(long).mark_line(point=True).encode(
        x=alt.X("date:T", title=None), y=alt.Y("value:Q", title="Index"),
        color=alt.Color("series:N", title=None), tooltip=["date:T", "series", "value"],
    ).properties(height=300),
    width="stretch",
)
mine = heads[heads["countries"].fillna("").str.split(";").apply(lambda c: choice in c)]
st.subheader(f"Most severe headlines naming {choice}")
show = mine.sort_values("severity", ascending=False).head(15).copy()
show["label"] = show["label"].map(LABEL_NAMES)
st.dataframe(
    show[["date", "severity", "label", "title", "url"]],
    column_config={
        "date": st.column_config.DateColumn("Date", format="DD MMM"),
        "severity": st.column_config.NumberColumn("Severity", help="0-10"),
        "label": "Type", "title": "Headline",
        "url": st.column_config.LinkColumn("Source", display_text="open"),
    },
    hide_index=True, width="stretch",
)

# ---------- Global index ----------
st.header("All countries together: the daily global index")
g = glob.assign(coverage=glob["low_coverage"].map({True: "fewer than 50 headlines", False: "normal"}))
st.altair_chart(
    alt.Chart(g).mark_line(point=True).encode(
        x=alt.X("date:T", title=None), y=alt.Y("global_index:Q", title="Severity points per 100 headlines"),
        tooltip=["date:T", "global_index", "headlines", "coverage"],
    ).properties(height=280),
    width="stretch",
)
st.caption("Some days have few or no headlines because the news API often refused requests (429).")

# ---------- How well do the classifiers work? ----------
st.header("How well does the AI sort the headlines?")
st.markdown("Tested on **200 headlines I labelled by hand** (5 labels).")
rows = [
    ("Always 'not conflict' (baseline)", metrics_a["scores"]["baseline_majority"]),
    ("Word counts (TF-IDF) + Logistic Regression", metrics_a["scores"]["baseline_tfidf_logreg"]),
    ("A: sentence embeddings + Logistic Regression", metrics_a["scores"]["embeddings_logreg"]),
    ("B: Gemini zero-shot (used in this app)", {"accuracy": metrics_b["accuracy"], "macro_f1": metrics_b["macro_f1"]}),
]
st.dataframe(
    pd.DataFrame([{"Model": n, "Accuracy": s["accuracy"], "Macro F1": s["macro_f1"]} for n, s in rows]),
    hide_index=True, width="stretch",
)
st.caption("Macro F1 treats all 5 labels equally, so a model cannot look good by always saying 'not conflict'. "
           "A is tested with 5-fold cross-validation; B needs no training.")

# ---------- GPR check ----------
st.header("Check: does it match the Geopolitical Risk (GPR) Index?")
st.caption("This check uses the first month of data (3-29 Nov 2026); it is not part of the daily update.")
pairs = gpr_sum["pairs"]
st.markdown(
    f"**No.** Over {gpr_sum['days_50plus_headlines']} days, our global index and the daily GPR index "
    f"have a correlation of **{pairs['our_global vs GPRD']['pearson_r']}** "
    f"(weekend effect removed: {pairs['our_global vs GPRD']['weekend_adjusted_r']}). "
    "GPR measures how much of all newspaper news is about geopolitical risk; this radar measures how "
    "severe the headlines are inside a conflict search. Newspapers also print less at weekends."
)
z = gpr[gpr["headlines"] >= 50][["date", "our_global", "GPRD"]].copy()
for col in ("our_global", "GPRD"):
    z[col] = ((z[col] - z[col].mean()) / z[col].std()).round(2)
zl = z.melt("date", var_name="series", value_name="z")
zl["series"] = zl["series"].map({"our_global": "Conflict News Radar", "GPRD": "GPR Index"})
st.altair_chart(
    alt.Chart(zl).mark_line(point=True).encode(
        x=alt.X("date:T", title=None), y=alt.Y("z:Q", title="Standardised (0 = average)"),
        color=alt.Color("series:N", title=None), tooltip=["date:T", "series", "z"],
    ).properties(height=280),
    width="stretch",
)

# ---------- Limits + footer ----------
with st.expander("Known limits"):
    st.markdown(
        "- The data updates daily since 8 Dec 2026; some days have gaps (the news API often answered '429 too many requests').\n"
        "- Only English headlines; the source country is the publisher's, not the event's.\n"
        "- The severity score is a simple hand-made rule; label errors pass into it.\n"
        "- Attacker and target countries both get points.\n"
        "- The index measures news coverage, not real event counts, and does not match the GPR Index."
    )
st.divider()
st.markdown(
    "Built by **Miril Kikani** · [GitHub](https://github.com/mirilkikani/conflict-news-radar) · "
    "Data: [The GDELT Project](https://www.gdeltproject.org/) (headlines and links only) and the "
    "[GPR Index](https://www.matteoiacoviello.com/gpr.htm) by Caldara and Iacoviello (CC BY)."
)
