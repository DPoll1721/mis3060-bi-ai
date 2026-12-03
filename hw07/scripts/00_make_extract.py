"""
HW7 Part A(5) - Build data/growth_extract.csv for prototyping the 2024 growth split.

Built with pandas from the same Clean CSVs the Assignment 6 script reads
(hw05/data), not from Power BI.

Grain: one row per year x client tier x region (5 x 3 x 5 = 75 rows).

Columns
  year, client_tier, region
  ending_aum     balance on the last (December) snapshot of the year
  ending_aum_ly  the same balance one year earlier (blank for the first year)
  net_flows      Deposits - Withdrawals summed over the calendar year
  market_change  ending_aum - ending_aum_ly - net_flows (blank for the first year)

Mirrors the Power BI model:
  * client_tier comes from dim_client via client_id
  * region comes from dim_advisor via the FACT row's advisor_id
    (fact_portfolio_snapshot[advisor_id] and fact_transactions[advisor_id]
    relate directly to dim_advisor; dim_client[advisor_id] is not used)
  * Ending AUM = sum of aum on the last snapshot date in the slice that has AUM
    (LASTNONBLANK), never a sum across months
  * Net Flows = Deposit amounts - Withdrawal amounts
"""
import sys
from itertools import product
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------- paths
ROOT = Path(__file__).resolve().parents[2]          # repo root (mis3060-bi-ai)
DATA = ROOT / "hw05" / "data"
OUT_DIR = ROOT / "hw07" / "data"
OUT_FILE = OUT_DIR / "growth_extract.csv"


def load(name, date_cols=()):
    df = pd.read_csv(DATA / f"{name}.csv")
    df.columns = df.columns.str.strip().str.lower()
    for c in date_cols:
        df[c] = pd.to_datetime(df[c], format="%Y-%m-%d")
    return df


dim_client = load("dim_client")
dim_advisor = load("dim_advisor")
snap = load("fact_portfolio_snapshot", ["snapshot_date"])
txns = load("fact_transactions", ["txn_date"])

# ---------------------------------------------------------------- attach tier and region
tier_map = dim_client[["client_id", "client_tier"]]
region_map = dim_advisor[["advisor_id", "region"]]

snap = (
    snap.merge(tier_map, on="client_id", how="left", validate="many_to_one")
        .merge(region_map, on="advisor_id", how="left", validate="many_to_one")
)
txns = (
    txns.merge(tier_map, on="client_id", how="left", validate="many_to_one")
        .merge(region_map, on="advisor_id", how="left", validate="many_to_one")
)

for name, df in [("snapshot", snap), ("transactions", txns)]:
    missing = df[["client_tier", "region"]].isna().any(axis=1).sum()
    if missing:
        sys.exit(f"{missing} {name} rows have no tier or region - check the keys")

snap["year"] = snap["snapshot_date"].dt.year
txns["year"] = txns["txn_date"].dt.year
KEYS = ["year", "client_tier", "region"]

# ---------------------------------------------------------------- ending AUM (balance)
# Last snapshot date with AUM inside each year x tier x region slice (LASTNONBLANK).
s = snap[snap["aum"].notna()]
last_date = s.groupby(KEYS)["snapshot_date"].transform("max")
ending = (
    s[s["snapshot_date"] == last_date]
    .groupby(KEYS, as_index=False)
    .agg(ending_aum=("aum", "sum"), snapshot_used=("snapshot_date", "max"))
)

not_december = ending[ending["snapshot_used"].dt.month != 12]
if not not_december.empty:
    print("WARNING: these slices have no December snapshot; their last snapshot was used:")
    print(not_december.to_string(index=False))

# ---------------------------------------------------------------- net flows (flow)
t = txns[txns["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
t["signed"] = t["amount"].where(t["txn_type"] == "Deposit", -t["amount"])
flows = t.groupby(KEYS, as_index=False)["signed"].sum().rename(columns={"signed": "net_flows"})

# ---------------------------------------------------------------- full 75-row grid
years = sorted(snap["year"].unique())
tiers = sorted(dim_client["client_tier"].dropna().unique())
regions = sorted(dim_advisor["region"].dropna().unique())
grid = pd.DataFrame(list(product(years, tiers, regions)), columns=KEYS)

out = (
    grid.merge(ending[KEYS + ["ending_aum"]], on=KEYS, how="left")
        .merge(flows, on=KEYS, how="left")
)
out["net_flows"] = out["net_flows"].fillna(0.0)

# Prior-year balance for the same tier x region (SAMEPERIODLASTYEAR)
prior = out[KEYS + ["ending_aum"]].copy()
prior["year"] += 1
out = out.merge(
    prior.rename(columns={"ending_aum": "ending_aum_ly"}), on=KEYS, how="left"
)

# Market Change only where a prior-year balance exists (blank in the first year)
out["market_change"] = out["ending_aum"] - out["ending_aum_ly"] - out["net_flows"]

out = out.sort_values(KEYS).reset_index(drop=True)
out = out[KEYS + ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]]

OUT_DIR.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT_FILE, index=False, float_format="%.2f")

# ---------------------------------------------------------------- summary
print(f"Rows: {len(out)} (expected {len(years) * len(tiers) * len(regions)})")
print(f"Written to: {OUT_FILE}")
latest = out[out["year"] == years[-1]]
print(f"\n{years[-1]} firm totals (sum of tier x region rows):")
for col in ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]:
    print(f"  {col:15s} {latest[col].sum():>20,.2f}")
