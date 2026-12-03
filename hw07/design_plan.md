# HW7 Design Plan: Where Did 2024 Growth Come From?

> AI-use note: Claude recommended the visual choices and layout below. I reviewed and accepted them, and the reasoning is recorded here.

## 1. Audience and question

- **Audience:** Wildcat Capital's managing director, a senior reader who needs the headline first and the detail only on demand.
- **Question:** Where did 2024 AUM growth come from, markets or new money, and which client segments and regions drove it?
- **10-second conclusion:** AUM grew 19.6% (+$2.08B) in 2024. About 96% of that ($2.01B) was market change, and net new money added only $78M (0.73% organic growth). The new money that did come in came mostly from Retail clients.

## 2. Wireframes

Saved in `design/`. Every visual is labeled with its fields or measures and the question it answers.

| Page | File |
|---|---|
| Page 1: Growth Drivers | `design/wireframe_page1.png` |
| Page 2: Segment Detail (drill-through) | `design/wireframe_page2.png` |

![Page 1 wireframe](design/wireframe_page1.png)
![Page 2 wireframe](design/wireframe_page2.png)

## 3. Visual choices (Week 11 framework)

### Page 1: Growth Drivers

| # | Visual | Data types | Measures | Analysis type | Why this visual |
|---|---|---|---|---|---|
| 4–7 | KPI cards: Ending AUM (reference label: AUM YoY %), Net Flows, Market Change, Organic Growth Rate | Single values | 1 each (2 on the Ending AUM card) | Headline / status | One number each is the fastest read. The AUM YoY % reference label gives the comparison without a second visual. |
| 8 | Waterfall: firm-level split (Net flows → Market change → Total) | 1 categorical (growth component) + 1 numeric | 1 (a SWITCH measure over a 2-row helper table) | Change / decomposition | Built to show how parts add up to a total change. Starting at 0 rather than at the $10.6B opening balance keeps the $78M net-flows bar visible (about 4% of the total bar). |
| 9 | 100% stacked bar: split by client tier | 1 categorical (3 tiers) + 2 numeric | 2 (Net Flows, Market Change) | Part-to-whole across categories | The tier insight is the *mix*: Retail got about 52% of its growth from flows, UHNW about 0.5%. A dollar chart hides that because UHNW is about 76% of AUM. The tooltip restores the dollar values. |
| 10 | Stacked bar ($): split by region, sorted descending | 1 categorical (5 regions) + 2 numeric | 2 (Net Flows, Market Change) | Comparison + part-to-whole | Regional flow shares barely differ (2.7–4.4%), so a 100% chart would show five nearly identical bars. Dollars show *where* growth happened. |
| 1 | Dynamic insight title (text measure) | Text | 1 | Headline | States the conclusion and updates with the year slicer. This is the Claude-assisted formatting measure (section 6). |
| 11 | Text box: Market Change caveat | Text | — | Context | Required. Market Change is a residual, not pure market return. |

**Principles applied:**
- **One accent color:** orange for Market Change, neutral gray for Net Flows, the same on every chart.
- **Bars start at zero.** The waterfall's floating segment is the standard exception for a decomposition.
- **Sorted bars:** tier by flow share, region by total growth.
- **Readable colors:** the blue/orange and gray/orange pairs are colorblind-safe, and data labels mean color is never the only cue.
- **Insight titles on every chart**, not just field names.

### Page 2: Segment Detail

| # | Visual | Data types | Measures | Analysis type | Why |
|---|---|---|---|---|---|
| 3–7 | Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha (reference label: Alpha Signal) | Single values | 1 each | Status | Segment profile at a glance |
| 8 | Line chart: Ending AUM by month | Date + numeric | 1 | Trend over time | A line is the standard form for change over time |
| 9 | Table: top 10 clients by Ending AUM, with conditional formatting | Categorical + several numeric | 3 | Ranking / lookup | Exact values for named clients; data bars give a quick sense of size |
| 2 | Dynamic subtitle (SELECTEDVALUE) | Text | 1 | Context | Names the segment and year after a drill-through |

## 4. Interaction plan

- **Slicers:**
  - `dim_date[year]`: dropdown, single select, saved with **2024** selected.
  - `dim_client[risk_profile]`: dropdown, multi-select, default All. A dimension that isn't charted on the page, so it can't conflict with the tier or region charts.
- **Edited interactions:** clicking a bar in the tier chart (9) **filters** the region chart (10) instead of highlighting it, and vice versa. A 100% stacked bar can't show a partial highlight clearly. The cards and the waterfall keep the default cross-filter.
- **Drill-through:** Page 2 drills through on `dim_client[client_tier]` with **Keep all filters = On**, so the year and risk-profile selections carry over. To use it, right-click a tier bar and choose **Drill through → Segment Detail**. The back button returns to Page 1.
- **Tooltip:** tier and region bars show Net Flows ($), Market Change ($) and Organic Growth Rate.

## 5. Prototyping with Claude

`scripts/00_make_extract.py` builds `data/growth_extract.csv` (75 rows: year × tier × region). Claude drafted the script, and Claude Code reviewed it. The findings and my changes are in `README.md`. I gave Claude the CSV and its data README and asked for at least three Power BI–compatible visuals for the flows-vs-market split. The four options are in `design/prototypes/`:

| Option | Visual | Strength | Weakness |
|---|---|---|---|
| A | Waterfall from the 2023 balance to the 2024 balance | Tells the start-to-end story | At a $10B scale, the $78M net-flows bar is invisible |
| B | Stacked bar ($) by tier | Shows true size; UHNW dominates | Net flows are invisible for every tier except Retail |
| C | 100% stacked bar by region | Flow share is readable for each region | All regions look alike (2.7–4.4%); size is hidden |
| D | 100% stacked bar by tier | Makes the key insight obvious: Retail 52% vs UHNW 0.5% | Hides that UHNW is most of the money |

**Decision:**
- **Firm level:** a modified Option A. The waterfall starts at 0 and shows only the two components plus the total growth bar.
- **By tier:** Option D.
- **By region:** Option B's stacked-$ form applied to region. That chart was not one of Claude's four prototypes (B was by tier only), so it is my adaptation.

Each split uses the form that makes its own insight readable. This is the mix for tier and the size for region.

**What Claude got wrong in the prototypes:**
1. **Option A hid the very thing it was meant to show.** Starting the waterfall at the $10.64B balance made the net-flows bar effectively invisible. Fixed by starting at 0.
2. **Option C's sort order didn't match what it displayed.** It was sorted by total dollar growth but showed shares, so the bar order looked random.

I also checked for the balance-vs-flow error the assignment warns about. Claude summed `ending_aum` only across tiers and regions within 2024, never across years, so it did not make that mistake here. The data README labels `ending_aum` as a balance that must not be added across years.

**Model changes made before building:**
- ICE12's `AUM-Weighted Alpha` averaged year-to-date alpha across all months. I replaced it with the Assignment 6 version, which reads only the last snapshot and excludes suspect returns.
- The assignment's `Market Change` formula returned $8.08B for 2020, because it treated the missing 2019 balance as 0. I wrapped it so that it is blank when `Ending AUM LY` is blank:

```DAX
Market Change =
VAR AumLY = [Ending AUM LY]
RETURN
    IF ( NOT ISBLANK ( AumLY ), ( [Ending AUM] - AumLY ) - [Net Flows] )
```

**Share measures behind the 100% stacked bar and the insight title.** These are recorded here so they can be checked against the reconciliation (Claude Code review of `01_reconcile_kpis.py`, finding 2):

```DAX
Net Flow Share =
IF ( NOT ISBLANK ( [Market Change] ), DIVIDE ( [Net Flows], [Market Change] + [Net Flows] ) )

Market Change Share =
IF ( NOT ISBLANK ( [Market Change] ), DIVIDE ( [Market Change], [Market Change] + [Net Flows] ) )
```

`[Market Change] + [Net Flows]` equals `[Ending AUM] - [Ending AUM LY]`, the year's total AUM change. `DIVIDE` returns blank when that change is 0. Both measures are blank in the first year, when there is no prior-year balance. In a year when total AUM falls (e.g., 2022), the shares can go below 0% or above 100%, so the 100% bar is meaningful only for growth years. 2024 is a growth year.

## 6. Claude-assisted formatting measure

The formatting measure is `Page 1 Title`, a **dynamic insight title**. It is a text measure shown in a card at the top of Page 1 and is also used as that card's alt text. It recomputes from the year and risk-profile slicers, so the headline is always true for the current selection. The page also has dynamic chart titles (`Title Waterfall`, `Title Tier`, `Title Region`) and dynamic alt text (`Alt …` measures), built the same way.

### Claude's draft

```DAX
Page 1 Title =
VAR y = SELECTEDVALUE ( dim_date[year] )
VAR mc = [Market Change]
VAR nf = [Net Flows]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( y ) || ISBLANK ( mc ), "Where AUM growth came from - select one year from 2021 to 2024",
        mc >= 0, "Markets drove " & FORMAT ( [Market Change Share], "0%" ) & " of " & y & " AUM growth; net new money added " & FORMAT ( nf / 1e6, "$#,0" ) & "M",
        "Markets cut " & y & " AUM by " & FORMAT ( -mc / 1e6, "$#,0" ) & "M; net new money added " & FORMAT ( nf / 1e6, "$#,0" ) & "M"
    )
```

For 2024, the draft displayed: *"Markets drove 96% of 2024 AUM growth; net new money added $78M."*

### My final DAX

```DAX
Page 1 Title =
VAR y = SELECTEDVALUE ( dim_date[year] )
VAR mc = [Market Change]
VAR nf = [Net Flows]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( y ) || ISBLANK ( mc ), "Where AUM growth came from - select one year from 2021 to 2024",
        mc >= 0, FORMAT ( [Market Change Share], "0%" ) & " of " & y & " AUM growth came from existing assets, not new money; net flows added just " & FORMAT ( nf / 1e6, "$#,0" ) & "M",
        "Markets cut " & y & " AUM by " & FORMAT ( -mc / 1e6, "$#,0" ) & "M; net new money added " & FORMAT ( nf / 1e6, "$#,0" ) & "M"
    )
```

For 2024, the final displays: *"96% of 2024 AUM growth came from existing assets, not new money; net flows added just $78M."*

### What I changed and why

1. **Reframed "markets" as "existing assets."** The draft said "Markets drove 96%," which is a technical way to describe a residual measure. What I wanted the managing director to understand is that the growth came from money clients *already had* with the firm, not from new money coming in. I first wrote this as "markets are old, historic money," then refined the wording with Claude, because "markets" are not money: Market Change is the growth on existing balances (returns plus fees and other effects). "Existing assets" says that accurately in plain language.
2. **Led with the number.** The 96% opens the title, so the headline reads in a glance.
3. **Matched the card labels and signaled the size.** I changed "net new money" to "net flows" to match the Net flows card directly below, and added "just" so the reader knows $78M is small next to $2.08B of growth.
4. **Kept the measure dynamic.** The year, the 96% and the $78M are still computed, so the title stays correct for any year. The first and third branches (no single year selected; a year when markets fell) are unchanged from the draft.
5. **Changed the card's font from 22 pt to 17 pt.** The longer sentence was cut off at 22 pt; at 17 pt the whole title fits on one line.

I checked that the final title's numbers match `reports/kpi_reconciliation.csv`: Market Change Share 96.3% (from Market Change $2,007,087,287 ÷ AUM change $2,084,600,342) and Net Flows $77,513,055.

**Mistake I made while editing:** in one intermediate edit I accidentally deleted the `mc >= 0,` condition, which broke the `SWITCH` order. I restored it before saving.
