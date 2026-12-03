# HW8: Wildcat Capital Insights (multi-page Streamlit app)

**Live app:** https://wildcat-insights-dpollock.streamlit.app/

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
├── tests/test_metrics.py 13 pytest tests against the Assignment 6 / ICE 13 values, plus edge cases
├── conftest.py           empty: lets pytest import wildcat
├── data/wildcat/         the six Clean CSVs
├── design/               Assignment 7 page screenshots, side_by_side.png (map is in spec.md §2)
├── screenshots/          each app page at the 2024 default filters (long pages in two parts)
├── spec.md               Part A
└── claude/              ai_use_log.md (Part F), claude_code_review.md (full review)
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
.............                                                    [100%]
13 passed in 7.10s
```

## Reconciliation (2024, all tiers, all regions)

| On-screen number (Growth Overview) | App | Assignment 6 verified value | Assignment 7 Power BI card |
|---|---:|---:|---:|
| Ending AUM | $12.73B | $12,729,572,078.86 | $12.73bn |
| Net Flows | $77.5M | $77,513,055.26 | $77.5M |
| Market Change | $2.01B | $2,007,087,286.60 | $2.01bn |

Sources: `hw06/reports/measure_reconciliation.csv`, `hw07/reports/kpi_reconciliation.csv`. The same values are asserted in `tests/test_metrics.py`. `design/side_by_side.png` shows Power BI Page 1 next to the Growth Overview page.

## Claude Code review

Claude Code (in VS Code) reviewed the whole `hw08/` folder for balances vs flows, caching, empty states, Streamlit-free metrics and deployment readiness. Verdict: no finding gives a wrong number on the current data. Full review: `claude/claude_code_review.md`.

| # | Finding | Decision |
|---|---|---|
| 1 | Client Explorer alpha card computed inline; with "exclude suspect returns" unticked, suspect rows (alpha up to +7,134%) entered the card (1.67% instead of 1.45%), contradicting the About page | **Fixed:** new `metrics.client_weighted_alpha()` always drops suspect rows; the toggle now changes only the client list. Covered by `test_client_alpha_card_excludes_suspect_returns` |
| 2 | Screenshots and `side_by_side.png` not committed; folder named `Screenshots/` while the README says `screenshots/` (GitHub is case-sensitive) | **Fixed:** folder renamed to `screenshots/`; images committed |
| 3 | `caption()` called the cached loader just to read the region list, copying the 130k-row table on every click | **Fixed (part):** the region list is stored in session state when the sidebar is drawn. **Won't fix** `cache_data` → `cache_resource`: the copy protects the cached tables from accidental changes, and the app is fast enough |
| 4 | AUM slider range can go stale when filters change | **Won't fix:** tested in the running app (UHNW removed and re-added); the slider resets to the new range, no error |
| 5 | Advisor with no fee rows: NaN fee rate showed "In line" and "+nan bps vs firm" | **Fixed:** flag and delta show "n/a" |
| 6 | Empty-scorecard check ran after the sort | **Fixed:** check first, then sort |
| 7 | Advisor drill-down filters by name, not ID | **Won't fix:** all 25 names are unique; listed under Known limitations |
| 8 | Advisors who lose all clients keep their last non-zero balance as Ending AUM | **Won't fix:** same rule as the Assignment 6 DAX measure (`LASTNONBLANK`), which the app must match; 2024 has no departures; listed under Known limitations |
| 9 | `build_monthly` could silently drop rows (missing tier, fees outside the grid) | **Won't fix:** the tests compare firm and segment totals to the verified values to the cent, so dropped rows would fail them |
| 10 | Plotly toolbar still on two pages; wrong docstring in `data.py`; title could say ">100% of growth" when net flows are negative | **Fixed** all three |
| 11 | Unpinned versions; Python version not stated; root `.gitignore` doesn't cover `hw08/data/`; two theme files | **Fixed:** upper bounds added (`streamlit>=1.50,<2`, etc.) and Python 3.12 noted below. **Won't fix** `.gitignore` (the CSVs are force-added and tracked) and the two theme files (the assignment requires both copies) |
| Tests | No edge-case tests; ratio tolerance 1e-4 too loose | **Fixed:** added empty-slice, zero-denominator and alpha-threshold tests; tolerance tightened to 1e-9 (all pass) |

## Deployment notes

- Deployed on Streamlit Community Cloud, main file `hw08/streamlit_app.py`, **Python 3.12** (set in Advanced settings).
- The theme is in `hw08/.streamlit/config.toml` and copied to the repo root (`.streamlit/config.toml`), because Community Cloud reads it only from the root.
- The repo `.gitignore` ignores `*.csv`, so the data files were added with `git add -f hw08/data/wildcat/*.csv`.
- All paths are built from the code file's location (`Path(__file__)`), never absolute.

## Known limitations

- Synthetic data (Wildcat Capital is fictional).
- Market Change is a residual: it includes fees, dividends and other cash effects, and in 2020–2023 clients joining or leaving. 2020 has no prior year, so no growth split.
- Ending AUM is the Dec 1 snapshot while flows run to Dec 31.
- Suspect returns are always excluded from weighted alpha; the Client Explorer list hides them by default (2,177 of 2,325 clients shown for 2024).
- The advisor drill-down selects by name (all 25 names are unique in this data).
- An advisor whose book empties mid-year keeps their last non-zero balance as Ending AUM (same rule as the Assignment 6 DAX measure).
- Fee records are missing for 6% of 2024 client-months, so Fee Yield (43.2 bps) sits below the Effective Fee Rate (45.5 bps).
- Streamlit charts don't cross-filter like Power BI; the sidebar filters do that job.
- The app sleeps on Community Cloud after inactivity and takes a moment to wake.
