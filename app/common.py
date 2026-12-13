"""Shared data, colours, chart style and page style for every page of the dashboard."""
import html
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

RESULTS = Path(__file__).resolve().parent.parent / "results"
WORLD = "https://cdn.jsdelivr.net/npm/vega-datasets@v2/data/world-110m.json"

PAPER, INK, MUTED, SEA, LAND = "#E9EDEF", "#1B2630", "#5B6B76", "#D3DDE2", "#F6F7F5"
RAMP = ["#F1E3B6", "#DDA448", "#B5542D", "#6E1423"]          # sand -> oxblood = more severe
TYPE_COLORS = {"armed_violence": "#6E1423", "threat_coercion": "#DDA448", "protest": "#5B6B76",
               "diplomacy": "#5F8A8B"}
LABELS = {"armed_violence": "Armed violence", "threat_coercion": "Threat or coercion",
          "protest": "Protest", "diplomacy": "Diplomacy", "not_conflict": "Not conflict"}


@st.cache_data(ttl=3600)   # reload new data at most every hour
def load():
    read = lambda name: pd.read_csv(RESULTS / name)  # noqa: E731
    country = read("daily_country_index.csv").assign(date=lambda d: pd.to_datetime(d["date"]))
    glob = read("daily_global_index.csv").assign(date=lambda d: pd.to_datetime(d["date"]))
    heads = read("app_headlines.csv").assign(date=lambda d: pd.to_datetime(d["date"]))
    totals = read("country_totals.csv")
    gpr = read("gpr_comparison.csv").assign(date=lambda d: pd.to_datetime(d["date"]))
    js = lambda name: json.loads((RESULTS / name).read_text(encoding="utf-8"))  # noqa: E731
    return country, glob, heads, totals, gpr, js("metrics_a.json"), js("metrics_b.json"), js("gpr_summary.json")


def day(d, fmt: str = "%B") -> str:
    """'3 November' style dates that also work on Windows (no %-d there)."""
    return f"{d.day} {d.strftime(fmt)}"


def ramp_color(value: float) -> str:
    """Same sand -> oxblood scale as the map, for list squares and bars."""
    vmax = float(load()[3]["points"].max())
    share = min(max(value / vmax, 0), 1) if vmax else 0
    return RAMP[min(int(share * len(RAMP)), len(RAMP) - 1)]


def sev_color(severity: int) -> str:
    return RAMP[min(int(severity) // 3, 3)]


def style(chart: alt.Chart) -> alt.Chart:
    return (chart.configure(background="transparent", font="Archivo")
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor=MUTED, titleColor=MUTED, gridColor="#CFD8DC", domain=False,
                            tickColor="#CFD8DC", labelFontSize=12, titleFontSize=12, titleFontWeight=500)
            .configure_legend(labelColor=MUTED, titleColor=MUTED, orient="top-left"))



CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,300..900&display=swap');
html, body, .stApp, .stMarkdown, button, input, [data-testid="stMetricValue"] { font-family: 'Archivo', sans-serif; }
.stApp { background: #E9EDEF; color: #1B2630; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1180px; padding-top: 2.2rem; }
h1.mast { font-stretch: 118%; font-weight: 850; font-size: clamp(2.6rem, 6vw, 4.6rem); line-height: .95;
          letter-spacing: -.035em; margin: 0; color: #1B2630; }
.lede { font-size: 1.15rem; line-height: 1.55; max-width: 38rem; color: #33424D; margin: .9rem 0 0; }
.stamp { display: inline-block; margin-top: 1.1rem; padding: .35rem .7rem; border: 1.5px solid #1B2630;
         border-radius: 4px; font-weight: 600; font-size: .85rem; transform: rotate(-1.5deg); }
.stamp i { display: inline-block; width: .55rem; height: .55rem; border-radius: 50%; background: #6E1423;
           margin-right: .45rem; vertical-align: .05rem; }
h2.part { font-stretch: 112%; font-weight: 800; font-size: 1.7rem; letter-spacing: -.02em;
          margin: 3.2rem 0 .35rem; color: #1B2630; }
p.note { color: #5B6B76; margin: 0 0 1rem; max-width: 44rem; line-height: 1.5; }

.facts { display: grid; gap: 1.3rem; margin-top: 1.2rem; }
.facts div { border-top: 3px solid #1B2630; padding-top: .55rem; }
.facts span { display: block; color: #5B6B76; font-size: .9rem; }
.facts b { display: block; font-stretch: 112%; font-size: 1.7rem; font-weight: 800; line-height: 1.15; }
.facts em { font-style: normal; color: #33424D; font-size: .9rem; }
.mix { display: flex; height: 14px; border-radius: 3px; overflow: hidden; margin: .5rem 0 .4rem; }
.legend { display: flex; flex-wrap: wrap; gap: .3rem 1.1rem; color: #33424D; font-size: .9rem; }
.legend i { display: inline-block; width: .7rem; height: .7rem; border-radius: 2px; margin-right: .35rem; vertical-align: -.05rem; }
.pass { display: grid; grid-template-columns: 1fr 1fr; gap: 2.4rem; margin-top: 1rem; }
.pass h3 { font-stretch: 108%; font-size: 1.05rem; font-weight: 750; margin: 0 0 .4rem; }
.pass ul { list-style: none; padding: 0; margin: 0; }
.pass li { padding: .45rem 0; border-bottom: 1px solid #CFD8DC; line-height: 1.4; }
.pass li b { font-variant-numeric: tabular-nums; }
.pass li span { color: #5B6B76; font-size: .88rem; }
@media (max-width: 900px) { .pass { grid-template-columns: 1fr; } }
.rank { list-style: none; margin: .4rem 0 0; padding: 0; counter-reset: r; }
.rank li { display: grid; grid-template-columns: 1.6rem 1fr auto; gap: .5rem; align-items: baseline;
           padding: .42rem 0; border-bottom: 1px solid #CFD8DC; counter-increment: r; }
.rank li::before { content: counter(r); color: #5B6B76; font-variant-numeric: tabular-nums; font-size: .85rem; }
.rank .c { font-weight: 600; }
.rank .v { font-variant-numeric: tabular-nums; font-weight: 700; }
.rank .bar { grid-column: 2 / 4; height: 4px; border-radius: 2px; margin-top: .15rem; }

.hl { display: grid; grid-template-columns: 2.4rem 1fr; gap: .9rem; padding: .7rem 0;
      border-bottom: 1px solid #CFD8DC; color: inherit !important; text-decoration: none !important; }
.hl:focus-visible { outline: 2px solid #B5542D; outline-offset: 3px; }
.hl .s { width: 2.4rem; height: 2.4rem; border-radius: 4px; display: grid; place-items: center;
         font-weight: 800; color: #fff; font-variant-numeric: tabular-nums; }
.hl .t { font-weight: 600; line-height: 1.35; }
.hl:hover .t { text-decoration: underline; text-decoration-color: #B5542D; text-underline-offset: 3px; }
.hl .m { color: #5B6B76; font-size: .85rem; margin-top: .15rem; }

.models { margin-top: .6rem; }
.models .r { display: grid; grid-template-columns: minmax(12rem, 22rem) 1fr 3.2rem; gap: 1rem; align-items: center;
             padding: .55rem 0; border-bottom: 1px solid #CFD8DC; }
.models .track { height: 10px; background: #DCE3E7; border-radius: 2px; }
.models .fill { height: 100%; border-radius: 2px; }
.models .f { text-align: right; font-weight: 700; font-variant-numeric: tabular-nums; }
.models .r.best .n { font-weight: 700; }

.flow { display: grid; grid-template-columns: repeat(5, 1fr); gap: 1.2rem; margin-top: .6rem; }
.flow div { border-top: 3px solid #1B2630; padding-top: .6rem; }
.flow b { display: block; font-stretch: 112%; font-size: 1.05rem; }
.flow span { color: #5B6B76; font-size: .9rem; line-height: 1.45; }
.verdict { font-size: 1.15rem; line-height: 1.55; max-width: 44rem; border-left: 4px solid #6E1423; padding-left: 1rem; }
.foot { margin-top: 3.5rem; padding-top: 1rem; border-top: 1.5px solid #1B2630; color: #5B6B76; font-size: .88rem; line-height: 1.6; }
.foot a { color: #1B2630; }
@media (max-width: 900px) { .flow { grid-template-columns: 1fr 1fr; } .models .r { grid-template-columns: 1fr 3rem; }
                            .models .track { grid-column: 1 / 3; grid-row: 2; } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }
</style>
"""


def inject_css() -> None:
    """Page style shared by all pages (Archivo font, colours, lists, footer)."""
    st.markdown(CSS, unsafe_allow_html=True)
