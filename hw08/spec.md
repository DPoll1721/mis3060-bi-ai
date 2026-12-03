# HW8 App Spec: Wildcat Capital Insights

The managing director's request: *"Give us one app where we can see how the firm, each advisor and each client is doing, and trust the numbers."*

The design spec is my Assignment 7 Power BI report (`design/powerbi_page1_growth_drivers.png`, `design/powerbi_page2_segment_detail.png`). The numbers must match my Assignment 6 verified values (`hw06/reports/measure_reconciliation.csv`) and the Assignment 7 report (`hw07/reports/kpi_reconciliation.csv`).

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| Growth Overview | Managing director, leadership team | Where did this year's AUM growth come from: new money or markets, and in which tiers and regions? |
| Advisor Explorer | Regional managers, the managing director | Which advisors hold the book and how do they compare with the firm (AUM, clients, pricing)? |
| Client Explorer | Advisors, client-service staff | Which clients are beating their benchmark, and how is one specific client doing? |
| About | Anyone checking the numbers | What does each KPI mean, what are the data limits, and how was each number verified? |

## 2. Design from Power BI

### Assignment 7 Page 1: Growth Drivers → **Growth Overview**

| Power BI visual | Streamlit element | Add / change |
|---|---|---|
| Dynamic insight title ("96% of 2024 AUM growth came from existing assets…") | `st.title` computed from `growth_split()` | Same text pattern; handles 2020 and negative years |
| Year slicer | Sidebar `selectbox` (shared, `key="year"`) | Now applies to every page |
| Client risk profile slicer | Moved to the Client Explorer sidebar (`multiselect`) | **Change:** risk profile is a client attribute and is not in the monthly table's grain (month × tier × advisor); it belongs with the client-level page |
| — | Sidebar `multiselect` for client tier and region | **Add:** in Power BI these came from cross-filtering the bar charts |
| 4 cards: Ending AUM (+YoY), Net flows, Market change, Organic growth rate | 4 × `st.metric` in `st.columns(4)`; YoY as the delta | Same KPIs |
| Waterfall: Net flows → Market change → Total | Plotly floating bars (`go.Bar` with `base`) | **Change:** `go.Waterfall` colors only by increase/decrease/total, so floating bars keep the Power BI colors (grey flows, orange market, dark total) |
| 100% stacked bar by client tier | Plotly 100% stacked horizontal bar, sorted | Falls back to dollars if a part is negative (a share can't be negative) |
| Stacked bar by region ($) | Plotly stacked horizontal bar ($), sorted largest on top, from $0 | Same |
| — | AUM trend line (all years, selected year highlighted), y-axis from $0 | **Add** (from ICE 13) |
| Market Change caveat text box | `st.caption` | Same text |
| Cross-filter between the tier and region charts | Sidebar tier / region filters | **Change:** Streamlit charts don't cross-filter; the sidebar does the same job visibly |

### Assignment 7 Page 2: Segment Detail (drill-through on a tier) → **Advisor Explorer** (+ the sidebar tier filter)

| Power BI visual | Streamlit element | Add / change |
|---|---|---|
| Drill-through on a tier, back button | Sidebar tier filter + `st.navigation` | **Change:** no drill-through in Streamlit; choosing one tier in the sidebar gives the same segment view on every page |
| Cards: Ending AUM, Ending clients, Avg AUM per client, Fee yield, AUM-weighted alpha | `st.metric` cards in the advisor drill-down (Ending AUM + YoY, clients, net flows, fee rate vs firm, weighted alpha + signal) | Same measures, now per advisor |
| AUM line chart for the segment | Plotly line for the selected advisor, from $0 | Same |
| Top 10 clients table (rank, name, AUM, AUM YoY %, alpha) | `st.dataframe` with `st.column_config` | Same columns, plus tier and risk profile |
| — | Advisor scorecard for all advisors: Ending AUM, YoY, clients, net flows, fee rate, **gap vs firm** and a flag | **Add** |
| — | `selectbox` to drill into one advisor | **Add** |

### New pages (beyond Power BI)

| Page | Elements |
|---|---|
| Client Explorer | Page filters (risk profile, AUM range slider, exclude suspect returns); client list (`st.dataframe` + `st.column_config`); CSV `st.download_button`; client detail: return vs benchmark line and 4 cards |
| About | KPI definitions table, data limitations, AI-assisted summary with audit table |

**Also added beyond Power BI:** `pytest` tests on the metric functions (`tests/test_metrics.py`), a CSV download, a public URL.

## 3. Data plan

| Page | Table | Grain |
|---|---|---|
| Growth Overview | `build_monthly()` | month × client tier × advisor (4,500 rows) |
| Advisor Explorer | `build_monthly()` for the scorecard, KPIs and trend; `client_snapshots()` for the top 10 clients | monthly table; client × month |
| Client Explorer | `client_snapshots()` | client × month (129,547 rows) |
| About | none (static text) | — |

| Measure | Type | Rule |
|---|---|---|
| Ending AUM, Ending AUM LY, Ending clients | **Balance** | Last month in the selection; summed across clients/tiers/advisors within that month, never across months |
| AUM-weighted alpha | **Balance-weighted** | `alpha_num ÷ alpha_den` at the last month, suspect returns excluded |
| Client AUM, return YTD, alpha YTD (Client Explorer) | **Balance / YTD** | Read at the last month of the year, never summed or averaged over months |
| Net Flows, Total Fees, fee basis | **Flow** | Summed over the months in the selection |
| Market Change | **Flow (residual)** | (Ending AUM − Ending AUM LY) − Net Flows |
| Organic Growth, AUM YoY %, Effective Fee Rate, Fee Yield, gap vs firm | **Rate** | Recomputed from the sums above, never averaged |

## 4. Shared state

| Filter | Where | Stored as | Applies to |
|---|---|---|---|
| Year | Sidebar, drawn in `streamlit_app.py` | `st.session_state["year"]` | Every page |
| Client tier | Sidebar, drawn in `streamlit_app.py` | `st.session_state["tiers"]` | Every page |
| Region | Sidebar, drawn in `streamlit_app.py` | `st.session_state["regions"]` | Every page |
| Advisor to drill into | Advisor Explorer | `key="advisor_pick"` | Advisor Explorer only |
| Risk profile, AUM range, exclude suspect returns | Client Explorer sidebar section | `key="ce_risk"`, `"ce_aum"`, `"ce_suspect"` | Client Explorer only |
| Client to show in detail | Client Explorer | `key="ce_client"` | Client Explorer only |

Because the shared widgets are drawn in the entry script, which runs on every page, their `key=` values persist when you switch pages. Every page shows a caption with the active filters, and an empty selection shows `st.warning` + `st.stop()`.
