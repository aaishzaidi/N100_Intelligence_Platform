import pytest
import logging
from src.analytics.ratios import (
    calculate_npm, calculate_opm, calculate_roe, calculate_roce, calculate_roa,
    calculate_debt_to_equity, calculate_interest_coverage, calculate_net_debt, calculate_asset_turnover
)

# 1. Normal Case: Basic Profitability calculations
def test_calculate_npm_normal():
    assert round(calculate_npm(net_profit=150, sales=1000), 2) == 15.00

# 2. Zero Denominator: NPM with zero sales returns None
def test_calculate_npm_zero_sales():
    assert calculate_npm(net_profit=100, sales=0) is None

# 3. Normal Case: ROE calculation
def test_calculate_roe_normal():
    assert round(calculate_roe(net_profit=200, equity_capital=500, reserves=500), 2) == 20.00

# 4. Negative Equity: ROE with negative reserves wipes out capital
def test_calculate_roe_negative_equity():
    assert calculate_roe(net_profit=100, equity_capital=100, reserves=-200) is None

# 5. Zero Denominator: ROCE with zero capital employed
def test_calculate_roce_zero_capital():
    assert calculate_roce(ebit=500, equity_capital=0, reserves=0, borrowings=0) is None

# 6. Normal Case: ROA calculation
def test_calculate_roa_normal():
    assert round(calculate_roa(net_profit=50, total_assets=1000), 2) == 5.00

# 7. OPM Cross-check Match (No warning)
def test_calculate_opm_match(caplog):
    # 200 / 1000 = 20%. Source provided is 20.5% (difference < 1%)
    result = calculate_opm(operating_profit=200, sales=1000, provided_opm=20.5)
    assert result == 20.0
    assert "OPM Mismatch" not in caplog.text

# 8. OPM Cross-check Mismatch (Triggers warning)
def test_calculate_opm_mismatch(caplog):
    with caplog.at_level(logging.WARNING):
        # 200 / 1000 = 20%. Source provided is 25.0% (difference > 1%)
        result = calculate_opm(operating_profit=200, sales=1000, provided_opm=25.0, company_id="TESTCO")
        assert result == 20.0
        assert "OPM Mismatch [TESTCO]: Calc 20.00% vs Source 25.00%" in caplog.text
        
# --- DAY 09: LEVERAGE & EFFICIENCY TESTS ---

# 9. D/E: Debt-free returns exactly 0.0 (and flag False)
def test_calculate_de_debt_free():
    ratio, flag = calculate_debt_to_equity(borrowings=0, equity_capital=100, reserves=100)
    assert ratio == 0.0
    assert flag is False

# 10. D/E: High leverage flag triggered (Non-financial, > 5)
def test_calculate_de_high_leverage():
    ratio, flag = calculate_debt_to_equity(borrowings=600, equity_capital=50, reserves=50, broad_sector="Technology")
    assert ratio == 6.0
    assert flag is True

# 11. D/E: High leverage flag suppressed (Financials sector)
def test_calculate_de_financials_exemption():
    ratio, flag = calculate_debt_to_equity(borrowings=600, equity_capital=50, reserves=50, broad_sector="Financials")
    assert ratio == 6.0
    assert flag is False

# 12. ICR: Interest = 0 returns None, 'Debt Free' label, and False warning
def test_calculate_icr_zero_interest():
    ratio, label, warning = calculate_interest_coverage(operating_profit=500, other_income=50, interest=0)
    assert ratio is None
    assert label == "Debt Free"
    assert warning is False

# 13. ICR: Warning flag triggered (ratio < 1.5)
def test_calculate_icr_warning_triggered():
    ratio, label, warning = calculate_interest_coverage(operating_profit=100, other_income=0, interest=100)
    assert ratio == 1.0
    assert label is None
    assert warning is True

# 14. ICR: Safe coverage (no warning)
def test_calculate_icr_safe():
    ratio, label, warning = calculate_interest_coverage(operating_profit=500, other_income=100, interest=200)
    assert ratio == 3.0
    assert label is None
    assert warning is False

# 15. Net Debt: Standard calculation
def test_calculate_net_debt():
    assert calculate_net_debt(borrowings=500, investments=200) == 300.0

# 16. Asset Turnover: Standard calculation
def test_calculate_asset_turnover():
    assert round(calculate_asset_turnover(sales=2000, total_assets=1000), 2) == 2.0