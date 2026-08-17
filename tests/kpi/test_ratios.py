import pytest
import pandas as pd

def calc_roe(net_profit, equity):
    if pd.isna(net_profit) or pd.isna(equity) or equity <= 0: return None
    return round((net_profit / equity) * 100, 2)

def calc_de(debt, equity):
    if pd.isna(debt) or pd.isna(equity) or equity <= 0: return None
    return round(debt / equity, 2)

@pytest.mark.parametrize("np_val, eq_val, expected", [
    (100, 1000, 10.0), (-50, 1000, -5.0), (100, -500, None),
    (100, 0, None), (None, 1000, None), (100, None, None),
    (33.333, 100, 33.33), (0, 1000, 0.0)
])
def test_roe_logic(np_val, eq_val, expected):
    assert calc_roe(np_val, eq_val) == expected

@pytest.mark.parametrize("debt_val, eq_val, expected", [
    (500, 1000, 0.5), (0, 1000, 0.0), (1000, -500, None),
    (500, 0, None), (None, 1000, None), (500, None, None),
    (2000, 1000, 2.0), (10, 10000, 0.0)
])
def test_debt_to_equity_logic(debt_val, eq_val, expected):
    assert calc_de(debt_val, eq_val) == expected

@pytest.mark.parametrize("cfo, expected_quality", [
    (1000, True), (50, True), (0, False), (-500, False)
])
def test_cashflow_quality_flag(cfo, expected_quality):
    assert (cfo > 0) == expected_quality