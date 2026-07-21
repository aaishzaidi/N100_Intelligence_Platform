import pytest
from src.analytics.cagr import calculate_cagr

# 1. Normal Case: Standard Growth
def test_cagr_normal_growth():
    val, flag = calculate_cagr(start_val=100, end_val=121, years=2)
    assert round(val, 2) == 10.00
    assert flag is None

# 2. Normal Case: Stagnation (0% growth)
def test_cagr_flat():
    val, flag = calculate_cagr(start_val=150, end_val=150, years=3)
    assert val == 0.00
    assert flag is None

# 3. Normal Case: Decline (but not to a loss)
def test_cagr_normal_decline():
    val, flag = calculate_cagr(start_val=100, end_val=50, years=1)
    assert round(val, 2) == -50.00
    assert flag is None

# 4. Normal Case: Complete Loss (end_val = 0)
def test_cagr_complete_loss():
    val, flag = calculate_cagr(start_val=100, end_val=0, years=5)
    assert round(val, 2) == -100.00
    assert flag is None

# 5. Edge Case: Decline to Loss
def test_cagr_decline_to_loss():
    val, flag = calculate_cagr(start_val=100, end_val=-20, years=3)
    assert val is None
    assert flag == "DECLINE_TO_LOSS"

# 6. Edge Case: Turnaround (Negative start, Positive end)
def test_cagr_turnaround():
    val, flag = calculate_cagr(start_val=-50, end_val=100, years=3)
    assert val is None
    assert flag == "TURNAROUND"

# 7. Edge Case: Both Negative
def test_cagr_both_negative():
    val, flag = calculate_cagr(start_val=-50, end_val=-10, years=5)
    assert val is None
    assert flag == "BOTH_NEGATIVE"

# 8. Edge Case: Zero Base (Dividing by zero error prevented)
def test_cagr_zero_base():
    val, flag = calculate_cagr(start_val=0, end_val=100, years=4)
    assert val is None
    assert flag == "ZERO_BASE"

# 9. Edge Case: Insufficient Data (Missing start value)
def test_cagr_insufficient_none_val():
    val, flag = calculate_cagr(start_val=None, end_val=100, years=3)
    assert val is None
    assert flag == "INSUFFICIENT"

# 10. Edge Case: Insufficient Data (Zero years)
def test_cagr_insufficient_years():
    val, flag = calculate_cagr(start_val=100, end_val=200, years=0)
    assert val is None
    assert flag == "INSUFFICIENT"