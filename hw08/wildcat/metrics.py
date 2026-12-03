"""KPI functions for the Wildcat app. Plain pandas: no Streamlit code in this file.

Every function takes a (filtered) slice of the monthly table from wildcat.data.build_monthly
and returns a number. Rules, same as Assignment 6 / ICE 13:
  * AUM is a balance: read at the LAST month in the slice, never summed across months.
  * Fees and flows are summed.
  * Rates are recomputed from sums, never averaged.
  * A missing prior year returns NaN (no prior year), not zero.
"""
import math

import numpy as np
import pandas as pd

ALPHA_OUTPERFORM = 0.02   # weighted alpha >= +2.00 pts -> "Outperforming"
ALPHA_LAG = -0.02         # weighted alpha <= -2.00 pts -> "Lagging"


def _div(num, den):
    """Safe division: NaN when either side is missing or the denominator is zero."""
    if num is None or den is None or pd.isna(num) or pd.isna(den) or den == 0:
        return np.nan
    return num / den


def _last_month(df):
    """Rows of the last month in the slice that holds any AUM (the DAX LASTNONBLANK date)."""
    held = df[df["ending_aum"] > 0]
    if held.empty:
        return held
    return held[held["month"] == held["month"].max()]


def ending_aum(df):
    """Ending AUM = sum of AUM in the last month of the slice (a balance, never summed over months)."""
    last = _last_month(df)
    return float(last["ending_aum"].sum()) if not last.empty else np.nan


def ending_clients(df):
    """Ending Clients = clients holding assets in the last month of the slice."""
    last = _last_month(df)
    return int(last["clients"].sum()) if not last.empty else np.nan


def total_fees(df):
    """Total Fees = sum of fee amounts over every month in the slice (a flow)."""
    return float(df["fees"].sum()) if not df.empty else np.nan


def net_flows(df):
    """Net Flows = Deposits - Withdrawals, summed over the slice (other transaction types excluded)."""
    return float(df["net_flows"].sum()) if not df.empty else np.nan


def effective_fee_rate_bps(df):
    """Effective Fee Rate (bps) = fees x 12 x 10,000 / sum of fee_basis (the AUM fees were charged on)."""
    return _div(total_fees(df) * 12 * 10_000, df["fee_basis"].sum())


def fee_yield_bps(df):
    """Fee Yield (bps) = fees x 12 x 10,000 / sum of monthly snapshot AUM."""
    return _div(total_fees(df) * 12 * 10_000, df["ending_aum"].sum())


def growth_split(df, year):
    """Split the year's AUM change into Net Flows and Market Change = (AUM - AUM LY) - Net Flows.

    `df` must hold every year (filter tier/region/advisor, not year), so last year's balance is available.
    Returns a dict; the LY-based values are NaN when there is no prior year (2020).
    """
    cur = df[df["year"] == year]
    prior = df[df["year"] == year - 1]
    aum = ending_aum(cur)
    aum_ly = ending_aum(prior)
    flows = net_flows(cur)
    market = (aum - aum_ly) - flows if not pd.isna(aum_ly) else np.nan
    return {
        "ending_aum": aum,
        "ending_aum_ly": aum_ly,
        "aum_yoy_pct": _div(aum - aum_ly, aum_ly),
        "net_flows": flows,
        "market_change": market,
        "organic_growth": _div(flows, aum_ly),
    }


def weighted_alpha(df):
    """AUM-weighted YTD alpha at the last month = alpha_num / alpha_den (suspect returns excluded)."""
    last = _last_month(df)
    if last.empty:
        return np.nan
    return _div(last["alpha_num"].sum(), last["alpha_den"].sum())


def client_weighted_alpha(clients):
    """AUM-weighted YTD alpha over client rows = sum(aum x alpha) / sum(aum), suspect returns always excluded."""
    ok = clients[(clients["is_return_suspect"] == 0) & clients["active_alpha_ytd"].notna()]
    return _div((ok["aum"] * ok["active_alpha_ytd"]).sum(), ok["aum"].sum())


def alpha_signal(alpha):
    """Outperforming if alpha >= +2.0 pts, Lagging if <= -2.0 pts, else In line (n/a if missing)."""
    if alpha is None or pd.isna(alpha):
        return "n/a"
    if alpha >= ALPHA_OUTPERFORM:
        return "Outperforming"
    if alpha <= ALPHA_LAG:
        return "Lagging"
    return "In line"


def money(x, decimals=1):
    """Format dollars as $B / $M / $K with the sign first (-$1.2M); NaN shows as n/a."""
    if x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    a = abs(x)
    if a >= 1e9:
        return f"{sign}${a / 1e9:.{decimals}f}B"
    if a >= 1e6:
        return f"{sign}${a / 1e6:.{decimals}f}M"
    if a >= 1e3:
        return f"{sign}${a / 1e3:.{decimals}f}K"
    return f"{sign}${a:,.0f}"


def pct(x, decimals=1):
    """Format a ratio as a percent (0.1958 -> 19.6%); NaN shows as n/a."""
    return "n/a" if x is None or pd.isna(x) else f"{x * 100:.{decimals}f}%"


def bps(x, decimals=1):
    """Format basis points (43.15 -> 43.2 bps); NaN shows as n/a."""
    return "n/a" if x is None or pd.isna(x) else f"{x:.{decimals}f} bps"
