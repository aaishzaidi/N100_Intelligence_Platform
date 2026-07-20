import pytest
from src.etl.normaliser import normalize_ticker, normalize_year

# --- Ticker Normalisation Tests (15 Cases) ---
@pytest.mark.parametrize("raw_ticker, expected", [
    ("TCS", "TCS"),
    ("tcs", "TCS"),
    (" TCS ", "TCS"),
    ("BAJAJ-AUTO", "BAJAJ-AUTO"),
    ("bajaj-auto", "BAJAJ-AUTO"),
    ("M&M", "M&M"),
    (" m&m ", "M&M"),
    ("HDFCBANK", "HDFCBANK"),
    ("hdfcbank ", "HDFCBANK"),
    ("RELIANCE", "RELIANCE"),
    (" reliance", "RELIANCE"),
    ("INFY", "INFY"),
    ("infy", "INFY"),
    (" ITC ", "ITC"),
    ("WIPRO", "WIPRO")
])
def test_normalize_ticker_valid(raw_ticker, expected):
    assert normalize_ticker(raw_ticker) == expected

def test_normalize_ticker_invalid():
    with pytest.raises(ValueError, match="MISSING"):
        normalize_ticker("   ")
    with pytest.raises(ValueError, match="MISSING"):
        normalize_ticker(None)

# --- Year Normalisation Tests (20 Cases) ---
@pytest.mark.parametrize("raw_year, expected", [
    ("Mar-23", "2023-03"),
    ("Mar 23", "2023-03"),
    ("March-2023", "2023-03"),
    ("2023", "2023-03"),
    ("FY23", "2023-03"),
    ("FY2023", "2023-03"),
    ("Dec-22", "2022-12"),
    ("Jun-23", "2023-06"),
    ("2023-03", "2023-03"),
    ("jan-24", "2024-01"),
    ("Feb 24", "2024-02"),
    ("APR-22", "2022-04"),
    ("May-21", "2021-05"),
    ("Jul 20", "2020-07"),
    ("Aug-19", "2019-08"),
    ("Sep-18", "2018-09"),
    ("Oct 17", "2017-10"),
    ("Nov-16", "2016-11"),
    ("December 2022", "2022-12"),
    (" March 2021 ", "2021-03")
])
def test_normalize_year_valid(raw_year, expected):
    assert normalize_year(raw_year) == expected

def normalize_year(year_val) -> str:
    """
    Converts varied financial year formats to YYYY-MM.
    Handles: 'Mar-23', 'Mar 23', 'March-2023', '2023', '2024.0', '2024.5', 'FY23'.
    Raises ValueError for unparseable garbage.
    """
    year_str = str(year_val).strip()

    # Pass-through if it is already perfectly formatted (YYYY-MM)
    if re.match(r'^\d{4}-\d{2}$', year_str):
        return year_str

    # Handle numeric years including floats (e.g., '2023', '2024.0', '2024.5' -> 2023-03)
    num_match = re.match(r'^(\d{4})(?:\.\d+)?$', year_str)
    if num_match:
        return f"{num_match.group(1)}-03"

    # Handle FY format (e.g., FY23 -> 2023-03)
    if year_str.upper().startswith("FY"):
        val = year_str[2:].strip()
        if len(val) == 2:
            return f"20{val}-03"
        elif len(val) == 4:
            return f"{val}-03"

    # Map month strings to their numeric equivalents
    month_map = {
        "jan": "01", "feb": "02", "mar": "03", "apr": "04",
        "may": "05", "jun": "06", "jul": "07", "aug": "08",
        "sep": "09", "oct": "10", "nov": "11", "dec": "12"
    }

    # Regex to catch formats like (Month)-(Year) or (Month) (Year)
    match = re.search(r'([A-Za-z]+)[\s\-]*(\d+)', year_str)
    if match:
        month_str, yr = match.groups()
        month_key = month_str.lower()
        
        # Resolve the month string to a 2-digit number
        month_num = None
        for key in month_map:
            if month_key.startswith(key):
                month_num = month_map[key]
                break
        
        if month_num:
            # Resolve year to 4 digits (e.g., '23' -> '2023')
            if len(yr) == 2:
                yr = f"20{yr}"
            return f"{yr}-{month_num}"

    # If it reaches here, it's unparseable garbage
    raise ValueError(f"PARSE ERROR: Could not normalize year value '{year_val}'")