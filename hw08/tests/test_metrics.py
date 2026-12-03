"""Tests for wildcat/metrics.py against the verified Assignment 6 / Assignment 7 values.

Expected values come from hw06/reports/measure_reconciliation.csv and
hw07/reports/kpi_reconciliation.csv (Power BI = pandas, all rows match).
"""
import math

import pandas as pd
import pytest

from wildcat import metrics as m
from wildcat.data import build_monthly, client_snapshots, load_tables

CENT = 0.01      # currency tolerance (same as Assignment 6)
RATIO = 1e-9     # ratio / bps tolerance (tightened after the Claude Code review; was 1e-4)


@pytest.fixture(scope="module")
def monthly():
    return build_monthly(load_tables())


@pytest.fixture(scope="module")
def y2024(monthly):
    return monthly[monthly["year"] == 2024]


def test_monthly_grain(monthly):
    # 60 months x 3 client tiers x 25 advisors
    assert len(monthly) == 4_500


def test_firm_2024_core_kpis(y2024):
    assert m.ending_aum(y2024) == pytest.approx(12_729_572_078.86, abs=CENT)
    assert m.total_fees(y2024) == pytest.approx(48_714_005.93, abs=CENT)
    assert m.net_flows(y2024) == pytest.approx(77_513_055.26, abs=CENT)
    assert m.effective_fee_rate_bps(y2024) == pytest.approx(45.53, abs=0.01)
    assert m.fee_yield_bps(y2024) == pytest.approx(43.1543441090408, abs=RATIO)
    assert m.ending_clients(y2024) == 2_325


def test_growth_split_2024(monthly):
    g = m.growth_split(monthly, 2024)
    assert g["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=CENT)
    assert g["aum_yoy_pct"] == pytest.approx(0.19582957976434, abs=RATIO)
    assert g["market_change"] == pytest.approx(2_007_087_286.60, abs=CENT)
    assert g["organic_growth"] == pytest.approx(0.00728165909455434, abs=RATIO)
    # the split adds back up to the change in AUM
    assert g["net_flows"] + g["market_change"] == pytest.approx(
        g["ending_aum"] - g["ending_aum_ly"], abs=CENT
    )


def test_segment_retail_tier_2024(monthly):
    g = m.growth_split(monthly[monthly["client_tier"] == "Retail"], 2024)
    assert g["net_flows"] == pytest.approx(44_184_047.61, abs=CENT)
    assert g["market_change"] == pytest.approx(41_472_801.61, abs=CENT)
    assert g["organic_growth"] == pytest.approx(0.0986701137923768, abs=RATIO)


def test_segment_northeast_region_2024(monthly):
    g = m.growth_split(monthly[monthly["region"] == "Northeast"], 2024)
    assert g["net_flows"] == pytest.approx(32_200_393.44, abs=CENT)
    assert g["market_change"] == pytest.approx(703_081_496.10, abs=CENT)


def test_trap_ending_aum_is_not_sum_of_months(y2024):
    naive = y2024["ending_aum"].sum()              # the Assignment 6 "AUM (naive SUM)" trap
    assert naive == pytest.approx(135_459_843_783.73, abs=CENT)
    assert m.ending_aum(y2024) != pytest.approx(naive)
    assert naive / m.ending_aum(y2024) > 10  # about 11 months' worth of balances


def test_weighted_alpha_excludes_suspect_returns(y2024):
    alpha = m.weighted_alpha(y2024)
    assert alpha == pytest.approx(0.0144799468005643, abs=RATIO)   # 1.45%, not 1.67%
    assert m.alpha_signal(alpha) == "In line"
    retail = m.weighted_alpha(y2024[y2024["client_tier"] == "Retail"])
    assert m.alpha_signal(retail) == "Outperforming"                 # +2.40%


def test_first_year_has_no_prior_year(monthly):
    g = m.growth_split(monthly, 2020)
    assert math.isnan(g["ending_aum_ly"])
    assert math.isnan(g["market_change"])
    assert math.isnan(g["aum_yoy_pct"])
    assert math.isnan(g["organic_growth"])
    assert g["ending_aum"] == pytest.approx(8_130_190_789.37, abs=CENT)


def test_money_format():
    assert m.money(12_729_572_078.86) == "$12.7B"
    assert m.money(-1_234_567) == "-$1.2M"
    assert m.money(float("nan")) == "n/a"
    assert m.money(77_513_055.26) == "$77.5M"


def test_ice13_checkpoint5_segments(monthly):
    """ICE 13 Checkpoint 5: 2024 HNW only, 2024 Northeast only, 2022 all."""
    hnw = monthly[(monthly["year"] == 2024) & (monthly["client_tier"] == "HNW")]
    assert m.ending_aum(hnw) == pytest.approx(2.55e9, abs=0.005e9)
    assert m.total_fees(hnw) == pytest.approx(13.9e6, abs=0.05e6)
    assert m.effective_fee_rate_bps(hnw) == pytest.approx(65.0, abs=0.05)
    ne = monthly[(monthly["year"] == 2024) & (monthly["region"] == "Northeast")]
    assert m.ending_aum(ne) == pytest.approx(4.53e9, abs=0.005e9)
    assert m.effective_fee_rate_bps(ne) == pytest.approx(46.2, abs=0.05)
    g22 = m.growth_split(monthly, 2022)
    assert g22["aum_yoy_pct"] == pytest.approx(-0.070, abs=0.0005)


def test_client_alpha_card_excludes_suspect_returns():
    """Client Explorer card (Claude Code review #1): same 1.45% as weighted_alpha, even with suspect rows passed in."""
    snaps = client_snapshots(load_tables())
    dec = snaps[snaps["month"] == "2024-12-01"]
    assert dec["is_return_suspect"].sum() > 0                      # suspect rows really are in the input
    assert m.client_weighted_alpha(dec) == pytest.approx(0.0144799468005643, abs=RATIO)


def test_edge_cases_empty_and_zero():
    """Empty slices and zero denominators return NaN, never an error or a fake zero."""
    empty = build_monthly(load_tables()).iloc[0:0]
    assert math.isnan(m.ending_aum(empty))
    assert math.isnan(m.weighted_alpha(empty))
    zero = pd.DataFrame({"fees": [10.0], "fee_basis": [0.0]})
    assert math.isnan(m.effective_fee_rate_bps(zero))


def test_alpha_signal_thresholds():
    """Exactly +/-2.00 pts sits on the labeled side; NaN is n/a."""
    assert m.alpha_signal(0.02) == "Outperforming"
    assert m.alpha_signal(-0.02) == "Lagging"
    assert m.alpha_signal(0.0199) == "In line"
    assert m.alpha_signal(float("nan")) == "n/a"
