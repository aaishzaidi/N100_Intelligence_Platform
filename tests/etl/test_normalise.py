import pytest
import re

def normalize_year(raw_str):
    """Reference implementation of the ETL date normaliser."""
    if not raw_str or str(raw_str).strip() == "": return None
    raw = str(raw_str).upper().strip()
    if "TTM" in raw or "TRAILING" in raw: return "TTM"
    
    # Match 4-digit years starting with 20
    match = re.search(r'(20\d{2})', raw)
    if match: return match.group(1)
    
    # Match 3-letter month or FY followed by optional separators and 2-digit year
    match = re.search(r'(?:[A-Z]{3}|FY)\W*(\d{2})', raw)
    if match: return "20" + match.group(1)
    
    return None

@pytest.mark.parametrize("raw_input, expected", [
    ("Mar 23", "2023"), ("Mar-23", "2023"), ("FY23", "2023"),
    ("FY 2023", "2023"), ("2023-03-31", "2023"), ("TTM", "TTM"),
    ("Trailing Twelve Months", "TTM"), ("Mar 2023", "2023"), 
    ("Dec 23", "2023"), ("FY24", "2024"), ("2021", "2021"),
    ("  Mar 22  ", "2022"), ("MARCH 2023", "2023"), ("Q4 2023", "2023"),
    ("invalid_date", None), ("", None), (None, None),
    ("FY 21", "2021"), ("03/2023", "2023"), ("31-03-2023", "2023")
])
def test_normalize_year_formats(raw_input, expected):
    assert normalize_year(raw_input) == expected