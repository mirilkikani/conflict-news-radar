"""Country passport: one country in detail."""
from common import (INK, LABELS, LAND, PAPER, RAMP, SEA, TYPE_COLORS, WORLD, day, load, ramp_color,  # noqa: F401
                    sev_color, style)
import html

import altair as alt
import pandas as pd
import streamlit as st

country, glob, heads, totals, gpr, metrics_a, metrics_b, gpr_sum = load()
start, end = glob["date"].min(), glob["date"].max()
vmax = float(totals["points"].max())

# ---------------------------------------------------------------- country passport
st.markdown("<h1 class='mast' style='font-size:2.6rem'>Country passport</h1><p class='note'>Pick a country to see what kind of news it had, "
            "its worst days and which countries it was named with.</p>", unsafe_allow_html=True)
choice = st.selectbox("Country", totals["country"].tolist(), index=0)
one = country[country["country"] == choice]
mine = heads[heads["countries"].fillna("").str.split(";").apply(lambda c: choice in c)]
row = totals.set_index("country").loc[choice]
named_in = int(row["headlines"]) if pd.notna(row["headlines"]) else 0
st.markdown(f"<p class='note'><b>{html.escape(choice)}</b>: {row['points']:.1f} severity points per 100 headlines, "
            f"named in {named_in:,} conflict headlines.</p>", unsafe_allow_html=True)

mix = mine["label"].value_counts()
order = ["armed_violence", "threat_coercion", "protest", "diplomacy"]
if len(mine):
    bar = "".join(f"<div style='width:{mix.get(k, 0) / len(mine) * 100:.1f}%;background:{TYPE_COLORS[k]}'></div>"
                  for k in order if mix.get(k, 0))
    legend = "".join(f"<span><i style='background:{TYPE_COLORS[k]}'></i>{LABELS[k]} {mix.get(k, 0)}</span>"
                     for k in order if mix.get(k, 0))
    st.markdown(f"<div class='mix' role='img' aria-label='Event types of headlines naming {html.escape(choice)}'>{bar}</div>"
                f"<div class='legend'>{legend}</div>", unsafe_allow_html=True)

days = glob[["date"]].merge(one[["date", "index", "index_7d"]], on="date", how="left").fillna(0)
color = ramp_color(row["points"])
area = alt.Chart(days).mark_area(color=color, opacity=0.35, interpolate="monotone").encode(
    x=alt.X("date:T", title=None, axis=alt.Axis(format="%-d %b")), y=alt.Y("index:Q", title="Daily index"))
line = alt.Chart(days).mark_line(color=INK, strokeWidth=1.6, interpolate="monotone").encode(
    x="date:T", y="index_7d:Q",
    tooltip=[alt.Tooltip("date:T", format="%-d %b %Y", title="Day"), alt.Tooltip("index:Q", title="Index", format=".1f"),
             alt.Tooltip("index_7d:Q", title="7-day average", format=".1f")])
st.altair_chart(style((area + line).properties(height=230)), width="stretch")
st.caption("Shaded: each day's index. Line: 7-day average.")

worst = one.nlargest(3, "index")
worst_items = []
for w in worst.itertuples():
    same = mine[mine["date"] == w.date].sort_values("severity", ascending=False)
    head = html.escape(same["title"].iloc[0]) if len(same) else ""
    worst_items.append(f"<li><b>{day(w.date)}</b>, index {w.index:.1f}<br><span>{head}</span></li>")
pairs_named = mine["countries"].fillna("").str.split(";").explode()
pairs_named = pairs_named[(pairs_named != "") & (pairs_named != choice)].value_counts().head(5)
with_items = "".join(f"<li>{html.escape(c)} <span>in {n} headlines</span></li>" for c, n in pairs_named.items())
st.markdown("<div class='pass'><div><h3>Worst days</h3><ul>" + "".join(worst_items) + "</ul></div>"
            f"<div><h3>Named together with</h3><ul>{with_items or '<li><span>No other country named.</span></li>'}</ul></div></div>",
            unsafe_allow_html=True)

links = "".join(
    f"<a class='hl' href='{html.escape(str(r.url))}' target='_blank' rel='noopener'>"
    f"<span class='s' style='background:{sev_color(r.severity)}'>{int(r.severity)}</span>"
    f"<span><span class='t'>{html.escape(str(r.title))}</span><br>"
    f"<span class='m'>{LABELS.get(r.label, r.label)}, {day(r.date, '%b')} on {html.escape(str(r.domain))}</span></span></a>"
    for r in mine.sort_values(["severity", "date"], ascending=[False, False]).head(6).itertuples())
st.markdown(f"<h3 style='margin-top:1.6rem;font-size:1.05rem'>Most severe headlines</h3>"
            "<p class='note'>The number is the severity score from 0 to 10. Each headline opens the original article.</p>"
            + links, unsafe_allow_html=True)

