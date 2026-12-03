"""
HW7 Part D - Reconcile the Power BI dashboard KPIs to an independent pandas calculation.

Extends the Assignment 6 script (hw06/scripts/01_reconcile_measures.py):
  1. Recomputes each KPI in pandas from the Clean CSVs (hw05/data). Nothing is read from Power BI here.
  2. Reads the Power BI values from hw07/reports/powerbi_values.csv (measure, slice, value), which were
     read in DAX query view.
  3. Writes hw07/reports/kpi_reconciliation.csv with
     measure, slice, powerbi_value, pandas_value, abs_diff, match   (same columns as Assignment 6).
  4. Extract check: confirms the 2024 rows of hw07/data/growth_extract.csv, summed to tier and to region,
     match the pandas tier/region rows in the reconciliation.

Scope for 2024 (HW7 Part D.2):
  * every Page 1 card at the firm level      slice "2024"
  * the flows / market split for each tier    slice "2024|<tier>"
  * the flows / market split for each region  slice "2024|<region>"
  * the Page 2 cards for one tier (UHNW)       slice "2024|UHNW"

Tolerance (same as Assignment 6): 0.01 for currency/count measures, 0.0001 for ratios and bps.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- paths
ROOT = Path(__file__).resolve().parents[2]          # repo root (mis3060-bi-ai)
DATA = ROOT / "hw05" / "data"
HW7 = ROOT / "hw07"
PBI_FILE = HW7 / "reports" / "powerbi_values.csv"
OUT_FILE = HW7 / "reports" / "kpi_reconciliation.csv"
EXTRACT = HW7 / "data" / "growth_extract.csv"

CURRENCY_TOL = 0.01
RATIO_TOL = 0.0001
CURRENCY_MEASURES = {"Ending AUM", "Ending AUM LY", "Net Flows", "Market Change", "Ending Clients",
                     "Avg AUM per Client"}
TEXT_MEASURES = {"Alpha Signal"}
YEAR = 2024
TIERS = ["HNW", "Retail", "UHNW"]
DETAIL_TIER = "UHNW"


# ---------------------------------------------------------------- load data
def load(name, date_cols=()):
    df = pd.read_csv(DATA / f"{name}.csv")
    df.columns = df.columns.str.strip().str.lower()
    for c in date_cols:
        df[c] = pd.to_datetime(df[c], format="%Y-%m-%d")
    return df


dim_client = load("dim_client")
dim_advisor = load("dim_advisor")
snap = load("fact_portfolio_snapshot", ["snapshot_date"])
fees = load("fact_fees", ["fee_date"])
txns = load("fact_transactions", ["txn_date"])

# tier via client_id (dim_client), region via the fact row's advisor_id (dim_advisor),
# mirroring the Power BI relationships
tier_map = dim_client[["client_id", "client_tier"]]
region_map = dim_advisor[["advisor_id", "region"]]
snap = snap.merge(tier_map, on="client_id", how="left", validate="many_to_one") \
           .merge(region_map, on="advisor_id", how="left", validate="many_to_one")
fees = fees.merge(tier_map, on="client_id", how="left", validate="many_to_one")
txns = txns.merge(tier_map, on="client_id", how="left", validate="many_to_one") \
           .merge(region_map, on="advisor_id", how="left", validate="many_to_one")
REGIONS = sorted(dim_advisor["region"].dropna().unique())

# Every fact row must find a tier and a region; an orphan key would count in the firm totals
# but in no tier/region slice (Power BI would show it as "(Blank)").
for name, df, cols in [("snapshot", snap, ["client_tier", "region"]),
                       ("transactions", txns, ["client_tier", "region"]),
                       ("fees", fees, ["client_tier"])]:
    orphans = df[cols].isna().any(axis=1).sum()
    if orphans:
        sys.exit(f"{orphans} {name} rows have no {' or '.join(cols)} - check the keys before reconciling")


# ---------------------------------------------------------------- filter helpers
def window(start, end, tier=None, region=None):
    """A slice = a date range on dim_date plus optional client_tier / region filters."""
    return {"start": pd.Timestamp(start), "end": pd.Timestamp(end), "tier": tier, "region": region}


def year_window(y, tier=None, region=None):
    return window(f"{y}-01-01", f"{y}-12-31", tier, region)


def shift(w, **offset):
    """Shift a window back in time (SAMEPERIODLASTYEAR equivalent)."""
    off = pd.DateOffset(**offset)
    return {**w, "start": w["start"] - off, "end": w["end"] - off}


def filt(df, date_col, w):
    mask = df[date_col].between(w["start"], w["end"])
    if w["tier"] is not None:
        mask &= df["client_tier"].eq(w["tier"])
    if w["region"] is not None:
        mask &= df["region"].eq(w["region"])
    return df[mask]


def div(num, den):
    """DAX DIVIDE: blank if numerator blank or denominator blank/zero."""
    if pd.isna(num) or pd.isna(den) or den == 0:
        return np.nan
    return num / den


# ---------------------------------------------------------------- measures (same logic as Assignment 6)
def last_snapshot(w):
    """Rows on the last snapshot_date in the slice that has AUM (LASTNONBLANK)."""
    s = filt(snap, "snapshot_date", w)
    s = s[s["aum"].notna()]
    if s.empty:
        return s
    return s[s["snapshot_date"] == s["snapshot_date"].max()]


def ending_aum(w):
    s = last_snapshot(w)
    return s["aum"].sum() if not s.empty else np.nan


def ending_aum_ly(w):
    return ending_aum(shift(w, years=1))


def aum_yoy(w):
    cur = ending_aum(w)
    prior = ending_aum_ly(w)
    return div((0 if pd.isna(cur) else cur) - prior, prior)


def ending_clients(w):
    s = last_snapshot(w)
    return s["client_id"].nunique() if not s.empty else np.nan


def avg_aum_per_client(w):
    return div(ending_aum(w), ending_clients(w))


def total_fees(w):
    f = filt(fees, "fee_date", w)
    return f["amount"].sum() if not f.empty else np.nan


def fee_yield_bps(w):
    s = filt(snap, "snapshot_date", w)
    return div(total_fees(w) * 12 * 10000, s["aum"].sum()) if not s.empty else np.nan


def net_flows(w):
    t = filt(txns, "txn_date", w)
    dep = t.loc[t["txn_type"] == "Deposit", "amount"]
    wd = t.loc[t["txn_type"] == "Withdrawal", "amount"]
    if dep.empty and wd.empty:
        return np.nan
    return dep.sum() - wd.sum()


def organic_growth(w):
    return div(net_flows(w), ending_aum_ly(w))


# ---- new in HW7
def market_change(w):
    """(Ending AUM - Ending AUM LY) - Net Flows; blank when there is no prior-year balance."""
    ly = ending_aum_ly(w)
    if pd.isna(ly):
        return np.nan
    cur = ending_aum(w)
    nf = net_flows(w)
    return (0 if pd.isna(cur) else cur) - ly - (0 if pd.isna(nf) else nf)


def net_flow_share(w):
    """Net flows as a share of (net flows + market change) - the 100% stacked bar on Page 1."""
    mc = market_change(w)
    if pd.isna(mc):
        return np.nan
    return div(net_flows(w), mc + net_flows(w))


def weighted_alpha(w):
    s = last_snapshot(w)
    s = s[s["is_return_suspect"].ne(1) & s["active_alpha_ytd"].notna()]
    if s.empty:
        return np.nan
    return div((s["active_alpha_ytd"] * s["aum"]).sum(), s["aum"].sum())


def alpha_signal(w):
    a = weighted_alpha(w)
    if pd.isna(a):
        return np.nan
    if a >= 0.02:
        return "Outperforming"
    if a <= -0.02:
        return "Lagging"
    return "In line"


def top10_share(w):
    s = last_snapshot(w)
    if s.empty:
        return np.nan
    by_client = s.groupby("client_id", as_index=False)["aum"].sum()
    top = by_client.sort_values(["aum", "client_id"], ascending=[False, True]).head(10)
    return div(top["aum"].sum(), s["aum"].sum())


MEASURES = {
    "Ending AUM": ending_aum, "Ending AUM LY": ending_aum_ly, "AUM YoY %": aum_yoy,
    "Net Flows": net_flows, "Market Change": market_change, "Organic Growth Rate": organic_growth,
    "Net Flow Share": net_flow_share, "Ending Clients": ending_clients,
    "Avg AUM per Client": avg_aum_per_client, "Fee Yield (bps)": fee_yield_bps,
    "AUM-Weighted Alpha": weighted_alpha, "Alpha Signal": alpha_signal,
    "Top 10 Client Share": top10_share,
}

# ---------------------------------------------------------------- required slices (2024)
PAGE1_CARDS = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change", "Organic Growth Rate"]
SPLIT = ["Net Flows", "Market Change", "Net Flow Share"]
PAGE2_CARDS = ["Ending AUM", "Ending Clients", "Avg AUM per Client", "Fee Yield (bps)",
               "AUM-Weighted Alpha", "Alpha Signal", "Top 10 Client Share"]

jobs = [(m, str(YEAR), year_window(YEAR)) for m in PAGE1_CARDS]
for t in TIERS:
    jobs += [(m, f"{YEAR}|{t}", year_window(YEAR, tier=t)) for m in SPLIT]
for r in REGIONS:
    jobs += [(m, f"{YEAR}|{r}", year_window(YEAR, region=r)) for m in SPLIT]
jobs += [(m, f"{YEAR}|{DETAIL_TIER}", year_window(YEAR, tier=DETAIL_TIER))
         for m in PAGE2_CARDS if (m, f"{YEAR}|{DETAIL_TIER}") not in {(j[0], j[1]) for j in jobs}]

pandas_df = pd.DataFrame(
    [{"measure": m, "slice": s, "pandas_value": MEASURES[m](w)} for m, s, w in jobs]
)

# ---------------------------------------------------------------- compare to Power BI
pbi = pd.read_csv(PBI_FILE, dtype=str, keep_default_na=False)
pbi.columns = pbi.columns.str.strip().str.lower()
pbi = pbi.rename(columns={"value": "powerbi_value"})

recon = pbi.merge(pandas_df, on=["measure", "slice"], how="outer", indicator=True)


def compare(row):
    if row["_merge"] != "both":
        return pd.Series({"abs_diff": np.nan, "match": False})
    pb, pv = row["powerbi_value"], row["pandas_value"]
    if row["measure"] in TEXT_MEASURES:
        pb = "" if pd.isna(pb) else str(pb).strip()
        pv = "" if pd.isna(pv) else str(pv)
        return pd.Series({"abs_diff": np.nan, "match": pb == pv})
    pbn = pd.to_numeric(pb, errors="coerce")
    pvn = pd.to_numeric(pv, errors="coerce")
    if pd.isna(pbn) and pd.isna(pvn):
        return pd.Series({"abs_diff": 0.0, "match": True})
    if pd.isna(pbn) or pd.isna(pvn):
        return pd.Series({"abs_diff": np.nan, "match": False})
    diff = abs(pbn - pvn)
    tol = CURRENCY_TOL if row["measure"] in CURRENCY_MEASURES else RATIO_TOL
    return pd.Series({"abs_diff": diff, "match": diff <= tol})


recon[["abs_diff", "match"]] = recon.apply(compare, axis=1)
recon = recon[["measure", "slice", "powerbi_value", "pandas_value", "abs_diff", "match"]]
recon = recon.sort_values(["slice", "measure"]).reset_index(drop=True)
recon.to_csv(OUT_FILE, index=False)

n, ok = len(recon), int(recon["match"].sum())
print(f"Rows compared: {n} | matches: {ok} | mismatches: {n - ok}")
print(f"Written to: {OUT_FILE}")
if ok < n:
    print("\nMismatches:")
    print(recon.loc[~recon["match"]].to_string(index=False))

# ---------------------------------------------------------------- extract check (Part D.3)
# Compares all four extract columns, summed from the 2024 rows, at three levels:
#   firm (all 15 rows), each tier (5 rows each), each region (3 rows each).
# Net Flows / Market Change are compared to the reconciliation rows (already matched to Power BI);
# the balances, which the reconciliation does not split by tier/region, are compared to the
# same pandas measure functions. The extract is rounded to 2 decimals per row, so the tolerance
# grows with the number of rows summed: 0.005 * n_rows + 0.01.
ext = pd.read_csv(EXTRACT)
ext = ext[ext["year"] == YEAR]
COLS = [("ending_aum", "Ending AUM", ending_aum), ("ending_aum_ly", "Ending AUM LY", ending_aum_ly),
        ("net_flows", "Net Flows", net_flows), ("market_change", "Market Change", market_change)]


def reference(measure, fn, slice_key, w):
    """Reconciliation (pandas) value if that row exists, otherwise the pandas measure itself."""
    rv = recon.loc[(recon["measure"] == measure) & (recon["slice"] == slice_key), "pandas_value"]
    return (float(rv.iloc[0]), "kpi_reconciliation.csv") if len(rv) else (fn(w), "pandas measure")


checks = []
levels = [("firm", "all", ext, str(YEAR), year_window(YEAR))]
levels += [("client_tier", t, ext[ext["client_tier"] == t], f"{YEAR}|{t}", year_window(YEAR, tier=t)) for t in TIERS]
levels += [("region", r, ext[ext["region"] == r], f"{YEAR}|{r}", year_window(YEAR, region=r)) for r in REGIONS]
for dim, member, rows, slice_key, w in levels:
    tol = 0.005 * max(len(rows), 1) + 0.01
    for col, measure, fn in COLS:
        ext_sum = rows[col].sum(min_count=1)            # blank stays blank instead of becoming 0
        ref_val, source = reference(measure, fn, slice_key, w)
        if pd.isna(ext_sum) and pd.isna(ref_val):
            diff, row_ok = 0.0, True
        elif pd.isna(ext_sum) or pd.isna(ref_val):     # missing rows or a blank on one side only
            diff, row_ok = np.nan, False
        else:
            diff = abs(ext_sum - ref_val)
            row_ok = diff <= tol
        checks.append({"dimension": dim, "member": member, "measure": measure, "rows_summed": len(rows),
                       "extract_sum": round(ext_sum, 2) if pd.notna(ext_sum) else np.nan,
                       "reference_value": round(ref_val, 2) if pd.notna(ref_val) else np.nan,
                       "reference_source": source, "abs_diff": round(diff, 4) if pd.notna(diff) else np.nan,
                       "tolerance": tol, "match": row_ok})
chk = pd.DataFrame(checks)
chk_ok = int(chk["match"].sum())
print(f"\nExtract check: {chk_ok}/{len(chk)} rows match (firm, 3 tiers, 5 regions x 4 columns of growth_extract.csv, {YEAR})")
if chk_ok < len(chk):
    print(chk.loc[~chk["match"]].to_string(index=False))
chk.to_csv(HW7 / "reports" / "extract_check.csv", index=False)

if ok < n or chk_ok < len(chk):
    sys.exit(1)
