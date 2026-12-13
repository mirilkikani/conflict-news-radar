"""Overview: map, key facts, world score over time, top countries."""
from common import (INK, LABELS, LAND, PAPER, RAMP, SEA, TYPE_COLORS, WORLD, day, load, ramp_color,  # noqa: F401
                    sev_color, style)
import html

import altair as alt
import pandas as pd
import streamlit as st

country, glob, heads, totals, gpr, metrics_a, metrics_b, gpr_sum = load()
start, end = glob["date"].min(), glob["date"].max()
vmax = float(totals["points"].max())

# ---------------------------------------------------------------- masthead
st.markdown(f"""
<h1 class="mast">Conflict News Radar</h1>
<p class="lede">Every day, an AI reads public news headlines about conflict, works out what happened and
which countries are named, and scores how severe it was. Here is what it found from {day(start)} to {day(end)} {end.year}.</p>
<span class="stamp"><i></i>Updated every day, latest news from {day(end, '%b')}</span>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------- map
mapped = totals.dropna(subset=["iso_num"]).assign(iso_num=lambda d: d["iso_num"].astype(int))
world = alt.topo_feature(WORLD, "countries")
sphere = alt.Chart(alt.sphere()).mark_geoshape(fill=SEA, stroke=None)
land = alt.Chart(world).mark_geoshape(fill=LAND, stroke=PAPER, strokeWidth=0.6)
heat = alt.Chart(world).mark_geoshape(stroke=PAPER, strokeWidth=0.6).encode(
    color=alt.Color("points:Q", scale=alt.Scale(range=RAMP, domain=[0, vmax]),
                    legend=alt.Legend(title="Severity points per 100 headlines", orient="bottom-left",
                                      direction="horizontal", gradientLength=180)),
    tooltip=[alt.Tooltip("country:N", title="Country"),
             alt.Tooltip("points:Q", title="Points per 100 headlines", format=".1f"),
             alt.Tooltip("headlines:Q", title="Headlines naming it")],
).transform_lookup(lookup="id", from_=alt.LookupData(mapped, "iso_num", ["country", "points", "headlines"])
).transform_filter("isValid(datum.points)")
worst_day = glob[~glob["low_coverage"]].nlargest(1, "global_index").iloc[0]
map_col, facts_col = st.columns([2.7, 1], gap="large")
with map_col:
    st.altair_chart(style((sphere + land + heat).project("equalEarth").properties(height=400)), width="stretch")
with facts_col:
    st.markdown(
        "<div class='facts'>"
        f"<div><span>Most severe news</span><b>{html.escape(totals.iloc[0]['country'])}</b>"
        f"<em>{totals.iloc[0]['points']:.1f} points per 100 headlines</em></div>"
        f"<div><span>Worst day worldwide</span><b>{day(worst_day['date'])}</b>"
        f"<em>{worst_day['global_index']:.0f} points per 100 headlines</em></div>"
        f"<div><span>Headlines read</span><b>{int(glob['headlines'].sum()):,}</b>"
        f"<em>{len(heads):,} of them about conflict</em></div></div>", unsafe_allow_html=True)
st.caption("The darker the country, the more severe its news over the whole period. Hover a country for its numbers.")


st.markdown("<h2 class='part'>The world's score, day by day</h2>"
            "<p class='note'>All countries together. The three highest days are labelled with the headline behind them.</p>",
            unsafe_allow_html=True)
picked = []                                    # 3 highest days, at least 7 days apart so labels don't collide
for r in glob[~glob["low_coverage"]].sort_values("global_index", ascending=False).itertuples():
    if all(abs((r.date - p.date).days) >= 7 for p in picked):
        picked.append(r)
    if len(picked) == 3:
        break
peaks = pd.DataFrame([{
    "date": r.date, "global_index": r.global_index,
    "label": f"{day(r.date, '%b')}: {r.global_index:.0f}",
    "headline": (heads[heads["date"] == r.date].sort_values("severity", ascending=False)["title"].head(1).tolist() or [""])[0],
} for r in picked])
gdays = glob.assign(avg7=glob.set_index("date")["global_index"].rolling("7D").mean().round(1).to_numpy())  # by calendar days
x_axis = alt.X("date:T", title=None, axis=alt.Axis(format="%-d %b", tickCount=7))
g_area = alt.Chart(gdays).mark_area(color="#DDA448", opacity=0.28, interpolate="monotone").encode(
    x=x_axis, y=alt.Y("global_index:Q", title="Severity points per 100 headlines"))
g_line = alt.Chart(gdays).mark_line(color=INK, strokeWidth=2.5, interpolate="monotone").encode(x="date:T", y="avg7:Q")
g_hover = alt.Chart(gdays).mark_point(size=80, opacity=0).encode(
    x="date:T", y="global_index:Q",
    tooltip=[alt.Tooltip("date:T", format="%-d %B %Y", title="Day"),
             alt.Tooltip("global_index:Q", title="Score that day", format=".0f"),
             alt.Tooltip("avg7:Q", title="7-day average", format=".0f"),
             alt.Tooltip("headlines:Q", title="Headlines read")])
g_peak = alt.Chart(peaks).mark_point(filled=True, size=90, color="#6E1423").encode(
    x="date:T", y="global_index:Q",
    tooltip=[alt.Tooltip("date:T", format="%-d %B", title="Day"), alt.Tooltip("global_index:Q", format=".0f", title="Score"),
             alt.Tooltip("headline:N", title="Most severe headline")])
g_text = g_peak.mark_text(dy=-14, color="#6E1423", fontWeight="bold", fontSize=12).encode(text="label:N")
st.altair_chart(style((g_area + g_line + g_hover + g_peak + g_text).properties(height=300)), width="stretch")
st.caption("Shaded: each day's score. Dark line: 7-day average. Red points: the three worst days; hover them for the "
           "headline behind the spike. Gaps are days the news API refused.")

# ---------------------------------------------------------------- top 10 + comparison over time
st.markdown("<h2 class='part'>Which countries had the most severe news?</h2>"
            "<p class='note'>Severity points per 100 headlines over the whole period. A higher bar means more, "
            "and more violent, conflict news naming that country. When the United States strikes Iran, both get points.</p>",
            unsafe_allow_html=True)
top10 = totals.head(10).copy()
bars = alt.Chart(top10).mark_bar(cornerRadiusEnd=3, height=20).encode(
    x=alt.X("points:Q", title="Severity points per 100 headlines"),
    y=alt.Y("country:N", sort="-x", title=None, axis=alt.Axis(labelFontSize=13, labelColor=INK)),
    color=alt.Color("points:Q", scale=alt.Scale(range=RAMP, domain=[0, vmax]), legend=None),
    tooltip=[alt.Tooltip("country:N", title="Country"), alt.Tooltip("points:Q", format=".1f", title="Points"),
             alt.Tooltip("headlines:Q", title="Headlines naming it")])
bar_labels = bars.mark_text(align="left", dx=5, color=INK, fontWeight="bold").encode(
    text=alt.Text("points:Q", format=".1f"), color=alt.value(INK))
st.altair_chart(style((bars + bar_labels).properties(height=360)), width="stretch")

st.markdown("<p class='note' style='margin-top:1.4rem'><b>The top five over time.</b> Each line is a country's "
            "7-day average, so you can see when its news got worse or calmer.</p>", unsafe_allow_html=True)
top5 = totals.head(5)["country"].tolist()
over = (glob[["date"]].assign(key=1)
        .merge(pd.DataFrame({"country": top5, "key": 1}), on="key").drop(columns="key")
        .merge(country[["date", "country", "index_7d"]], on=["date", "country"], how="left")
        .fillna({"index_7d": 0}))
st.altair_chart(style(alt.Chart(over).mark_line(strokeWidth=2.2, interpolate="monotone").encode(
    x=x_axis, y=alt.Y("index_7d:Q", title="7-day average"),
    color=alt.Color("country:N", sort=top5, title=None,
                    scale=alt.Scale(range=["#6E1423", "#B5542D", "#DDA448", "#5F8A8B", "#5B6B76"])),
    tooltip=[alt.Tooltip("date:T", format="%-d %B", title="Day"), "country:N",
             alt.Tooltip("index_7d:Q", format=".1f", title="7-day average")],
).properties(height=280)), width="stretch")

