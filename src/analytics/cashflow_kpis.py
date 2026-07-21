def calculate_fcf(cfo: float, cfi: float) -> float:
    """Free Cash Flow: operating_activity + investing_activity"""
    return (cfo if cfo else 0.0) + (cfi if cfi else 0.0)

def calculate_cfo_quality(avg_cfo: float, avg_pat: float) -> tuple[float | None, str]:
    """
    CFO Quality Score: CFO / PAT averaged over 5 years.
    Returns: (ratio, quality_label)
    """
    if not avg_pat or avg_pat == 0:
        return None, "N/A"
        
    ratio = avg_cfo / avg_pat
    
    if ratio > 1.0:
        label = "High Quality"
    elif ratio >= 0.5:
        label = "Moderate"
    else:
        label = "Accrual Risk"
        
    return ratio, label

def calculate_capex_intensity(investing_activity: float, sales: float) -> tuple[float | None, str]:
    """
    CapEx Intensity: abs(investing_activity) / sales x 100
    Returns: (intensity_pct, intensity_label)
    """
    if not sales or sales == 0:
        return None, "N/A"
        
    intensity = (abs(investing_activity) / sales) * 100
    
    if intensity > 8.0:
        label = "Capital Intensive"
    elif intensity >= 3.0:
        label = "Moderate"
    else:
        label = "Asset Light"
        
    return intensity, label

def calculate_fcf_conversion(fcf: float, operating_profit: float) -> float | None:
    """FCF Conversion Rate: FCF / operating_profit x 100"""
    if not operating_profit or operating_profit == 0:
        return None
    return (fcf / operating_profit) * 100

def classify_capital_allocation(cfo: float, cfi: float, cff: float, cfo_quality_ratio: float = None) -> str:
    """
    Classifies the capital allocation into one of 8 patterns based on cash flow signs.
    """
    # Treat 0 as positive for sign mapping to avoid unhandled patterns
    sign_cfo = "+" if cfo >= 0 else "-"
    sign_cfi = "+" if cfi >= 0 else "-"
    sign_cff = "+" if cff >= 0 else "-"
    
    pattern = f"({sign_cfo},{sign_cfi},{sign_cff})"
    
    if pattern == "(+,-,-)":
        if cfo_quality_ratio is not None and cfo_quality_ratio > 1.0:
            return "Shareholder Returns"
        return "Reinvestor"
    elif pattern == "(+,+,-)":
        return "Liquidating Assets"
    elif pattern == "(-,+,+)":
        return "Distress Signal"
    elif pattern == "(-,-,+)":
        return "Growth Funded by Debt"
    elif pattern == "(+,+,+)":
        return "Cash Accumulator"
    elif pattern == "(-,-,-)":
        return "Pre-Revenue"
    elif pattern == "(+,-,+)":
        return "Mixed"
        
    return "Unknown"