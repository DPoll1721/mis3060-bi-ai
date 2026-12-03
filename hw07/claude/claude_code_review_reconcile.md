# Claude Code review of `hw07/scripts/01_reconcile_kpis.py`

Raw output from Claude Code (desktop app, Code mode, run on this computer), before any fixes. What I did about each finding is in `hw07/README.md`.

---

Read the script, the HW6 baseline, and the DAX definitions; now checking a few suspicions against the data.

I reviewed 01_reconcile_kpis.py against the HW6 script, the DAX in measures.md and design_plan.md, and the hw05 data. None of the findings changes a current number: the 37 KPI rows and the 16 extract rows really do match. But two of the checks prove less than they appear to. I didn't edit any files.

Findings, most severe first

1. The region check can't tell the fact row's advisor from the client's own advisor (High: a test gap, not a bug).
The script does take region from the fact row's advisor_id (lines 63–68), as the Power BI model does. But in this data the two advisors are always the same:

In 0 of 129,547 snapshot rows and 0 of 298,572 transaction rows does the region differ from the dim_client[advisor_id] region.
0 clients changed region between Dec 2023 and Dec 2024.

So the 15 region rows would also pass if region came from dim_client. They show the split reconciles, not that the region comes from the right join. If you say in the write-up that region comes from the fact row, back it with the model's relationships, not with this reconciliation. A related point about meaning: if a client ever moved advisor across regions, the AUM moving with them would show up as Market Change in both regions, because there is no Deposit or Withdrawal row for it.

2. Net Flow Share has no DAX definition in the repo (High: can't be verified).
The other 12 measures are written out in measures.md or design_plan.md. Net Flow Share is used in 8 reconciled rows and 3 claims in the executive summary, but its DAX isn't written down anywhere. The pandas version is NF / (NF + MC), which equals NF / (Ending AUM − Ending AUM LY).

The values match, but nothing shows how the DAX handles blanks. If Net Flows is blank, DAX's BLANK + MC gives MC, while pandas gives NaN. Both would probably return blank, but only if the measure uses DIVIDE.
When total growth is zero or negative, the "share" can go below 0 or above 1. That makes no sense as a slice of a 100% bar. 2024 doesn't hit this case.

Copy the measure from the .pbix into design_plan.md so the claim can be checked.

3. The extract check's 0.02 tolerance can fail on rounding alone (Medium).
growth_extract.csv is written with float_format="%.2f". Each tier total adds 5 region rows, so rounding alone can be off by up to 5 × 0.005 = 0.025, which is more than 0.02 (line 287). Region totals add 3 rows (up to 0.015), so they're safe. Today every difference is 0.00, but a tier row could fail with no real error. Use something like 0.005 * n_rows + 0.01, or recompute from unrounded values.

4. The extract check covers less than the README says (Medium).

It compares only net_flows and market_change, by tier and by region. It never checks the ending_aum or ending_aum_ly columns.
It never checks the firm-level 2024 rows.
The README table ("Sum of 2024 extract rows") claims all four firm totals match the cards, but no script checks that.
It compares against pandas_value, not powerbi_value. This is fine only because step 1 already matched those two.

5. Blank handling in the extract check is fragile (Medium, not hit by current data).

groupby(...).sum() counts a blank market_change cell as 0. The pandas tier or region measure would compute a real value, or blank, instead.
sums.loc[v, col] raises a KeyError if a tier or region has no 2024 rows. You'd get a crash instead of a mismatch row.

6. The reconcile script never checks for unmatched keys (Low–Medium).
00_make_extract.py stops if any fact row has no tier or region. This script does a left join with no such check (lines 64–68). An orphan advisor_id would still be counted in the firm totals but in no region slice, while Power BI would put it in a (Blank) region. The data has 0 orphans today, so this is a guard to add, not a current error.

7. Ending Clients drops blank-AUM rows before counting (Low, not hit).
last_snapshot() drops rows where aum is NaN, then ending_clients counts the clients left. The DAX CALCULATE(DISTINCTCOUNT(client_id), LastSnap) counts every row on that date, including rows with blank AUM. This doesn't affect the numbers because the data has 0 NaN aum rows, but the two methods aren't the same.

8. Nits.

Fees have no region. fees is never given a region column, although fact_fees has advisor_id. Adding Fee Yield to a region slice would crash with a KeyError in filt.
Duplicate calls. net_flow_share calls net_flows 3 times and ending_aum_ly twice.
Text precision. DAX's & "" turns each value into text with 15 significant digits. That leaves about 0.0001 of precision at $10B, so the 0.01 tolerance still works at this scale. It would stop working at about $10T.
Locale. pd.to_numeric assumes a US decimal point in the exported values.
Clients as currency. Ending Clients is grouped with the currency measures; it's a count, but the 0.01 tolerance works the same.
What checks out
Measures matching their DAX:
Ending AUM: picks the last date with AUM (LASTNONBLANK), then sums AUM on that date.
Ending AUM LY: a one-year DateOffset, which equals SAMEPERIODLASTYEAR for full-year windows.
AUM YoY %: a blank current AUM counts as 0.
Organic Growth Rate.
Fee Yield (bps): the numerator is multiplied by 12 × 10,000 and the denominator is all snapshot rows in the period, as in the DAX.
AUM-Weighted Alpha and Alpha Signal: last snapshot only, suspect returns excluded, ±0.02 cut-offs.
Top 10 Client Share: ties broken by client_id ascending, like the DAX TOPN.
Market Change: matches the blank-guarded version in design_plan.md. It's blank when LY is blank, and a blank Ending AUM or Net Flows counts as 0.
Region source: region comes from the fact row's advisor_id for both snapshots and transactions.
Comparison logic: unmatched rows on either side are flagged as mismatches. A blank in both is a match, and a blank in only one is a mismatch. The text comparison is exact. The tolerances (0.01 for currency, 0.0001 for ratios and bps) are sound against the observed differences, which are at most about 1e-5.