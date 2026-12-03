# Claude Code review of `hw08/` (Part F.2)

**Run:** Dec 3, 2026, Claude Code in VS Code (Opus 5.5), from the `mis3060-bi-ai` folder.
**Prompt:** the review prompt at the end of `claude/ai_use_log.md` (balances vs flows, caching, empty states, no Streamlit in `metrics.py`, deployment readiness; list problems with file and line numbers; do not rewrite files).
**Note from the reviewer:** Python wasn't on the PATH of its shell, so it reviewed by reading the code and checking the data with shell tools; it did not run `pytest` or the app.

Transcribed from the Claude Code panel. Line numbers refer to the files as they were at review time.

## Summary (reviewer's words, condensed)

No bugs give wrong numbers on the current data. The balance-vs-flow rules hold everywhere checked, and `wildcat/metrics.py` has no Streamlit code. The real problems are one page that bypasses the tested metric code, two untracked deliverables, and a few edge cases on filters.

## What passes

- **Balances vs flows:** `ending_aum` reads only the last month that has AUM (`metrics.py:26-37`). Fees and flows are summed. Both trend charts add AUM across segments within a month, never across months (`growth_overview.py:133`, `advisor_explorer.py:85`). Fee Yield's denominator does add AUM across months (`metrics.py:63`); that is deliberate and correct (fees ÷ total monthly AUM × 12 is the annualized rate).
- **Rates:** organic growth, YoY, fee rate and weighted alpha are all ratios of sums.
- **Caching:** `@st.cache_data` on `get_data` (`app_common.py:15`).
- **Empty tier or region selections:** each page stops with a warning (`growth_overview.py:13`, `advisor_explorer.py:15`, `client_explorer.py:13` and line 28). The About page shows "none".
- **Relative paths:** the data path is built from `__file__` (`data.py:11`); `st.Page` paths resolve against the entry script, so it works when Cloud runs from the repo root.
- **Data committed:** all six CSVs are tracked (largest 17 MB); `main` is in sync with `origin/main`.
- **Theme:** `.streamlit/config.toml` is at the repo root.
- **requirements.txt:** covers every import (streamlit, pandas, plotly, numpy); `streamlit>=1.50` is new enough for `width="stretch"` and `st.navigation`.

## Findings

### Medium
1. **With suspect returns included, the Client Explorer alpha card can show absurd values** (`client_explorer.py:40-41`). The page computes weighted alpha inline instead of calling `m.weighted_alpha`, so the tests never check it. When "Exclude suspect returns" is unticked, suspect rows (alpha up to +7,134%) go into the card, which can then show a huge alpha with an "Outperforming" badge. That contradicts the About page ("excluded from weighted alpha everywhere", `about.py:43`). If every client in view has 0 AUM it divides by zero and shows "nan%" or "inf%". *Suggested fix:* always drop suspect rows from the alpha card (the toggle then only changes the table), or reword the About page.
2. **The screenshots and side-by-side image aren't committed, and the README spells the folder wrong.** `hw08/Screenshots/` and `hw08/design/side_by_side.png` are untracked. The README lists `screenshots/` in lowercase (`README.md:31`) but the folder is `Screenshots/`; GitHub is case-sensitive. `README.md:69` points to `design/side_by_side.png`, which isn't in the repo yet.
3. **The cache copies both tables several times on every click** (`app_common.py:48`). `st.cache_data` returns a fresh copy each time `get_data()` is called; it runs in the entry script, in each page, and again inside `caption()` just to read the region list, so every click copies the ~130k-row client table at least three times. *Suggested fix:* `st.cache_resource`, or pass the region list into `caption()`.

### Low
4. **The Client Explorer AUM slider's maximum changes with the filters** (`client_explorer.py:20-21`). Depending on the Streamlit version, changing filters either resets the range or keeps one that no longer fits. Worth trying once by hand.
5. **An advisor with no fee rows that year gets a misleading flag** (`advisor_explorer.py:27-36`, line 79). The fee rate is NaN, every comparison is false, the flag says "In line" and the metric shows "+nan bps vs firm". Show "n/a" instead.
6. **The empty check comes after the sort** (`advisor_explorer.py:38-39`). An empty scorecard would raise a KeyError in `sort_values` before `require` runs. Unreachable today (line 15), but the order is backwards.
7. **The advisor drill-down filters by name, not ID** (`advisor_explorer.py:66-67`, line 99). Two advisors with the same name would be merged; all 25 names are unique today.
8. **Advisors who lose all their clients during the year look wrong.** `_last_month` reports their last non-zero balance as Ending AUM, not $0 (matches DAX `LASTNONBLANK`, but advisor rows then wouldn't add up to the firm total). Advisors who held nothing in the selected year are skipped (`advisor_explorer.py:23`), so their outflows disappear. 2024 had no departures; earlier years did.
9. **`build_monthly` can drop rows without warning** (`data.py:52`, `data.py:84-88`). `groupby` drops rows with a missing tier; the grid's left merge drops fees or flows whose month or advisor isn't in the grid. The tests catch this today (they compare against known totals); an assertion inside `build_monthly` would catch it for any data.
10. **Small inconsistencies.** `advisor_explorer.py:96` and `client_explorer.py:95` still show the Plotly toolbar (hidden everywhere else). `data.py:3` says `streamlit_app.py` adds the cache; it's `app_common.py`. `growth_overview.py:22` can print a share above 100% ("104% of growth came from existing assets") when net flows are negative.
11. **Deployment hygiene.** Unpinned versions in `requirements.txt` (a future major release could break the live app). Python version isn't stated anywhere (set in Cloud's advanced settings; note it in the README). Two identical theme files can drift apart. The root `.gitignore` ignores `*.csv` and its `!hw*/*.csv` exception doesn't reach `hw08/data/wildcat/`; the data is tracked only because it was force-added.

### Tests (`tests/test_metrics.py`)
- Empty-filter handling is untested (checked by hand only); a `streamlit.testing.v1.AppTest` with `tiers=[]` would cover it.
- No edge-case tests for an empty slice (`ending_aum` → NaN), `_div` with a zero denominator, or `alpha_signal` at exactly ±0.02.
- The ratio tolerance `RATIO = 1e-4` (line 14) is loose: about 0.7% of the 2024 alpha value. The 1.45%-vs-1.67% check still passes, but a tighter tolerance would make the ratio tests meaningful.

**Reviewer's priority:** #2 (commit the screenshots, fix the folder name) and #1 (alpha card vs the About page) before submitting.
