"""Streamlit helpers shared by every page: cached data, the shared sidebar filters, captions.

The KPI math lives in wildcat/metrics.py; this file only loads, filters and formats.
"""
import streamlit as st

from wildcat.data import build_monthly, client_snapshots, load_tables

ACCENT = "#E8590C"   # the one accent color: orange, as in the Assignment 7 report
DARK = "#3B3B3B"     # totals (dark grey, as in the Power BI waterfall)
GREY = "#C8C8C8"
TIERS = ["Retail", "HNW", "UHNW"]


@st.cache_data(show_spinner="Loading Wildcat data...")
def get_data():
    """Read the CSVs once per server session and return the two tables the pages use."""
    tables = load_tables()
    return build_monthly(tables), client_snapshots(tables)


def sidebar_filters(monthly):
    """Draw the shared sidebar. key= stores each choice in st.session_state, so it persists across pages."""
    years = sorted(monthly["year"].unique())
    regions = sorted(monthly["region"].unique())
    st.sidebar.header("Filters (all pages)")
    st.sidebar.selectbox("Year", years, index=len(years) - 1, key="year")
    st.sidebar.multiselect("Client tier", TIERS, default=TIERS, key="tiers")
    st.sidebar.multiselect("Region", regions, default=regions, key="regions")
    st.session_state["all_regions"] = regions   # so caption() needn't reload the data


def filters():
    """Return the active shared filters from st.session_state."""
    ss = st.session_state
    return ss["year"], list(ss["tiers"]), list(ss["regions"])


def segment(df):
    """Apply the tier and region filters (all years kept, so last-year values stay available)."""
    _, tiers, regions = filters()
    return df[df["client_tier"].isin(tiers) & df["region"].isin(regions)]


def caption():
    """One line stating the active filters, so a screenshot can't be misread."""
    year, tiers, regions = filters()
    tier_txt = "all tiers" if set(tiers) == set(TIERS) else ", ".join(tiers) or "none"
    region_txt = "all regions" if set(regions) == set(st.session_state.get("all_regions", regions)) else ", ".join(regions) or "none"
    st.caption(f"Filters: **{year}** · {tier_txt} · {region_txt}")


def require(condition, message="No data for this filter combination. Change the filters in the sidebar."):
    """Empty state: show a warning and stop the page instead of a traceback or an empty chart."""
    if not condition:
        st.warning(message)
        st.stop()


def money_axis(lo, hi, n=5):
    """Axis ticks labeled $K / $M / $B (Plotly's own SI format writes billions as 'G')."""
    import math

    from wildcat.metrics import money
    lo, hi = min(0.0, lo), max(0.0, hi)
    span = (hi - lo) or 1.0
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw)
    start = math.floor(lo / step) * step
    vals = [start + i * step for i in range(int((hi - start) / step) + 2)]
    return dict(tickvals=vals, ticktext=[money(v, 1).replace(".0", "") for v in vals])


def insight_title(text):
    """The page's insight title (a header, smaller than st.title so long sentences fit)."""
    st.header(text, divider="orange")
