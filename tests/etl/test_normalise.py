import pytest
from src.etl.normaliser import normalize_ticker, normalize_year

# --- 15 Ticker Tests ---
@pytest.mark.parametrize("input_val, expected", [
    # Standard valid (5)
    ("RELIANCE", "RELIANCE"),
    ("  TCS  ", "TCS"),
    ("infy", "INFY"),
    ("HdfcBank", "HDFCBANK"),
    ("M&M", "M&M"),
    # Valid edge cases (5)
    ("BAJAJ-AUTO", "BAJAJ-AUTO"),
    ("L&TFH", "L&TFH"),
    ("  HEROMOTOCO\n", "HEROMOTOCO"),
    ("\tWIPRO\t", "WIPRO"),
    ("ITC.BO", "ITC.BO")
])
def test_normalize_ticker_valid(input_val, expected):
    assert normalize_ticker(input_val) == expected

@pytest.mark.parametrize("invalid_input", [
    # Invalid inputs (5)
    None,
    123,
    "",
    "   ",
    False
])
def test_normalize_ticker_invalid(invalid_input):
    with pytest.raises(ValueError):
        normalize_ticker(invalid_input)


# --- 20 Year Tests ---
@pytest.mark.parametrize("input_val, expected", [
    # Already formatted (2)
    ("2023-03", "2023-03"),
    ("2024-03", "2024-03"),
    # Numeric/Float representations (5)
    ("2023", "2023-03"),
    ("2024.0", "2024-03"),
    ("2024.5", "2024-03"),
    (2024, "2024-03"),
    (2024.0, "2024-03"),
    # FY format (4)
    ("FY23", "2023-03"),
    ("FY2023", "2023-03"),
    ("fy24", "2024-03"),
    ("  FY22  ", "2022-03"),
    # Month-Year format (5)
    ("Mar-23", "2023-03"),
    ("Mar 23", "2023-03"),
    ("March 2023", "2023-03"),
    ("Mar-2023", "2023-03"),
    ("sep 22", "2022-09"),
    # TTM (2)
    ("TTM", "TTM"),
    (" ttm ", "TTM")
])
def test_normalize_year_valid(input_val, expected):
    assert normalize_year(input_val) == expected

@pytest.mark.parametrize("invalid_input", [
    # Invalid inputs (2)
    "random_string",
    "0.5" # Out of valid year bounds
])
def test_normalize_year_invalid(invalid_input):
    with pytest.raises(ValueError):
        normalize_year(invalid_input)