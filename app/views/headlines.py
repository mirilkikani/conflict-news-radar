"""Headlines: search and filter every conflict headline behind the index."""
from common import LABELS, day, load

import pandas as pd
import streamlit as st

country, glob, heads, totals, gpr, metrics_a, metrics_b, gpr_sum = load()

st.markdown("<h1 class='mast' style='font-size:2.6rem'>Headlines</h1>"
            "<p class='lede'>Every conflict headline behind the index. Filter by country, event type, date or "
            "severity, search for a word, and open the original article.</p>", unsafe_allow_html=True)

c1, c2 = st.columns(2)
with c1:
    picked_countries = st.multiselect("Countries", totals["country"].tolist(), placeholder="All countries")
    query = st.text_input("Search in headlines", placeholder="ceasefire")
with c2:
    types = [k for k in LABELS if k != "not_conflict"]
    picked_types = st.multiselect("Event types", types, format_func=LABELS.get, placeholder="All event types")
    min_sev = st.slider("Minimum severity", 1, 10, 1)

first, last = heads["date"].min().date(), heads["date"].max().date()
date_from, date_to = st.slider("Dates", min_value=first, max_value=last, value=(first, last), format="D MMM")

view = heads[(heads["severity"] >= min_sev)
             & (heads["date"].dt.date >= date_from) & (heads["date"].dt.date <= date_to)]
if picked_countries:
    view = view[view["countries"].fillna("").str.split(";").apply(lambda c: bool(set(c) & set(picked_countries)))]
if picked_types:
    view = view[view["label"].isin(picked_types)]
if query.strip():
    view = view[view["title"].str.contains(query.strip(), case=False, regex=False, na=False)]

view = view.sort_values(["date", "severity"], ascending=[False, False])
st.markdown(f"<p class='note'><b>{len(view):,}</b> of {len(heads):,} conflict headlines, "
            f"{day(pd.Timestamp(date_from))} to {day(pd.Timestamp(date_to))}.</p>", unsafe_allow_html=True)

if view.empty:
    st.info("No headlines match these filters. Remove a filter or widen the dates.")
else:
    table = view.assign(type=view["label"].map(LABELS), countries=view["countries"].fillna("").str.replace(";", ", "))
    st.dataframe(
        table[["date", "severity", "type", "title", "countries", "url"]],
        column_config={
            "date": st.column_config.DateColumn("Date", format="D MMM YYYY"),
            "severity": st.column_config.ProgressColumn("Severity", min_value=0, max_value=10, format="%d"),
            "type": "Event type",
            "title": st.column_config.TextColumn("Headline", width="large"),
            "countries": "Countries named",
            "url": st.column_config.LinkColumn("Article", display_text="Open"),
        },
        hide_index=True, width="stretch", height=560)
    st.download_button("Download these headlines (CSV)", table.drop(columns=["label"]).to_csv(index=False),
                       file_name="conflict_headlines.csv", mime="text/csv")
st.caption("Headlines and links come from The GDELT Project. Only headlines with a severity above 0 are listed.")
