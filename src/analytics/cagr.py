def calculate_cagr(start_val: float | None, end_val: float | None, years: int) -> tuple[float | None, str | None]:
    """
    Calculates the Compound Annual Growth Rate (CAGR) with strict edge case handling.
    Returns: (cagr_percentage, flag_label)
    """
    # Edge Case 1: Insufficient data
    if start_val is None or end_val is None or years < 1:
        return None, "INSUFFICIENT"
        
    # Edge Case 2: Zero base
    if start_val == 0:
        return None, "ZERO_BASE"
        
    # Edge Case 3: Both Negative
    if start_val < 0 and end_val < 0:
        return None, "BOTH_NEGATIVE"
        
    # Edge Case 4: Turnaround
    if start_val < 0 and end_val >= 0:
        return None, "TURNAROUND"
        
    # Edge Case 5: Decline to Loss
    if start_val > 0 and end_val < 0:
        return None, "DECLINE_TO_LOSS"
        
    # Standard Calculation (Positive + Positive)
    # Note: If end_val is 0, the math handles it gracefully (returns -100%)
    cagr = ((end_val / start_val) ** (1 / years) - 1) * 100
    return cagr, None