"""Load the Wildcat Capital Clean CSVs and build the tables the app uses.

No Streamlit code here: app_common.get_data() wraps these functions in @st.cache_data,
so the raw facts are read once and the pages only ever see the aggregated tables.
"""
from pathlib import Path

import pandas as pd

# data.py sits in hw08/wildcat/, so go up one folder to hw08/ before adding data/wildcat
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

TABLES = {
    "dim_advisor": [],
    "dim_client": [],
    "dim_benchmark": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}


def load_tables(data_dir=DATA_DIR):
    """Read the six Clean CSVs into a dict of DataFrames (lower-case columns, parsed dates)."""
    tables = {}
    for name, date_cols in TABLES.items():
        df = pd.read_csv(Path(data_dir) / f"{name}.csv")
        df.columns = df.columns.str.strip().str.lower()
        for col in date_cols:
            df[col] = pd.to_datetime(df[col], format="%Y-%m-%d")
        tables[name] = df
    return tables


def build_monthly(tables):
    """Month x client tier x advisor table (4,500 rows), the ICE 13 columns plus alpha_num / alpha_den.

    alpha_num = sum of aum x active_alpha_ytd and alpha_den = sum of aum, both over rows with
    is_return_suspect = 0 only, so weighted alpha excludes suspect returns.
    """
    client = tables["dim_client"][["client_id", "client_tier"]]
    advisor = tables["dim_advisor"].assign(
        advisor=lambda d: d["first_name"] + " " + d["last_name"]
    )[["advisor_id", "advisor", "region"]]

    # --- snapshots: one row per client per month; tier from the client, advisor from the fact row
    snap = tables["fact_portfolio_snapshot"].merge(client, on="client_id", how="left", validate="many_to_one")
    snap["month"] = snap["snapshot_date"].dt.to_period("M").dt.to_timestamp()
    ok = snap["is_return_suspect"].ne(1) & snap["active_alpha_ytd"].notna()
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(ok, 0.0)
    snap["alpha_den"] = snap["aum"].where(ok, 0.0)
    snap_m = snap.groupby(["month", "client_tier", "advisor_id"], as_index=False).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
        alpha_num=("alpha_num", "sum"),
        alpha_den=("alpha_den", "sum"),
    )

    # --- fees (flow)
    fees = tables["fact_fees"].merge(client, on="client_id", how="left", validate="many_to_one")
    fees["month"] = fees["fee_date"].dt.to_period("M").dt.to_timestamp()
    fees_m = fees.groupby(["month", "client_tier", "advisor_id"], as_index=False).agg(
        fees=("amount", "sum"), fee_basis=("aum_basis", "sum")
    )

    # --- net flows (flow): Deposits - Withdrawals only
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].merge(
        client, on="client_id", how="left", validate="many_to_one"
    )
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()
    txn["signed"] = txn["amount"].where(txn["txn_type"] == "Deposit", -txn["amount"])
    flows_m = txn.groupby(["month", "client_tier", "advisor_id"], as_index=False).agg(
        net_flows=("signed", "sum")
    )

    # --- full grid: every snapshot month x tier x advisor, so empty combinations are 0, not missing
    months = pd.Index(sorted(snap["month"].unique()), name="month")
    grid = pd.MultiIndex.from_product(
        [months, sorted(client["client_tier"].unique()), sorted(advisor["advisor_id"])],
        names=["month", "client_tier", "advisor_id"],
    ).to_frame(index=False)

    out = (
        grid.merge(snap_m, how="left", on=["month", "client_tier", "advisor_id"])
        .merge(fees_m, how="left", on=["month", "client_tier", "advisor_id"])
        .merge(flows_m, how="left", on=["month", "client_tier", "advisor_id"])
    )
    num_cols = ["ending_aum", "clients", "fees", "fee_basis", "net_flows", "alpha_num", "alpha_den"]
    out[num_cols] = out[num_cols].fillna(0.0)
    out["clients"] = out["clients"].astype(int)
    out = out.merge(advisor, on="advisor_id", how="left", validate="many_to_one")
    out["year"] = out["month"].dt.year
    columns = ["month", "year", "client_tier", "advisor_id", "advisor", "region",
               "ending_aum", "clients", "fees", "fee_basis", "net_flows", "alpha_num", "alpha_den"]
    return out[columns].sort_values(["month", "client_tier", "advisor_id"]).reset_index(drop=True)


def client_snapshots(tables):
    """Client-month rows with client name, tier, risk profile, advisor, region and benchmark name."""
    client = tables["dim_client"].assign(
        client_name=lambda d: d["first_name"] + " " + d["last_name"]
    )[["client_id", "client_name", "client_tier", "risk_profile"]]
    advisor = tables["dim_advisor"].assign(
        advisor=lambda d: d["first_name"] + " " + d["last_name"]
    )[["advisor_id", "advisor", "region"]]
    bench = tables["dim_benchmark"].rename(columns={"name": "benchmark_name"})[["benchmark_id", "benchmark_name"]]

    snap = tables["fact_portfolio_snapshot"][
        ["client_id", "advisor_id", "benchmark_id", "snapshot_date", "aum", "return_ytd",
         "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]
    ]
    out = (
        snap.merge(client, on="client_id", how="left", validate="many_to_one")
        .merge(advisor, on="advisor_id", how="left", validate="many_to_one")
        .merge(bench, on="benchmark_id", how="left", validate="many_to_one")
    )
    out["month"] = out["snapshot_date"].dt.to_period("M").dt.to_timestamp()
    out["year"] = out["month"].dt.year
    return out
