"""Wildcat Capital Insights: entry point.

Run from the hw08 folder:  streamlit run streamlit_app.py
Sets the page config, loads the data once (cached), draws the shared sidebar, and runs the selected page.
"""
import streamlit as st

from app_common import get_data, sidebar_filters

st.set_page_config(page_title="Wildcat Capital Insights", page_icon="📈", layout="wide")

monthly, _ = get_data()          # cached: the CSVs are read once, not on every click
sidebar_filters(monthly)         # shared filters, stored in st.session_state with key=

pages = [
    st.Page("app_pages/growth_overview.py", title="Growth Overview", icon="📊", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer", icon="🧑‍💼"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer", icon="🔎"),
    st.Page("app_pages/about.py", title="About", icon="ℹ️"),
]
st.navigation(pages).run()
