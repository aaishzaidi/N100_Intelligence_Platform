import sqlite3
import os

def apply_indexes():
    print("Starting Database Optimization...")
    db_path = "data/nifty100.db"
    
    if not os.path.exists(db_path):
        print("Database not found.")
        return

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        
        # Check for table name variations
        tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        bs_table = "balancesheet" if "balancesheet" in tables else "balance_sheet"

        queries = [
            "CREATE INDEX IF NOT EXISTS idx_fr_company_year ON financial_ratios (company_id, year);",
            "CREATE INDEX IF NOT EXISTS idx_pl_company_year ON profitandloss (company_id, year);",
            f"CREATE INDEX IF NOT EXISTS idx_bs_company_year ON {bs_table} (company_id, year);",
            "CREATE INDEX IF NOT EXISTS idx_cf_company_year ON cashflow (company_id, year);"
        ]
        
        for query in queries:
            cur.execute(query)
            
        conn.commit()
        print("Successfully created indexes on all major tables.")

if __name__ == "__main__":
    apply_indexes()