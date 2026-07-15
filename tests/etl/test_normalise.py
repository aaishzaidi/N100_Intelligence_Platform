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

def test_normalize_year_invalid():
    with pytest.raises(ValueError, match="PARSE ERROR"):
        normalize_year("xyz")
    with pytest.raises(ValueError, match="PARSE ERROR"):
        normalize_year("RandomString")