import sqlite3
import pandas as pd

def run_spot_check():
    db_path = "data/nifty100.db"
    test_companies = ["RELIANCE", "TCS", "INFY"]
    
    print("--- DAY 12: MANUAL SPOT CHECK ---")
    
    with sqlite3.connect(db_path) as conn:
        for company in test_companies:
            # 1. Get raw base data
            raw = pd.read_sql_query(f"""
                SELECT p.year, p.sales, p.net_profit, b.equity_capital, b.reserves
                FROM profitandloss p 
                JOIN balancesheet b ON p.company_id = b.company_id AND p.year = b.year
                WHERE p.company_id = '{company}' AND p.year != 'TTM'
                ORDER BY p.year ASC
            """, conn)
            
            if raw.empty or len(raw) < 6:
                continue
                
            latest = raw.iloc[-1]
            five_yrs_ago = raw.iloc[-6] # Index -1 is current, -6 is 5 years prior
            
            # 2. Manual Math
            manual_roe = (latest['net_profit'] / (latest['equity_capital'] + latest['reserves'])) * 100
            manual_cagr = (((latest['sales'] / five_yrs_ago['sales']) ** (1/5)) - 1) * 100
            
            # 3. Get DB values
            db_vals = pd.read_sql_query(f"""
                SELECT return_on_equity_pct, revenue_cagr_5yr 
                FROM financial_ratios 
                WHERE company_id = '{company}' AND year = '{latest['year']}'
            """, conn).iloc[0]
            
            db_roe = db_vals['return_on_equity_pct']
            db_cagr = db_vals['revenue_cagr_5yr']
            
            # 4. Compare
            roe_diff = abs(manual_roe - db_roe)
            cagr_diff = abs(manual_cagr - db_cagr)
            
            print(f"[{company}] ROE  | Manual: {manual_roe:.2f}% | DB: {db_roe:.2f}% | Diff: {roe_diff:.4f} (Pass: {roe_diff < 0.1})")
            print(f"[{company}] CAGR | Manual: {manual_cagr:.2f}% | DB: {db_cagr:.2f}% | Diff: {cagr_diff:.4f} (Pass: {cagr_diff < 0.1})")
            print("-" * 50)

if __name__ == "__main__":
    run_spot_check()