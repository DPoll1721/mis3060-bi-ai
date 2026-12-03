"""About: KPI definitions, data limitations, and the audited AI-assisted summary (static text, no API calls)."""
import streamlit as st

from app_common import caption

st.header("About this app: definitions, limits, and how the numbers were checked")
caption()
st.caption("The definitions and the summary below are fixed; the sidebar filters do not change them.")

st.header("Pages")
st.markdown("""
| Page | Question it answers | Assignment 7 page |
|---|---|---|
| Growth Overview | Where did this year's AUM growth come from: new money or markets? | Rebuilds Page 1, *Growth Drivers* |
| Advisor Explorer | Which advisors hold the book, and who prices below the firm? | Extends Page 2, *Segment Detail*, from tiers to advisors |
| Client Explorer | Which clients beat their benchmark, and how did one client do? | New |
""")

st.header("KPI definitions")
st.markdown("""
| KPI | Definition | Type | Function in `wildcat/metrics.py` |
|---|---|---|---|
| Ending AUM | AUM in the **last month** of the selection, summed across clients | Balance: never summed across months | `ending_aum` |
| Ending AUM LY | Ending AUM for the prior year; none for 2020 | Balance | `growth_split` |
| Ending clients | Clients holding assets in the last month | Balance | `ending_clients` |
| Net Flows | Deposits − Withdrawals (Buy, Sell, Dividend and Advisory Fee rows ignored) | Flow: summed | `net_flows` |
| Market Change | (Ending AUM − Ending AUM LY) − Net Flows | Flow (residual) | `growth_split` |
| Organic Growth | Net Flows ÷ Ending AUM LY | Rate, recomputed from sums | `growth_split` |
| Total Fees | Sum of fee amounts | Flow | `total_fees` |
| Effective Fee Rate | Fees × 12 × 10,000 ÷ fee basis (the AUM fees were charged on) | Rate in bps, from sums | `effective_fee_rate_bps` |
| Fee Yield | Fees × 12 × 10,000 ÷ sum of monthly AUM | Rate in bps, from sums | `fee_yield_bps` |
| AUM-weighted alpha | Σ(AUM × YTD alpha) ÷ Σ AUM at the last month, suspect returns excluded | Rate, weighted | `weighted_alpha` |
| Alpha signal | Outperforming ≥ +2.0 pts · Lagging ≤ −2.0 pts · otherwise In line | Label | `alpha_signal` |
""")

st.header("Data limitations")
st.markdown("""
- **Synthetic data.** Wildcat Capital is a fictional firm; the numbers illustrate the method, not a real business.
- **Market Change is a residual**, not pure market return: it also holds fees, dividends and other cash effects,
  and in 2020–2023 it absorbs clients joining or leaving (2024 had none). 2020 has no prior year, so no split.
- **Timing:** Ending AUM is the Dec 1 snapshot, while net flows run Jan 1 – Dec 31.
- **Suspect returns:** rows with `is_return_suspect = 1` (about 0.1% of AUM, alpha up to +7,134%) are data errors.
  They are excluded from weighted alpha everywhere; the Client Explorer lets you show or hide them.
- **Fee records are incomplete:** in 2024, 6% of client-months have no fee row, so Fee Yield (43.2 bps) is below the
  Effective Fee Rate on billed assets (45.5 bps).
- **Tier is the client's current tier**, and region comes from the advisor on each fact row (as in the Power BI model).
""")

st.header("Managing director summary, 2024")
st.info("**AI-assisted and audited.** Drafted by Claude from the verified 2024 numbers below, then edited by me. "
        "Every number was checked against the metric function and test listed in the audit table.", icon="🤖")
st.markdown("""
Wildcat Capital ended 2024 with **$12.73B** in assets under management, up **19.6%** (+$2.08B) from 2023.
Almost all of that growth came from existing assets: **market change added $2.01B**, about 96% of the increase,
while **net flows added only $77.5M**, an organic growth rate of **0.73%**. New money is concentrated in Retail,
which brought in $44.2M (57% of firm net flows) and grew 9.9% organically, even though it holds about 4% of AUM.
UHNW clients hold three quarters of assets but grew almost entirely through markets (0.1% organic).
Pricing is steady at **45.5 bps** on billed assets. Client portfolios beat their benchmarks by **1.45%** on an
AUM-weighted basis, which is "In line"; only Retail is "Outperforming" (+2.40%). Evidently, the firm needs to focus on converting market performance into new business, particularly from high-net-worth clients.
""")

st.subheader("Audit table")
st.markdown("""
| Number in the summary | Metric function | Checked by |
|---|---|---|
| $12.73B Ending AUM | `ending_aum` | `test_firm_2024_core_kpis`; README reconciliation row 1 |
| +19.6% AUM YoY | `growth_split` → `aum_yoy_pct` | `test_growth_split_2024` |
| $2.01B Market Change | `growth_split` → `market_change` | `test_growth_split_2024`; README reconciliation row 3 |
| $77.5M Net Flows | `net_flows` | `test_firm_2024_core_kpis`; README reconciliation row 2 |
| 0.73% Organic Growth | `growth_split` → `organic_growth` | `test_growth_split_2024` |
| $44.2M Retail net flows, 9.9% organic | `growth_split` (Retail) | `test_segment_retail_tier_2024` |
| 45.5 bps Effective Fee Rate | `effective_fee_rate_bps` | `test_firm_2024_core_kpis` (ICE 13 Checkpoint 2b) |
| 1.45% weighted alpha, "In line"; Retail +2.40% "Outperforming" | `weighted_alpha`, `alpha_signal` | `test_weighted_alpha_excludes_suspect_returns` |
| 96% of growth, 57% of net flows, 4% / 75% of AUM | ratios of the values above | Recomputed from the tested values (HW6 Part C(d)) |
""")
