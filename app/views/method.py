"""How it works: pipeline, accuracy, GPR check, limits."""
from common import (INK, LABELS, LAND, PAPER, RAMP, SEA, TYPE_COLORS, WORLD, day, load, ramp_color,  # noqa: F401
                    sev_color, style)
import html

import altair as alt
import pandas as pd
import streamlit as st

country, glob, heads, totals, gpr, metrics_a, metrics_b, gpr_sum = load()
start, end = glob["date"].min(), glob["date"].max()
vmax = float(totals["points"].max())

st.markdown("<h1 class='mast' style='font-size:2.6rem'>How it works</h1>", unsafe_allow_html=True)

# ---------------------------------------------------------------- models
st.markdown("<h2 class='part'>How well does the AI sort headlines?</h2>"
            "<p class='note'>Tested on 200 headlines I labelled by hand. The score is macro F1: 1.0 is perfect, "
            "and every event type counts equally.</p>", unsafe_allow_html=True)
models = [("Always guess “not conflict”", metrics_a["scores"]["baseline_majority"]["macro_f1"]),
          ("Word counts and logistic regression", metrics_a["scores"]["baseline_tfidf_logreg"]["macro_f1"]),
          ("Sentence embeddings and logistic regression", metrics_a["scores"]["embeddings_logreg"]["macro_f1"]),
          ("Gemini, no training (used here)", metrics_b["macro_f1"])]
best = max(f for _, f in models)
st.markdown("<div class='models'>" + "".join(
    f"<div class='r{' best' if f == best else ''}'><span class='n'>{n}</span>"
    f"<div class='track'><div class='fill' style='width:{f * 100:.0f}%;background:{INK if f == best else '#8A9AA5'}'></div></div>"
    f"<span class='f'>{f:.2f}</span></div>" for n, f in models) + "</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------- pipeline (a real sequence)
st.markdown("<h2 class='part'>How a headline becomes a number</h2><div class='flow'>"
            "<div><b>1 Collect</b><span>News headlines from GDELT, every day, in 12-hour windows.</span></div>"
            "<div><b>2 Clean</b><span>Duplicates and website names removed; every step counted.</span></div>"
            "<div><b>3 Sort</b><span>Gemini picks one of five event types; my own model fills gaps.</span></div>"
            "<div><b>4 Place</b><span>spaCy and a country list find the countries named.</span></div>"
            "<div><b>5 Score</b><span>Severity 0 to 10, added up per country and day.</span></div></div>",
            unsafe_allow_html=True)

# ---------------------------------------------------------------- GPR
pairs = gpr_sum["pairs"]["our_global vs GPRD"]
st.markdown("<h2 class='part'>Does it agree with the official risk index?</h2>"
            f"<p class='verdict'>No. Over {gpr_sum['days_50plus_headlines']} days in November, this index and the "
            f"Geopolitical Risk Index by Caldara and Iacoviello had a correlation of {pairs['pearson_r']} "
            f"({pairs['weekend_adjusted_r']} after removing a weekend effect). GPR measures how much of all newspaper "
            "news is about risk; this radar measures how severe the headlines inside a conflict search are.</p>",
            unsafe_allow_html=True)
z = gpr[gpr["headlines"] >= 50][["date", "our_global", "GPRD"]].copy()
for col in ("our_global", "GPRD"):
    z[col] = ((z[col] - z[col].mean()) / z[col].std()).round(2)
zl = z.melt("date", var_name="series", value_name="z")
zl["series"] = zl["series"].map({"our_global": "This radar", "GPRD": "GPR Index"})
st.altair_chart(style(alt.Chart(zl).mark_line(strokeWidth=1.8, interpolate="monotone").encode(
    x=alt.X("date:T", title=None, axis=alt.Axis(format="%-d %b")),
    y=alt.Y("z:Q", title="Above or below its own average"),
    color=alt.Color("series:N", scale=alt.Scale(range=[INK, "#B5542D"]), title=None),
    strokeDash=alt.StrokeDash("series:N", scale=alt.Scale(range=[[1, 0], [5, 3]]), legend=None),
    tooltip=[alt.Tooltip("date:T", format="%-d %b"), "series:N", alt.Tooltip("z:Q", format=".2f")],
).properties(height=230)), width="stretch")

# ---------------------------------------------------------------- limits + footer
with st.expander("What this cannot tell you"):
    st.markdown(
        "- It counts news coverage, not real events, and only English headlines.\n"
        "- Some days have few headlines because the news API often refused requests.\n"
        "- Attacker and target countries both get points.\n"
        "- The severity score is a simple rule; when the AI mislabels a headline, the score follows it.")

