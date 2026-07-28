import sqlite3
import pandas as pd
from src.screener.engine import ScreenerEngine

def run_day21_audit():
    print("--- DAY 21: SPRINT 3 VERIFICATION ---")
    
    # 1. Quality Compounder Test
    engine = ScreenerEngine()
    qc_df = engine.run_preset('quality_compounder')
    print("\n1. Quality Compounder Top 5 Verification:")
    top_5 = qc_df.head(5)[['company_name', 'return_on_equity_pct', 'debt_to_equity', 'broad_sector']]
    print(top_5.to_string(index=False))
    
    print("\nLogic Check:")
    for _, row in top_5.iterrows():
        roe = row['return_on_equity_pct']
        de = row['debt_to_equity']
        sector = row['broad_sector']
        roe_pass = roe >= 15.0
        de_pass = de <= 1.0 or (sector and str(sector).lower() == 'financials')
        print(f" -> {row['company_name'][:25]:<25}: ROE >= 15%? {roe_pass} | D/E <= 1.0 (or Bank)? {de_pass}")

    # 2. IT Sector Peer Rank Test
    print("\n2. Peer Rankings Verification (IT Sector):")
    with sqlite3.connect("data/nifty100.db") as conn:
        # First, find the exact name of the IT sector in your database
        sectors_df = pd.read_sql_query("SELECT DISTINCT broad_sector FROM sectors", conn)
        it_sector = [s for s in sectors_df['broad_sector'].dropna() if 'IT' in s or 'Technology' in s]
        
        if not it_sector:
            print("Could not identify IT sector by name.")
            return
            
        target_sector = it_sector[0]
        
        # FIXED: peer_percentiles already only contains the latest year! 
        # We don't need a complex MAX(year) filter.
        it_df = pd.read_sql_query(f"""
            SELECT c.company_name, p.value as raw_roe, p.percentile_rank as roe_rank
            FROM peer_percentiles p
            JOIN companies c ON p.company_id = c.id
            WHERE p.peer_group_name = '{target_sector}'
              AND p.metric = 'return_on_equity_pct'
            ORDER BY p.value DESC
        """, conn)
    
    if not it_df.empty:
        highest = it_df.iloc[0]
        print(f"\nSector Used: {target_sector}")
        print(f"Highest ROE Company: {highest['company_name']} (Raw ROE: {highest['raw_roe']}%)")
        print(f"Assigned Percentile Rank: {highest['roe_rank']}")
        if highest['roe_rank'] == 1.0:
            print(" -> PASS: Company with highest raw ROE correctly received the 1.0 (100th percentile) rank.")
        else:
            print(" -> FAIL: Rank logic mismatch.")
    else:
        print("No data found for IT verification.")

if __name__ == "__main__":
    run_day21_audit()