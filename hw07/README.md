# HW7: Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard

**Business question:** Where did 2024 AUM growth come from, markets or new money, and which client segments and regions drove it?

**Answer in one line:** AUM grew 19.6% (+$2.08B) in 2024. About 96% of that ($2.01B) was market change, and net new money added only $78M (0.73% organic growth), mostly from Retail clients.

## Structure

```
hw07/
├── README.md                        this file (how to run, Claude Code findings, extract check, filter audit)
├── design_plan.md                   Part A: audience, wireframes, visual choices, interactions, prototypes, formatting measure
├── executive_summary.md             Part F
├── design/
│   ├── wireframe_page1.png, wireframe_page2.png
│   └── prototypes/                  4 Claude prototypes of the flows-vs-market split (options A-D)
├── scripts/
│   ├── 00_make_extract.py           builds data/growth_extract.csv with pandas
│   └── 01_reconcile_kpis.py         reconciles the dashboard KPIs to pandas and runs the extract check
├── data/
│   ├── growth_extract.csv           75 rows: year x client tier x region
│   └── README.md                    balance vs flow label for each column, plus caveats
├── dashboard/
│   ├── hw07.pbix                    the report (Page 1: Growth Drivers, Page 2: Segment Detail)
│   ├── page1.png                    Page 1 with the year slicer on 2024
│   └── page2.png                    Page 2 after drilling through on UHNW
├── reports/
│   ├── powerbi_values.csv           37 values read from Power BI in DAX query view
│   ├── powerbi_values_query.dax     the DAX query used to read them
│   ├── kpi_reconciliation.csv       Power BI vs pandas, same columns and tolerance as Assignment 6
│   └── extract_check.csv            extract vs reconciliation, by tier and by region
└── claude/
    ├── claude_code_review_extract.md    raw Claude Code review of 00_make_extract.py
    ├── claude_code_review_reconcile.md  raw Claude Code review of 01_reconcile_kpis.py
    ├── design_critique.md               Part E
    └── before.png, after.png
```

## How to run

From the repo root, in the `MIS3060` conda environment:

```
conda activate MIS3060
python hw07\scripts\00_make_extract.py
python hw07\scripts\01_reconcile_kpis.py
```

Both scripts read the Clean CSVs in `hw05/data`, the same source files as the Assignment 6 script. `01_reconcile_kpis.py` also reads `reports/powerbi_values.csv`. It exits with an error if any KPI or extract row fails to match.

**Current result:** 37 of 37 KPIs match, and the extract check passes 16 of 16 rows.

## Claude Code review findings

### `scripts/00_make_extract.py`

Raw output is in `claude/claude_code_review_extract.md`. Claude Code found no bug that changes any current number: its own run matched all 75 rows. Its findings, and what I did about each:

| # | Finding | Severity | Decision |
|---|---|---|---|
| 1 | For 2020–2023, `market_change` also absorbs clients joining (opening balance, no Deposit row) and leaving (no Withdrawal row) | High (meaning) | **Changed:** added the caveat to `data/README.md`. 2024 has no new or departed clients, so the 2024 split is clean. |
| 2 | Timing: `ending_aum` is the Dec 1 snapshot, but `net_flows` covers Jan 1 to Dec 31 | Medium | **Changed:** documented in `data/README.md` and the script docstring. The Power BI measures work the same way, so they agree. |
| 3 | A group whose last snapshot isn't the firm's December snapshot only triggered a warning | Medium | **Changed:** the script now stops with an error. |
| 4 | Blank handling differs from DAX in cases the current data doesn't hit | Medium | Not changed; noted. No group is missing flows or emptied out. |
| 5 | Data outside the grid could be dropped silently | Low–Medium | **Changed:** the script now checks that the extract's `net_flows` total equals every Deposit − Withdrawal row. |
| 6 | Text matching is case-sensitive, stricter than DAX | Low | Not changed; the data is clean. |
| 7 | 516 post-departure deposit/withdrawal rows are included | Low | Not changed: this matches the Power BI `Net Flows` measure, which doesn't filter them either. |
| 8 | Nits: 2-decimal rounding, no `__main__` guard, strict date format | Nit | Not changed. |

The output CSV was byte-for-byte identical before and after the changes.

### `scripts/01_reconcile_kpis.py`

*To be completed after the Claude Code review: paste the raw output into `claude/claude_code_review_reconcile.md` and summarize the findings and my decisions here.*

## Extract check (Part D.3)

I summed the 2024 rows of `data/growth_extract.csv` to each client tier and each region and compared them with the tier and region rows of `reports/kpi_reconciliation.csv`. That covers Net Flows and Market Change for 3 tiers and 5 regions, 16 comparisons in all.

**Result:** 16 of 16 match, with a difference of $0.00 for each. The detail is in `reports/extract_check.csv`. The 2024 extract also adds up to the firm-level cards:

| | Ending AUM | Ending AUM LY | Net Flows | Market Change |
|---|---:|---:|---:|---:|
| Sum of 2024 extract rows | $12,729,572,078.86 | $10,644,971,737.00 | $77,513,055.26 | $2,007,087,286.60 |

## Filter audit (Part D.4)

Checked in the saved report definition and in the Power BI filter pane.

**Report level:** no report-level ("Filters on all pages") filters.

**Page 1: Growth Drivers**

| Item | Setting | Can it change a number silently? |
|---|---|---|
| Page-level filters | None | — |
| Visual-level filters | None on any visual (fields appear in the filter pane as "is (All)", which is not a filter) | — |
| Slicer `dim_date[year]` | Single select, saved on **2024** | No. The slicer is visible, and every title and caveat names the year. |
| Slicer `dim_client[risk_profile]` | Default **All** | No. Visible on the page. If a profile is selected, every number reflects only those clients, and the Page 2 subtitle says "(risk profile filter applied)". |
| Edited interaction: tier chart → region chart | **Filter** (instead of the default highlight) | No. Clicking a tier bar visibly selects it, and the region chart redraws for that tier. |
| Edited interaction: region chart → tier chart | **Filter** | No. Same as above. |
| Default interactions | Clicking a tier or region bar also cross-filters the cards, the waterfall and the title | No. This is standard Power BI behavior, the selection is visible, and it clears with a second click. |
| Waterfall | Uses the disconnected `Growth Component` helper table (2 rows) and the `Growth Split` SWITCH measure | No. The helper table has no relationships, so it filters nothing. The waterfall total equals Ending AUM − Ending AUM LY. |

**Page 2: Segment Detail**

| Item | Setting | Can it change a number silently? |
|---|---|---|
| Drill-through filter | `dim_client[client_tier]`, set by the drill from Page 1 (saved state: UHNW) | No. The subtitle names the tier and the year. |
| Keep all filters | **On** | No. The year and risk-profile selections from Page 1 carry over, as intended, and the subtitle shows them. |
| Page-level / visual-level filters | None | — |
| Top 10 table | Not a Top N filter. The `Client AUM Rank` measure ranks clients by AUM on the segment's last snapshot date; the table columns use `Top 10 …` measures that are blank outside ranks 1–10, so other rows drop out. | No. The table title states the top-10 share (8.1% for UHNW), which reconciles to `Top 10 Client Share`. A bug where blank ranks counted as ≤ 10 was found and fixed before submission. |
| Back button | Returns to Page 1 | — |

**Conclusion:** no filter or edited interaction changes a number without the change being visible on the page.

## Model changes from ICE12

- **`AUM-Weighted Alpha`:** ICE12's version averaged year-to-date alpha across every monthly snapshot. I replaced it with the Assignment 6 version, which reads only the last snapshot and excludes suspect returns.
- **`Market Change`:** the assignment's formula, guarded so it is blank when `Ending AUM LY` is blank. Without the guard it shows $8.08B for 2020.
- **Measures added:**
  - helper measures for the waterfall, the dynamic titles and the dynamic alt text
  - the Page 2 top-10 ranking measures

  All are in the `_Measures` table.

## AI use

- **Claude (chat and computer use):**
  - planned the work
  - entered the measure definitions in Power BI Desktop
  - drafted `00_make_extract.py`, `01_reconcile_kpis.py`, the data README, the prototypes, the wireframes and the design plan
  - generated the report pages

  I reviewed and approved the design choices.
- **Claude Code (desktop app, Code mode):** reviewed both scripts.
- **Verification:** every number shown on the dashboard was checked against independent pandas calculations (`reports/kpi_reconciliation.csv`).
