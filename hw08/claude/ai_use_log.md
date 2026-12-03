# AI Use Log: HW8

**How I used Claude on this assignment:** I gave Claude (Claude app, with access to my `mis3060-bi-ai` folder) the assignment, my Assignment 6 and 7 files, and the ICE 13 handout and starter code. Claude wrote most of the code and the first drafts of `spec.md`, `README.md` and the About-page summary. I made the decisions listed below, ran the tests and the app on my laptop, pushed to GitHub, deployed the app on Streamlit Community Cloud, took the screenshots, and decided fix / won't fix for each Claude Code finding. A separate Claude Code session reviewed the finished folder (Part F.2).

## Prompt 1: Plan and scope

- **Prompt (summary):** Shared the HW8 instructions and asked how long the assignment should take. Then asked Claude to complete the build on my computer, working from my existing course files.
- **What I used:** the time breakdown by part, and the warning that the repo `.gitignore` excludes `*.csv`, so the data files must be force-added (`git add -f`) or the deployed app fails with `FileNotFoundError`.
- **What I changed:** I chose to have Claude build the app on my laptop rather than step by step, approved each file being written into my repo, and ran the package install, the tests, the local app and every `git push` myself.

## Prompt 2: Data layer and metrics module (Part B)

- **Prompt (summary):** Build `wildcat/data.py` and `wildcat/metrics.py` from my Assignment 6 measure definitions (`hw06/powerbi/measures.md`) and Assignment 7 reconciliation script, following the ICE 13 business rules (AUM is a balance, flows are summed, rates recomputed from sums, Net Flows = Deposits − Withdrawals, 2020 has no prior year).
- **What I used:** both modules and `tests/test_metrics.py`. All 2024 values matched my Assignment 6/7 verified numbers to the cent, and the ICE 13 Checkpoints 2b, 5 and 6 (e.g., HNW 65.0 bps, Northeast $4.53B, top advisor Jeffery Wagner $3.18M / 42.1 bps).
- **What I changed:** no code changes from me. I ran `pytest -q` on my laptop: 10 passed at first, 13 passed after the review fixes.
- **Error Claude made, caught by a check:** Claude's first version of `build_monthly()` named the columns `aum`, `aum_basis` and `advisor_name`, which did not match the ICE 13 monthly table (`ending_aum`, `fee_basis`, `advisor`) that the assignment says to extend. Comparing the output with the ICE 13 handout's column list (Checkpoint 2a) caught it; the columns were renamed and the tests re-run (10/10 pass).

## Prompt 3: Pages from my Power BI screenshots (screenshot-to-page, as in ICE 13 Task 7)

- **Prompt (summary):** Using `design/powerbi_page1_growth_drivers.png` and `design/powerbi_page2_segment_detail.png`, rebuild Page 1 as the Growth Overview and extend Page 2 into the Advisor Explorer. Keep the same titles, order and colors (grey net flows, orange market change). Every number comes from `wildcat/metrics.py`; list anything Streamlit can't reproduce.
- **What I used:** the four pages and the Power BI → Streamlit map in `spec.md` §2 (waterfall as floating bars to keep the colors; drill-through replaced by the sidebar tier filter; risk profile slicer moved to the Client Explorer).
- **What I changed:** I deployed the app, took the page screenshots from the live app at the 2024 default filters, and checked that the cards match my Power BI Page 1 ($12.73B, $77.5M, $2.01B, 0.73%; see `design/side_by_side.png`). The layout fixes below came from Claude's checks of the running app.
- **Errors Claude made, caught when the app ran locally (2024 default filters):**
  1. **Axis labels:** the first version used Plotly's SI tick format, so the AUM axes read "$2G" instead of "$2B". Fixed with a `money_axis()` helper that labels ticks with the same $K/$M/$B rule as `money()`.
  2. **Sign before the dollar sign:** the advisor scorecard showed negative net flows as "$-0.3M", breaking the `money()` rule (sign first). Changed the column to "Net flows ($M)" with a signed number format (−0.3).
  3. **Flag that never fires:** the fee-rate flag used a ±5 bps threshold, so the scorecard said "0 of 25 advisors charge 5+ bps below" the firm. The 2024 gaps run from −3.4 to +8.2 bps, so the threshold is now ±2 bps (2 advisors below, 6 above in 2024).
  Also checked in the running app: the KPI cards match Checkpoint 3 / Assignment 6 ($12.73B, +19.6%, $77.5M, $2.01B, 0.73%); clearing every tier shows the warning instead of a traceback; 2020 shows n/a and a note instead of a split.

## Prompt 4: Audited summary for the managing director (Part F.3)

- **Prompt (summary):** Using only these verified 2024 numbers (Ending AUM $12.73B, +19.6%; Market Change $2.01B; Net Flows $77.5M; Organic Growth 0.73%; Retail net flows $44.2M and 9.9% organic; Effective Fee Rate 45.5 bps; weighted alpha 1.45% In line, Retail +2.40% Outperforming), write a 120–150-word summary for the managing director.
- **What I used:** the draft on the About page, with an audit table tracing each number to its metric function and test.
- **What I changed:** I kept the numbers, which trace to the tests and reconciliation rows in the audit table on the About page. Reworeded a lot, especially the important closing recommendation in my own words

## Prompt 5: Claude Code review of `hw08/` (Part F.2)

- **Prompt:**
  > Review the hw08 folder: streamlit_app.py, app_common.py, app_pages/, wildcat/ and tests/. Check correctness of balances vs flows (AUM never summed across months, rates recomputed from sums), that loading is cached, that every page handles empty filter selections, that wildcat/metrics.py has no Streamlit code, and deployment readiness (relative paths, requirements.txt complete, data files committed, theme at the repo root). List problems with file and line numbers and explain each in plain English. Do not rewrite the files.
- **Result:** no wrong numbers on the current data; 11 findings plus test gaps. Full text in `claude/claude_code_review.md`.
- **What I decided:** fix #1, #2, #3 (part), #5, #6, #10, #11 (part) and the test gaps; won't fix #4 (tested by hand, no error), #7 and #8 (match this data and the Assignment 6 DAX rule; listed as limitations), #9 (the totals tests already catch dropped rows). Decisions and reasons are in the README table. Claude (Claude app) made the code changes; I re-ran `pytest` (13 passed) and checked the app.
- **Error Claude made, caught by the review:** the Client Explorer alpha card was computed inline instead of through the tested metrics module, so unticking "exclude suspect returns" let suspect rows into it (1.67% instead of the verified 1.45%), contradicting the About page. Fixed with `metrics.client_weighted_alpha()` and a new test.
