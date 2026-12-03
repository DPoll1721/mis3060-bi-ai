"""Advisor Explorer: extends Assignment 7 Page 2 (Segment Detail) from tiers to advisors. Who is driving the book?"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app_common import insight_title, money_axis, ACCENT, DARK, caption, filters, get_data, require, segment
from wildcat import metrics as m

GAP_BPS = 2.0   # flag an advisor whose fee rate is 2+ bps away from the firm rate for the same filters

monthly, snaps = get_data()
year, tiers, regions = filters()
seg = segment(monthly)
cur = seg[seg["year"] == year]
require(not cur.empty and not pd.isna(m.ending_aum(cur)))

firm_rate = m.effective_fee_rate_bps(cur)

# ---------- scorecard: one row per advisor, every KPI from wildcat.metrics
rows = []
for (adv_id, adv, region), part in seg.groupby(["advisor_id", "advisor", "region"]):
    g = m.growth_split(part, year)
    if pd.isna(g["ending_aum"]):
        continue
    now = part[part["year"] == year]
    rate = m.effective_fee_rate_bps(now)
    gap = rate - firm_rate
    rows.append({
        "Advisor": adv, "Region": region,
        "Ending AUM ($M)": g["ending_aum"] / 1e6,
        "AUM YoY": g["aum_yoy_pct"],
        "Clients": m.ending_clients(now),
        "Net flows ($M)": g["net_flows"] / 1e6,
        "Fee rate (bps)": rate,
        "Gap vs firm (bps)": gap,
        "Flag": ("n/a" if pd.isna(gap) else "▲ Above firm" if gap >= GAP_BPS
                 else "▼ Below firm" if gap <= -GAP_BPS else "In line"),
    })
card = pd.DataFrame(rows)
require(not card.empty)
card = card.sort_values("Ending AUM ($M)", ascending=False).reset_index(drop=True)

top = card.iloc[0]
insight_title(f"{top['Advisor']} manages the largest book: {m.money(top['Ending AUM ($M)'] * 1e6)} "
         f"of {m.money(m.ending_aum(cur))} in {year}")
caption()
below = int((card["Flag"] == "▼ Below firm").sum())
st.markdown(f"**Advisor scorecard** · firm fee rate for these filters: **{m.bps(firm_rate)}** · "
            f"{below} of {len(card)} advisors charge {GAP_BPS:.0f}+ bps below it")

st.dataframe(
    card, hide_index=True, width="stretch",
    column_config={
        "Ending AUM ($M)": st.column_config.ProgressColumn(
            "Ending AUM", format="$%.1fM", min_value=0, max_value=float(card["Ending AUM ($M)"].max())),
        "AUM YoY": st.column_config.NumberColumn("AUM YoY %", format="percent"),
        "Clients": st.column_config.NumberColumn(format="%d"),
        "Net flows ($M)": st.column_config.NumberColumn("Net flows ($M)", format="%+.1f"),
        "Fee rate (bps)": st.column_config.NumberColumn(format="%.1f bps"),
        "Gap vs firm (bps)": st.column_config.NumberColumn(format="%+.1f bps",
                                                           help="Advisor fee rate − firm fee rate, same filters"),
        "Flag": st.column_config.TextColumn(help=f"±{GAP_BPS:.0f} bps from the firm fee rate"),
    },
)

# ---------- drill into one advisor
st.divider()
adv = st.selectbox("Drill into an advisor", card["Advisor"].tolist(), key="advisor_pick")
a_all = seg[seg["advisor"] == adv]
a_now = a_all[a_all["year"] == year]
ga = m.growth_split(a_all, year)
alpha = m.weighted_alpha(a_now)

st.subheader(f"{adv} · {a_all['region'].iloc[0]} · {year}")
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Ending AUM", m.money(ga["ending_aum"], 2),
          None if pd.isna(ga["aum_yoy_pct"]) else f"{ga['aum_yoy_pct']:+.1%} vs {year - 1}")
k2.metric("Ending clients", f"{m.ending_clients(a_now):,}")
k3.metric("Net flows", m.money(ga["net_flows"]))
a_rate = m.effective_fee_rate_bps(a_now)
k4.metric("Fee rate", m.bps(a_rate),
          None if pd.isna(a_rate) else f"{a_rate - firm_rate:+.1f} bps vs firm", delta_color="off")
k5.metric("AUM-weighted alpha", m.pct(alpha, 2), m.alpha_signal(alpha), delta_color="off",
          help="YTD alpha at the last month, weighted by AUM, suspect returns excluded")

left, right = st.columns([1, 1])
with left:
    trend = a_all.groupby("month", as_index=False)["ending_aum"].sum()
    trend = trend[trend["ending_aum"] > 0]
    yr = trend[trend["month"].dt.year == year]
    fig = go.Figure([
        go.Scatter(x=trend["month"], y=trend["ending_aum"], mode="lines", line=dict(color=DARK),
                   hovertemplate="%{x|%b %Y}: %{y:$,.0f}<extra></extra>"),
        go.Scatter(x=yr["month"], y=yr["ending_aum"], mode="lines", line=dict(color=ACCENT, width=4),
                   hoverinfo="skip"),
    ])
    fig.update_layout(title=f"{adv}'s AUM over time ({year} highlighted)", showlegend=False, height=420,
                      yaxis=dict(range=[0, trend["ending_aum"].max() * 1.05], **money_axis(0, trend["ending_aum"].max())))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

with right:
    s = snaps[(snaps["advisor"] == adv) & snaps["client_tier"].isin(tiers)]
    s_now = s[s["year"] == year]
    s_now = s_now[s_now["month"] == s_now["month"].max()]
    s_ly = s[s["year"] == year - 1]
    s_ly = s_ly[s_ly["month"] == s_ly["month"].max()].set_index("client_id")["aum"]
    top10 = s_now.nlargest(10, "aum").copy()
    top10["aum_yoy"] = top10["aum"] / top10["client_id"].map(s_ly) - 1
    top10["alpha"] = top10["active_alpha_ytd"].where(top10["is_return_suspect"] == 0)
    share = top10["aum"].sum() / s_now["aum"].sum() if not s_now.empty else float("nan")
    st.markdown(f"**Top 10 clients hold {m.pct(share)} of this book**")
    top10["aum"] = top10["aum"] / 1e6
    st.dataframe(
        top10[["client_name", "client_tier", "risk_profile", "aum", "aum_yoy", "alpha"]],
        hide_index=True, width="stretch",
        column_config={
            "client_name": "Client", "client_tier": "Tier",
            "risk_profile": st.column_config.TextColumn("Risk profile", width="small"),
            "aum": st.column_config.NumberColumn("AUM", format="$%.1fM"),
            "aum_yoy": st.column_config.NumberColumn("YoY", format="percent"),
            "alpha": st.column_config.NumberColumn("Alpha", format="percent",
                                                   help="Blank = suspect return, excluded"),
        },
    )
