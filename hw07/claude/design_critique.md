# Part E: Design Critique with Claude

## How the critique was run

I started a **new** Claude chat, separate from the one used to build the report, so the critique would not be influenced by the design reasoning. I attached screenshots of both pages (`dashboard/page1.png`, `dashboard/page2.png`) and gave it:

- **Audience:** Wildcat Capital's managing director.
- **Question:** "Where did 2024 AUM growth come from — markets or new money — and which client segments and regions drove it?"
- **Request:** a critique against the Week 11 checklist (chart choice, sorting, one accent color, bars from zero, accessible color, insight titles, clutter) and its top three changes.

Claude's full response is saved in `claude/design_critique_raw.md`.

**Claude's summary verdict:** insight titles, bars from zero and most sorting were strong. The weak spots were chart choice for the tier split, color consistency, and a few title numbers the charts did not display.

## Suggestion log

| # | Claude's suggestion | Decision | Reason |
|---|---|---|---|
| 1 | Rebuild the tier chart as a **stacked bar in dollars**, sorted largest first, so the reader can see UHNW added far more dollars than Retail | **Adapt** | A dollar version is prototype B, which I rejected in the design plan: at dollar scale, net flows are invisible for every tier except Retail, and the tier insight is the *mix* (Retail 52% new money vs UHNW 0.5%). Claude's underlying point is fair, so I kept the 100% bar and rewrote the dynamic title to carry the dollars: "Retail got 52% of its growth from new money; UHNW added the most, $1.58B, 99% of it from markets." |
| 2 | Waterfall **Total bar in charcoal**, not the gray used for net flows | **Accept** | Gray now means only "net flows" on Page 1. The total bar is charcoal (#3B3A39). |
| 3 | Page 2 **trend line dark gray** instead of default blue | **Accept** | It's a single series with no category to distinguish, so it shouldn't use a color at all. |
| 4 | Page 2 **table data bars in light gray** instead of orange | **Accept** (before/after below) | Orange there broke the one-accent rule (orange = market change), and the dark bars sat behind the dollar values and made them hard to read. Light gray keeps the size cue and restores contrast. |
| 5 | **Back button** in charcoal | **Reject** | The button is navigation, not data. Its blue fill is the standard cue that it can be clicked, and it doesn't encode a measure, so it doesn't compete with the accent. |
| 6 | **Total labels on the region chart**, so the $735M in the title appears on a bar | **Accept** | Every number in a title should be visible on its chart. Each region bar now ends with its total ($735M, $621M, $496M, $172M, $60M). |
| 7 | Remove **both legends** and put one color key in the page subtitle | **Reject** | Each chart has two series. A legend on the chart keeps series identity from depending on color alone, which matters for accessibility and for anyone looking at a single chart. |
| 8 | Remove the **in-bar % labels** on the tier chart | **Reject** | On a 100% stacked bar, those percentages *are* the key numbers (51.6%, 6.0%, 0.5%). Without them, the reader would have to estimate from the axis. |
| 9 | Rewrite the Page 2 line title as a narrative: "UHNW AUM was flat through May, then rose 18.6% by December" | **Adapt** | The title is a DAX measure that recomputes after every drill-through. Fixed narrative text would be wrong for HNW, Retail or another year. I kept the computed start → end title ("UHNW AUM went from $8.14B (Jan 2024) to $9.65B (Dec 2024), +18.6%"), which still states the insight and stays correct for every segment. |
| 10 | The Page 2 line's y-axis starts at $8.0bn and exaggerates the rise | **Reject** | Line charts encode change by slope, not length, so a non-zero baseline is accepted practice. A zero baseline would flatten the shape the reader needs to see, and the title states the actual size (+18.6%). |
| 11 | Full-precision dollars in the table add clutter | **Accept** | Set a custom format string on `Top 10 Ending AUM` (`\$#,0,,.0"M"`), so the table shows $82.4M instead of $82,386,643. |

**Totals:** 6 accepted, 2 adapted, 3 rejected.

## A claim Claude made that was wrong

> "Tiers are in fixed order (Retail → HNW → UHNW) instead of by dollar growth."

**This is incorrect.** The tier chart is not in a fixed order. It is deliberately sorted by `Net Flow Share`, descending (Retail 51.6% → HNW 6.0% → UHNW 0.5%), as recorded in the visual's sort settings and in `design_plan.md`. That order happens to look like a natural tier order, so Claude assumed it was the default rather than checking how the chart was sorted. A screenshot can't show a sort setting, and Claude inferred one instead of saying it couldn't tell.

## Before and after (accepted change #4, plus #3 and #11 on the same page)

**Before:** orange data bars sit behind the dollar values (hard to read, and a second use of the accent color), the trend line is default blue, and dollars show at full precision.

![Before](before.png)

**After:** light-gray data bars with readable values, a neutral dark-gray trend line, and dollars in millions.

![After](after.png)

Page 1 changes (#1, #2, #6) are visible in the updated `dashboard/page1.png`: the new tier title, the charcoal total bar and the region total labels.

## Effect on the numbers

None of these changes altered a measure's value. The only DAX change was the text of the `Title Tier` measure. Its new numbers ($1.58B for UHNW, 99% from markets) come from `Net Flows` + `Market Change` for UHNW ($8.1M + $1,572.5M) and `Net Flow Share` for UHNW (0.5%), which reconcile in `reports/kpi_reconciliation.csv`.
