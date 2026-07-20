import sqlite3
import pandas as pd

def run_manual_review():
    db_path = "data/nifty100.db"
    print("Starting Day 6 Manual Data Quality Review...\n")
    
    try:
        with sqlite3.connect(db_path) as conn:
            # Task 1: 5 Random Companies
            print("--- 1. Random 5 Companies (Sanity Check) ---")
            random_5 = pd.read_sql_query("""
                SELECT id, company_name, face_value 
                FROM companies 
                ORDER BY RANDOM() 
                LIMIT 5
            """, conn)
            print(random_5.to_string(index=False))
            print("\n")
            
            # Task 2: Overall Year Coverage (Using Profit & Loss as the baseline)
            print("--- 2. Overall Year Coverage (P&L) ---")
            coverage = pd.read_sql_query("""
                SELECT 
                    MIN(year) as earliest_year, 
                    MAX(year) as latest_year,
                    COUNT(DISTINCT year) as total_unique_years
                FROM profitandloss
            """, conn)
            print(coverage.to_string(index=False))
            print("\n")
            
            # Task 3: Companies with < 5 Years of Data
            print("--- 3. Companies with < 5 Years of Data (P&L) ---")
            under_5 = pd.read_sql_query("""
                SELECT company_id, COUNT(year) as year_count 
                FROM profitandloss 
                GROUP BY company_id 
                HAVING year_count < 5
                ORDER BY year_count ASC
            """, conn)
            
            if under_5.empty:
                print("PASS: All companies have 5 or more years of data.")
            else:
                print("WARNING: The following companies have less than 5 years of data:")
                print(under_5.to_string(index=False))
                
    except Exception as e:
        print(f"Database error: {str(e)}")

if __name__ == "__main__":
    run_manual_review()