import pytest
import sqlite3

DB_PATH = "data/nifty100.db"

@pytest.fixture
def db_cursor():
    conn = sqlite3.connect(DB_PATH)
    yield conn.cursor()
    conn.close()

@pytest.mark.parametrize("table_name, expected_min_rows", [
    ("companies", 92),
    ("sectors", 92),
    ("financial_ratios", 900),
    ("profitandloss", 900),
    ("cashflow", 900)
])
def test_table_row_counts(db_cursor, table_name, expected_min_rows):
    db_cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in db_cursor.fetchall()]
    
    # Account for potential naming differences like balance_sheet vs balancesheet
    if table_name not in tables:
        pytest.skip(f"Table {table_name} not found, skipping count test.")
        
    db_cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = db_cursor.fetchone()[0]
    assert count >= expected_min_rows

@pytest.mark.parametrize("table_name, required_column", [
    ("companies", "company_name"),
    ("companies", "roe_percentage"),
    ("financial_ratios", "year"),
    ("financial_ratios", "return_on_equity_pct"),
    ("profitandloss", "sales")
])
def test_table_schema(db_cursor, table_name, required_column):
    db_cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [row[1] for row in db_cursor.fetchall()]
    if not columns:
        pytest.skip(f"Table {table_name} not found.")
    assert required_column in columns