"""Growth Overview: rebuilds Assignment 7 Page 1 (Growth Drivers). Where did this year's AUM growth come from?"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app_common import insight_title, money_axis, ACCENT, DARK, GREY, TIERS, caption, filters, get_data, require, segment
from wildcat import metrics as m

monthly, _ = get_data()
year, tiers, regions = filters()
seg = segment(monthly)                       # tier + region filters, all years
cur = seg[seg["year"] == year]
require(not cur.empty and not pd.isna(m.ending_aum(cur)))

g = m.growth_split(seg, year)
change = g["ending_aum"] - g["ending_aum_ly"]

# ---------- insight title (computed from the data)
if pd.isna(g["market_change"]):
    title = f"{year} is the first year in the data: Ending AUM was {m.money(g['ending_aum'])}"
elif change > 0 and 0 < g["market_change"] <= change:
    title = (f"{g['market_change'] / change:.0%} of {year} AUM growth came from existing assets, "
             f"not new money; net flows added {m.money(g['net_flows'])}")
else:
    title = (f"AUM changed by {m.money(change)} in {year}: market change {m.money(g['market_change'])}, "
             f"net flows {m.money(g['net_flows'])}")
insight_title(title)
caption()

# ---------- KPI cards
c1, c2, c3, c4 = st.columns(4)
c1.metric("Ending AUM", m.money(g["ending_aum"], 2),
          None if pd.isna(g["aum_yoy_pct"]) else f"{g['aum_yoy_pct']:+.1%} vs {year - 1}",
          help="AUM at the last month of the year (a balance, never summed across months)")
c2.metric("Net Flows", m.money(g["net_flows"]), help="Deposits minus withdrawals, summed over the year")
c3.metric("Market Change", m.money(g["market_change"], 2),
          help="(Ending AUM − Ending AUM LY) − Net Flows: the AUM change not explained by new money")
c4.metric("Organic Growth", m.pct(g["organic_growth"], 2), help="Net Flows ÷ Ending AUM LY")

if pd.isna(g["market_change"]):
    st.info(f"{year} has no prior year in the data, so the flows-vs-market split starts in {year + 1}. "
            "The AUM trend below still applies.")
else:
    left, mid, right = st.columns(3)

    # ---------- flows vs market: waterfall as floating bars (one accent color)
    with left:
        bars = pd.DataFrame({
            "step": ["Net flows", "Market change", "Total change"],
            "base": [0, g["net_flows"], 0],
            "value": [g["net_flows"], g["market_change"], change],
            "color": [GREY, ACCENT, DARK],
        })
        fig = go.Figure(go.Bar(
            x=bars["step"], y=bars["value"], base=bars["base"], marker_color=bars["color"],
            text=[m.money(v, 2) for v in bars["value"]], textposition="outside",
            hovertemplate="%{x}: %{text}<extra></extra>",
        ))
        fig.update_layout(
            title=dict(text=f"Of the {m.money(change, 2)} AUM change,<br>market change was "
                            f"{m.money(g['market_change'], 2)}", font_size=15),
            yaxis=dict(range=[min(0, change, g["net_flows"]) * 1.1, max(0, change, g["net_flows"]) * 1.15],
                       **money_axis(min(0, change, g["net_flows"]), max(change, g["net_flows"]))),
            showlegend=False, margin=dict(t=60, b=10), height=420,
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    def split_by(col, order):
        rows = []
        for key in order:
            part = m.growth_split(seg[seg[col] == key], year)
            rows.append({col: key, "Net flows": part["net_flows"], "Market change": part["market_change"]})
        out = pd.DataFrame(rows).dropna()
        out["Total"] = out["Net flows"] + out["Market change"]
        return out

    # ---------- split by client tier (share of each tier's growth, as in Power BI)
    with mid:
        by_tier = split_by("client_tier", [t for t in TIERS if t in tiers])
        if by_tier.empty:
            st.info("No tier selected.")
        else:
            positive = (by_tier[["Net flows", "Market change"]] >= 0).all().all()
            if positive:
                by_tier["nf_share"] = by_tier["Net flows"] / by_tier["Total"]
                by_tier = by_tier.sort_values("nf_share")          # largest share on top
                top = by_tier.iloc[-1]
                fig = go.Figure([
                    go.Bar(y=by_tier["client_tier"], x=by_tier["nf_share"], name="Net flows", orientation="h",
                           marker_color=GREY, text=[m.pct(v) for v in by_tier["nf_share"]]),
                    go.Bar(y=by_tier["client_tier"], x=1 - by_tier["nf_share"], name="Market change",
                           orientation="h", marker_color=ACCENT, text=[m.pct(1 - v) for v in by_tier["nf_share"]]),
                ])
                fig.update_layout(barmode="stack", xaxis=dict(tickformat=".0%", range=[0, 1]),
                                  title=dict(text=f"{top['client_tier']} got {top['nf_share']:.0%} of its growth<br>from new money",
                                             font_size=15))
            else:  # a negative part can't be shown as a share: fall back to dollars
                by_tier = by_tier.sort_values("Total")
                fig = go.Figure([
                    go.Bar(y=by_tier["client_tier"], x=by_tier[c], name=c, orientation="h", marker_color=col)
                    for c, col in [("Net flows", GREY), ("Market change", ACCENT)]
                ])
                fig.update_layout(barmode="relative",
                                  xaxis=money_axis(by_tier[["Net flows", "Market change"]].clip(upper=0).sum(axis=1).min(),
                                                   by_tier[["Net flows", "Market change"]].clip(lower=0).sum(axis=1).max()),
                                  title=dict(text="AUM change by client tier:<br>net flows vs market change", font_size=15))
            fig.update_traces(textposition="inside")
            fig.update_layout(legend=dict(orientation="h", y=-0.12, x=0), margin=dict(t=80, b=50), height=420)
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    # ---------- split by region (dollars, sorted, from zero)
    with right:
        by_region = split_by("region", regions).sort_values("Total")
        if by_region.empty:
            st.info("No region selected.")
        else:
            top = by_region.iloc[-1]
            fig = go.Figure([
                go.Bar(y=by_region["region"], x=by_region[c], name=c, orientation="h", marker_color=col,
                       hovertemplate="%{y}: %{x:$,.0f}<extra>" + c + "</extra>")
                for c, col in [("Net flows", GREY), ("Market change", ACCENT)]
            ])
            fig.update_layout(
                barmode="relative",
                title=dict(text=f"{top['region']} led growth<br>with {m.money(top['Total'])}", font_size=15),
                xaxis=money_axis(by_region[["Net flows", "Market change"]].clip(upper=0).sum(axis=1).min(),
                                 by_region[["Net flows", "Market change"]].clip(lower=0).sum(axis=1).max()),
                legend=dict(orientation="h", y=-0.12, x=0), margin=dict(t=80, b=50), height=420,
            )
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

# ---------- AUM trend (balances summed across segments within a month only)
trend = seg.groupby("month", as_index=False)["ending_aum"].sum()
trend = trend[trend["ending_aum"] > 0]
first, last = trend.iloc[0], trend.iloc[-1]
fig = go.Figure(go.Scatter(x=trend["month"], y=trend["ending_aum"], mode="lines", line=dict(color=DARK),
                           hovertemplate="%{x|%b %Y}: %{y:$,.0f}<extra></extra>"))
sel = trend[trend["month"].dt.year == year]
fig.add_trace(go.Scatter(x=sel["month"], y=sel["ending_aum"], mode="lines", line=dict(color=ACCENT, width=4),
                         name=str(year), hoverinfo="skip"))
fig.update_layout(
    title=(f"AUM went from {m.money(first['ending_aum'])} ({first['month']:%b %Y}) to "
           f"{m.money(last['ending_aum'])} ({last['month']:%b %Y}); {year} highlighted"),
    yaxis=dict(range=[0, trend["ending_aum"].max() * 1.05], **money_axis(0, trend["ending_aum"].max())),
    showlegend=False, height=380,
)
st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

st.caption(
    "Market Change caveat: Market Change = (Ending AUM − Ending AUM LY) − Net Flows. It is the part of the year's "
    "AUM change not explained by net new money, so it includes investment performance plus fees, dividends and "
    "other cash effects, not pure market return. In 2020–2023 it also absorbs clients joining or leaving; "
    "2024 had no new or departed clients."
)
