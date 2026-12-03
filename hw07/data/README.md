# `growth_extract.csv`: data dictionary

Built by `scripts/00_make_extract.py` with pandas from the Clean CSVs in `hw05/data` (the same source files as the Assignment 6 reconciliation script). It is not exported from Power BI.

**Grain:** one row per **year × client tier × region**: 5 years (2020–2024) × 3 tiers (HNW, Retail, UHNW) × 5 regions (Mid-Atlantic, Midwest, Northeast, Southeast, West) = **75 rows**.

| Column | Type | Definition |
|---|---|---|
| `year` | Key | Calendar year (`dim_date[year]`) |
| `client_tier` | Key | `dim_client[client_tier]`, joined on `client_id` |
| `region` | Key | `dim_advisor[region]`, joined on the fact row's `advisor_id`, the same relationship as the Power BI model |
| `ending_aum` | **Balance** | AUM on the last snapshot of the year (2024: the 2024-12-01 snapshot; snapshots are dated the 1st of each month) |
| `ending_aum_ly` | **Balance** | The same balance one year earlier. Blank in 2020, the first year in the data |
| `net_flows` | **Flow** | Deposits − withdrawals from `fact_transactions`, summed over the calendar year |
| `market_change` | **Flow** | `ending_aum − ending_aum_ly − net_flows`: the change in the year not explained by net new money. Blank in 2020 |

## How to add these columns up

- **Balances are point-in-time snapshots.** You can add `ending_aum` and `ending_aum_ly` across tiers and regions **within one year**. Never add them across years: the sum of 2020–2024 `ending_aum` is not a meaningful number.
- **Flows are summed over a year.** You can add `net_flows` and `market_change` across tiers and regions, and across years (e.g., the total net flows for 2021–2024).
- `market_change` is a residual. It includes investment performance plus fees, dividends and other cash effects that are not deposits or withdrawals.

## Check

The 2024 rows summed to the firm level match the Power BI 2024 cards. Ending AUM is $12,729,572,078.86, Ending AUM LY is $10,644,971,737.00, Net Flows are $77,513,055.26 and Market Change is $2,007,087,286.60.
