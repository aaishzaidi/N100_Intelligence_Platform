import logging

# Configure logger for Day 8 OPM cross-check and future edge cases
logging.basicConfig(level=logging.WARNING, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def calculate_npm(net_profit: float, sales: float) -> float | None:
    """Net Profit Margin: net_profit / sales x 100"""
    if not sales or sales == 0:
        return None
    return (net_profit / sales) * 100

def calculate_opm(operating_profit: float, sales: float, provided_opm: float = None, company_id: str = "UNKNOWN") -> float | None:
    """Operating Profit Margin: operating_profit / sales x 100. Cross-checks against source data."""
    if not sales or sales == 0:
        return None
        
    calculated_opm = (operating_profit / sales) * 100
    
    # Cross-check logic: Log if difference > 1%
    if provided_opm is not None:
        if abs(calculated_opm - provided_opm) > 1.0:
            logger.warning(f"OPM Mismatch [{company_id}]: Calc {calculated_opm:.2f}% vs Source {provided_opm:.2f}%")
            
    return calculated_opm

def calculate_roe(net_profit: float, equity_capital: float, reserves: float) -> float | None:
    """Return on Equity: net_profit / (equity_capital + reserves) x 100"""
    denominator = equity_capital + reserves
    if denominator <= 0:
        return None
    return (net_profit / denominator) * 100

def calculate_roce(ebit: float, equity_capital: float, reserves: float, borrowings: float) -> float | None:
    """Return on Capital Employed: EBIT / (equity + reserves + borrowings) x 100"""
    denominator = equity_capital + reserves + borrowings
    if denominator <= 0:
        return None
    return (ebit / denominator) * 100

def calculate_roa(net_profit: float, total_assets: float) -> float | None:
    """Return on Assets: net_profit / total_assets x 100"""
    if not total_assets or total_assets == 0:
        return None
    return (net_profit / total_assets) * 100

def calculate_debt_to_equity(borrowings: float, equity_capital: float, reserves: float, broad_sector: str = "") -> tuple[float | None, bool]:
    """
    Debt-to-Equity: borrowings / (equity_capital + reserves)
    Returns: (ratio, high_leverage_flag)
    """
    if not borrowings or borrowings == 0:
        return 0.0, False
        
    denominator = equity_capital + reserves
    if denominator <= 0:
        return None, False
        
    de_ratio = borrowings / denominator
    
    # High leverage flag: D/E > 5 and NOT in Financials sector
    high_leverage_flag = False
    if de_ratio > 5.0 and broad_sector.lower() != "financials":
        high_leverage_flag = True
        
    return de_ratio, high_leverage_flag

def calculate_interest_coverage(operating_profit: float, other_income: float, interest: float) -> tuple[float | None, str | None, bool]:
    """
    Interest Coverage Ratio: (operating_profit + other_income) / interest
    Returns: (ratio, icr_label, warning_flag)
    """
    if not interest or interest == 0:
        return None, "Debt Free", False
        
    icr = (operating_profit + other_income) / interest
    warning_flag = icr < 1.5
    
    return icr, None, warning_flag

def calculate_net_debt(borrowings: float, investments: float) -> float:
    """Net Debt: borrowings - investments (acting as liquid proxy)"""
    b = borrowings if borrowings else 0.0
    i = investments if investments else 0.0
    return b - i

def calculate_asset_turnover(sales: float, total_assets: float) -> float | None:
    """Asset Turnover: sales / total_assets"""
    if not total_assets or total_assets == 0:
        return None
    return sales / total_assets