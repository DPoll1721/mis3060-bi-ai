# Claude Code review of `hw07/scripts/00_make_extract.py`

Raw output from Claude Code (desktop app, Code mode, run on this computer), before any fixes. What I did about each finding is in `hw07/README.md`.

---

Found an Anaconda install. I'm using it to profile the source CSVs so I can check the script against the real data.

The script correctly follows all five rules you listed. I found no bug that changes today's numbers. I ran a copy that wrote to my scratch folder (not your project), and its output matched hw07/data/growth_extract.csv exactly: all 75 rows, and the 2024 totals match the README and the Power BI cards. The issues below are about what the numbers mean, plus a few cases the script handles badly that your current data doesn't hit.

What I checked against the rules

Tier and region joins: both joins check that each ID matches only one row in its table. Every fact row finds a tier and a region, and no table has a duplicate key.
Ending AUM: the script uses the last snapshot date within each year × tier × region group (the same as LASTNONBLANK) and only sums AUM on that date. All 75 groups end on 2024-12-01 or that year's December 1st.
Net Flows: every amount is positive and the types are spelled exactly "Deposit" and "Withdrawal", so the sign flip is correct. It matches the Net Flows measure in hw06/powerbi/measures.md.
Prior year and Market Change: the prior-year join is correct, and Market Change is blank in 2020 as required.
Findings, most severe first

1. High (meaning): for 2020–2023, market_change includes clients joining and leaving, not just market movement.
New clients appear with an opening balance but no matching Deposit row. Departed clients disappear without a Withdrawal row. That money ends up in the leftover:

Year	New clients' opening AUM	Departed clients' final AUM	Net flows recorded
2020	$1.04B	—	$46M
2021	$1.02B	—	$50M
2022	$1.23B	$61M	$76M
2023	—	$359M	$78M

So 2021–2022 market change is overstated by about $1B a year, and 2023 is understated by about $359M. 2024 has no new or departed clients, so the 2024 split is clean. This is how the model's own measure works, so the extract is "correct". But the README line at hw07/data/README.md ("investment performance plus fees, dividends…") leaves out client acquisition and attrition, which are the biggest parts in those years.

2. Medium (timing): the balance and the flows cover different periods.
Snapshots are dated the 1st, so ending_aum is the balance on December 1st (really the end-of-November balance). The balance change runs Dec 1 → Dec 1, but net_flows covers Jan 1 → Dec 31. December 2024 net flows of $4.4M are counted in flows but not in the balance. The model does the same, so it is consistent. Still, the docstring (line 11) and the README call it the "December snapshot / last snapshot of the year" without this caveat.

3. Medium (robustness): if a group's last snapshot isn't in December, the script only prints a warning (lines 83–86).
Each group then uses its own last date. Summing the rows would no longer equal the firm-level card, which uses a single date for everyone. The README's "rows sum to the Power BI cards" check would then fail without anyone noticing. This should stop the script, or at least check that all groups use the same date.

4. Medium (robustness): blank handling differs from DAX in cases the data doesn't hit yet.

If a group has a prior-year balance but no current one (for example, every client in a tier × region left), pandas gives a blank market_change. DAX treats a blank as 0, so the measure would show −LY − flows, unless its guard also checks the current balance.
fillna(0.0) on net_flows (line 103) gives 0 where DAX would give a blank, which turns a blank Market Change into a number.

Neither happens today: no group is missing flows and none has emptied out.

5. Low–Medium (robustness): data outside the grid is dropped without warning.
The years come only from the snapshot table (line 94), and both merges keep only rows that are in the grid. Transactions in a year with no snapshots, or in a tier or region missing from the dimension lists, would disappear. A check that the grid's net_flows total equals the total of flows would catch this. Today the transaction years (2020–2024) match the snapshot years.

6. Low: text matching is stricter than Power BI.
DAX compares "Deposit" without regard to case, but pandas isin is case-sensitive, and tier and region values aren't trimmed. With messier data, pandas would undercount compared with Power BI. The current data is clean.

7. Low: post-departure transactions are included.
516 deposit or withdrawal rows are flagged is_post_departure_txn = 1, worth a net +$1.56M. The Power BI measure doesn't filter them either, so this matches. Mention it only if someone asks why departed clients still have flows.

8. Nits

The CSV is rounded to 2 decimals while market_change is calculated before rounding, so recomputing it from the CSV can be off by $0.01 on a row.
The script runs when imported because it has no if __name__ == "__main__" guard.
The strict date format raises an error if the CSVs are re-saved by Excel. That is a loud failure, so it's fine.