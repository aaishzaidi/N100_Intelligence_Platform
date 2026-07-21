import pytest
from src.analytics.cashflow_kpis import (
    calculate_fcf, calculate_cfo_quality, calculate_capex_intensity, 
    calculate_fcf_conversion, classify_capital_allocation
)

def test_calculate_fcf():
    assert calculate_fcf(cfo=100, cfi=-40) == 60.0

def test_calculate_cfo_quality():
    # Ratio > 1.0
    ratio, label = calculate_cfo_quality(avg_cfo=120, avg_pat=100)
    assert ratio == 1.2
    assert label == "High Quality"
    
    # Zero PAT edge case
    ratio, label = calculate_cfo_quality(avg_cfo=120, avg_pat=0)
    assert ratio is None
    assert label == "N/A"

def test_calculate_capex_intensity():
    # abs(-5) / 100 = 5% (Moderate)
    intensity, label = calculate_capex_intensity(investing_activity=-5, sales=100)
    assert intensity == 5.0
    assert label == "Moderate"

def test_calculate_fcf_conversion():
    assert calculate_fcf_conversion(fcf=50, operating_profit=200) == 25.0

def test_classify_capital_allocation_patterns():
    # (+,-,-) with high quality
    assert classify_capital_allocation(100, -50, -50, 1.2) == "Shareholder Returns"
    
    # (+,-,-) with moderate quality
    assert classify_capital_allocation(100, -50, -50, 0.8) == "Reinvestor"
    
    # (-,+,+) 
    assert classify_capital_allocation(-10, 50, 50) == "Distress Signal"
    
    # (-,-,+)
    assert classify_capital_allocation(-10, -50, 50) == "Growth Funded by Debt"