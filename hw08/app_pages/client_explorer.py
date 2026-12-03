"""Client Explorer: new beyond Assignment 7. Which clients are beating their benchmark, and how is one client doing?"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app_common import insight_title, ACCENT, GREY, caption, filters, get_data, require
from wildcat import metrics as m

_, snaps = get_data()
year, tiers, regions = filters()

seg = snaps[snaps["client_tier"].isin(tiers) & snaps["region"].isin(regions) & (snaps["year"] == year)]
require(not seg.empty)
last = seg[seg["month"] == seg["month"].max()]          # clients at the last month of the year (a balance)

# ---------- page-specific filters (they apply to this page only)
st.sidebar.header("Client Explorer filters")
risk_all = sorted(last["risk_profile"].dropna().unique())
risk = st.sidebar.multiselect("Risk profile", risk_all, default=risk_all, key="ce_risk")
max_m = float(max(1.0, (last["aum"].max() / 1e6).round(1) + 0.1))
lo, hi = st.sidebar.slider("Ending AUM range ($M)", 0.0, max_m, (0.0, max_m), step=0.1, key="ce_aum")
excl = st.sidebar.checkbox("Exclude suspect returns", value=True, key="ce_suspect",
                           help="Drops rows flagged is_return_suspect = 1 (data errors, not performance)")

view = last[last["risk_profile"].isin(risk) & last["aum"].between(lo * 1e6, hi * 1e6)]
if excl:
    view = view[view["is_return_suspect"] == 0]
require(not view.empty, "No clients match these filters. Widen the risk profiles or the AUM range.")

beat = int((view["active_alpha_ytd"] > 0).sum())
insight_title(f"{beat:,} of {len(view):,} clients ({beat / len(view):.0%}) beat their benchmark in {year} (YTD)")
caption()
st.caption(f"This page: risk profile {'all' if set(risk) == set(risk_all) else ', '.join(risk)} · "
           f"AUM ${lo:,.1f}M–${hi:,.1f}M · suspect returns {'excluded' if excl else 'included'} · "
           f"as of {last['month'].max():%b %Y}")

c1, c2, c3 = st.columns(3)
c1.metric("Clients shown", f"{len(view):,}")
c2.metric("Their ending AUM", m.money(view["aum"].sum(), 2))
w = m.client_weighted_alpha(view)   # suspect returns always excluded, whatever the toggle says
c3.metric("AUM-weighted YTD alpha", m.pct(w, 2), m.alpha_signal(w), delta_color="off",
          help="Suspect returns are always excluded here; the toggle only changes the client list")

# ---------- client list + download
table = view.sort_values("aum", ascending=False)[[
    "client_id", "client_name", "client_tier", "risk_profile", "advisor", "region", "benchmark_name",
    "aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect",
]]
st.dataframe(
    table, hide_index=True, width="stretch", height=380,
    column_config={
        "client_id": st.column_config.NumberColumn("ID", format="%d"),
        "client_name": "Client", "client_tier": "Tier", "risk_profile": "Risk profile",
        "advisor": "Advisor", "region": "Region", "benchmark_name": "Benchmark",
        "aum": st.column_config.NumberColumn("Ending AUM", format="dollar"),
        "return_ytd": st.column_config.NumberColumn("Return YTD", format="percent"),
        "benchmark_return_ytd": st.column_config.NumberColumn("Benchmark YTD", format="percent"),
        "active_alpha_ytd": st.column_config.NumberColumn("Alpha YTD", format="percent"),
        "is_return_suspect": st.column_config.CheckboxColumn("Suspect?"),
    },
)
st.download_button(
    "Download this client list (CSV)", table.to_csv(index=False).encode("utf-8"),
    file_name=f"wildcat_clients_{year}.csv", mime="text/csv",
)

# ---------- detail view: one client's return vs benchmark through the year
st.divider()
labels = (table["client_name"] + " (#" + table["client_id"].astype(str) + ")").tolist()
pick = st.selectbox("Client detail", labels, key="ce_client")
cid = int(pick.rsplit("#", 1)[1].rstrip(")"))
hist = seg[seg["client_id"] == cid].sort_values("month")
info = hist.iloc[-1]

st.subheader(f"{info['client_name']} · {info['client_tier']} · {info['risk_profile']} · advisor {info['advisor']}")
d1, d2, d3, d4 = st.columns(4)
d1.metric("Ending AUM", m.money(info["aum"], 2))
d2.metric("Return YTD", m.pct(info["return_ytd"], 2))
d3.metric(f"Benchmark ({info['benchmark_name']})", m.pct(info["benchmark_return_ytd"], 2))
d4.metric("Alpha YTD", m.pct(info["active_alpha_ytd"], 2),
          "suspect return" if info["is_return_suspect"] == 1 else None, delta_color="off")
if hist["is_return_suspect"].eq(1).any():
    st.warning("This client has months flagged as suspect returns: treat the return line with caution.")

verdict = "ahead of" if info["active_alpha_ytd"] > 0 else "behind"
fig = go.Figure([
    go.Scatter(x=hist["month"], y=hist["return_ytd"], name="Client return YTD", mode="lines+markers",
               line=dict(color=ACCENT, width=3)),
    go.Scatter(x=hist["month"], y=hist["benchmark_return_ytd"], name=f"{info['benchmark_name']} YTD",
               mode="lines", line=dict(color=GREY, width=3, dash="dash")),
])
fig.update_layout(
    title=f"{info['client_name']} finished {year} {abs(info['active_alpha_ytd']):.1%} {verdict} the benchmark",
    yaxis=dict(tickformat=".0%", zeroline=True), legend=dict(orientation="h", y=1.1), height=400,
)
st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
