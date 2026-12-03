# HW8: Wildcat Capital Insights (multi-page Streamlit app)

**Live app:** `TODO: paste the Streamlit Community Cloud URL here after deploying`

My Assignment 7 Power BI report rebuilt as a multi-page Streamlit app on the Wildcat Capital Clean data, with advisor and client drill-downs, the KPI logic in a tested Python module, and a public deployment.

## Pages

| Page | What it answers | Assignment 7 page |
|---|---|---|
| **Growth Overview** | Where did this year's AUM growth come from: new money or markets? KPI cards, flows-vs-market chart, split by tier and by region, AUM trend | Rebuilds Page 1, *Growth Drivers* |
| **Advisor Explorer** | Which advisors hold the book, and who prices below the firm? Scorecard for all 25 advisors (gap vs firm + flag), drill into one advisor: KPIs, trend, top 10 clients | Extends Page 2, *Segment Detail* (tier drill-through → sidebar tier filter + advisor drill) |
| **Client Explorer** | Which clients beat their benchmark, and how did one client do? Risk/AUM/suspect filters, client list with CSV download, return vs benchmark detail | New |
| **About** | KPI definitions, data limitations, AI-assisted and audited summary | New |

The sidebar filters (Year, Client tier, Region) apply to every page and persist when you switch pages. Every page shows a caption with the active filters.

## Structure

```
hw08/
├── streamlit_app.py      entry point: page config, cached data, shared sidebar, st.navigation
├── app_common.py         Streamlit helpers shared by the pages (cache, filters, caption, empty state)
├── app_pages/            growth_overview.py, advisor_explorer.py, client_explorer.py, about.py
├── wildcat/data.py       load_tables(), build_monthly(), client_snapshots(): pandas only
├── wildcat/metrics.py    KPI functions: no Streamlit code
├── tests/test_metrics.py 10 pytest tests against the Assignment 6 / ICE 13 values
├── conftest.py           empty: lets pytest import wildcat
├── data/wildcat/         the six Clean CSVs
├── design/               Assignment 7 page screenshots, side-by-side image (map is in spec.md §2)
├── screenshots/          one screenshot per app page, 2024 default filters
├── spec.md               Part A
└── claude/ai_use_log.md  Part F
```

## Run locally and test

From the repo folder, in the `MIS3060` conda environment:

```
conda activate MIS3060
cd C:\MIS3060\mis3060-bi-ai\hw08
pip install -r requirements.txt
pip install pytest
streamlit run streamlit_app.py
```

Tests (run from `hw08/`):

```
pytest -q
```

Output:

```
..........                                                       [100%]
10 passed in 4.58s
```

## Reconciliation (2024, all tiers, all regions)

| On-screen number (Growth Overview) | App | Assignment 6 verified value | Assignment 7 Power BI card |
|---|---:|---:|---:|
| Ending AUM | $12.73B | $12,729,572,078.86 | $12.73bn |
| Net Flows | $77.5M | $77,513,055.26 | $77.5M |
| Market Change | $2.01B | $2,007,087,286.60 | $2.01bn |

Sources: `hw06/reports/measure_reconciliation.csv`, `hw07/reports/kpi_reconciliation.csv`. The same values are asserted in `tests/test_metrics.py`. `design/side_by_side.png` shows Power BI Page 1 next to the Growth Overview page.

## Claude Code review

`TODO: findings from the Claude Code review of hw08/, each with fix / won't fix + reason (at least three).`

| # | Finding | Decision |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |

## Deployment notes

- Deployed on Streamlit Community Cloud, main file `hw08/streamlit_app.py`.
- The theme is in `hw08/.streamlit/config.toml` and copied to the repo root (`.streamlit/config.toml`), because Community Cloud reads it only from the root.
- The repo `.gitignore` ignores `*.csv`, so the data files were added with `git add -f hw08/data/wildcat/*.csv`.
- All paths are built from the code file's location (`Path(__file__)`), never absolute.

## Known limitations

- Synthetic data (Wildcat Capital is fictional).
- Market Change is a residual: it includes fees, dividends and other cash effects, and in 2020–2023 clients joining or leaving. 2020 has no prior year, so no growth split.
- Ending AUM is the Dec 1 snapshot while flows run to Dec 31.
- Suspect returns are excluded from weighted alpha; the Client Explorer excludes them by default (2,177 of 2,325 clients shown for 2024).
- Fee records are missing for 6% of 2024 client-months, so Fee Yield (43.2 bps) sits below the Effective Fee Rate (45.5 bps).
- Streamlit charts don't cross-filter like Power BI; the sidebar filters do that job.
- The app sleeps on Community Cloud after inactivity and takes a moment to wake.
