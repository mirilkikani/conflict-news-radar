"""Conflict News Radar - Streamlit dashboard (start file with the page menu).

Run locally:  streamlit run app\\streamlit_app.py
Reads only the small result files in results/ (no models, no API keys).
Pages live in app/views/; shared data, colours and style in app/common.py.
"""
import streamlit as st

from common import inject_css

st.set_page_config(page_title="Conflict News Radar", page_icon="🗺️", layout="wide",
                   initial_sidebar_state="collapsed")
inject_css()

page = st.navigation([
    st.Page("views/overview.py", title="Overview", icon=":material/public:", default=True),
    st.Page("views/passport.py", title="Country passport", icon=":material/flag:"),
    st.Page("views/headlines.py", title="Headlines", icon=":material/newspaper:"),
    st.Page("views/method.py", title="How it works", icon=":material/science:"),
], position="top")
page.run()

st.markdown(
    "<div class='foot'>Made by <a href='https://www.mirilkikani.com' target='_blank' rel='noopener' style='color:inherit;text-decoration:underline'>Miril Kikani</a>. Code and method on "
    "<a href='https://github.com/mirilkikani/conflict-news-radar' target='_blank' rel='noopener'>GitHub</a>, "
    "contact on <a href='https://www.linkedin.com/in/mirilkikani' target='_blank' rel='noopener'>LinkedIn</a>.<br>"
    "Headlines and links from <a href='https://www.gdeltproject.org/' target='_blank' rel='noopener'>The GDELT Project</a>. "
    "GPR Index by Dario Caldara and Matteo Iacoviello "
    "(<a href='https://www.matteoiacoviello.com/gpr.htm' target='_blank' rel='noopener'>CC BY</a>).</div>",
    unsafe_allow_html=True)
